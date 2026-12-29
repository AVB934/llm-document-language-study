"""compare_glm24.py (2026-12-28, PILOT): the user's 96 locked hand marks (24 GLM 5.4 replies) against the judge, GLM 5.3 Flash.

  python -I -B -X utf8 compare_glm24.py                    checks the marks and inputs only; the judge answers are NOT opened
  python -I -B -X utf8 compare_glm24.py --unseal UNSEAL    the comparison; only after the user's OK for this one job

PASS RULE, saved before the replies were picked and judged (../pass_rule_glm24.md): Cohen's kappa on L2 of at least 0.70 over the 96
flaws, not rounded. Not defined = not a pass. One check only, reported whether it passes or not. Everything else is extra information.
Needs ../hashes_locked_glm24.csv, written when the marks are locked (file, locked_utc, boxes, boxes_filled_0_to_3, sha256). Without it, or
if the sheet changed after locking, the script stops.
Same method as the earlier checks: judge answers are read by compare_hand24.py and the maths is common.py's (both hash-pinned, unchanged).
Only the judge lines of the 24 replies are parsed. The code key is not used. No network, no API key, no .env.
Writes out/ (must not exist): results.txt, summary.csv, disagreements.csv, hashes.csv.
"""
import argparse, collections, csv, hashlib, importlib.util, io, re, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE, ROOT = HERE.parent, HERE.parent.parent
OLD = ROOT / "paid_round_2026-12-22" / "handcheck_compare_2026-12-26" / "compare_hand24.py"
if hashlib.sha256(OLD.read_bytes()).hexdigest() != "4e91810ea5b7814626b0d88a9a62ec2a96908e84b4f4e727b345efdbb40df19d":
    raise SystemExit("STOP: compare_hand24.py hash differs from the pinned value")
_s = importlib.util.spec_from_file_location("compare_hand24_readonly", OLD)
H = importlib.util.module_from_spec(_s); _s.loader.exec_module(H)
Stop, NS, LABELS, LEVELS = H.Stop, H.NS, H.LABELS, H.LEVELS
PASS_KAPPA, N_REPLIES, N_MARKS = 0.70, 24, 96
ANSWERS = (BASE / "judge_runs" / "glm54" / "calls.jsonl", "343f2c89a8ebb1558c3ae4942fe06941118306b424798cc102bc0aef2c1a9a6e")
LOCKED = (BASE / "handmark_24_easy_layout.xlsx", BASE / "hashes_locked_glm24.csv")
INPUTS = {
    "pass rule": (BASE / "pass_rule_glm24.md", "7a6982ab64c71e909d960a01159f9e92175dd0c94478bc31c89fac6d33135520"),
    "pick": (BASE / "handcheck_glm24_pick.csv", "1340103c4a95f4d0c9a4223cd5719ae26cb98e25469cc232a366b93f2f6bed93"),
    "replies": (BASE / "judge_inputs" / "judge_inputs_round.jsonl", "620cccf6404ee9dcb008b0048b8789f512fad951b2b49fca52dd49521d5f93f1"),
    "messages": (BASE / "judge_runs" / "glm54" / "messages.jsonl", "bbf6037e03550a48ad36418ea2aadfdcb064b403ad310c1c3447322d7436fdc3"),
    "flaws": H.REAL_INPUTS["flaws"]}
NOTES = ("READ WITH THIS RESULT",
         "- Same family: the judge (GLM 5.3 Flash) and the study model (GLM 5.4) are from the same model family.",
         "- GLM 5.4 ran with the strict JSON format off. The other study models of the paid rounds had it on.",
         "- This is the one and only hand check for GLM 5.4. It is reported whether it passes or not.")


def table(b):
    return list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"), newline="")))


def read_marks(path):
    """{(code, flaw_id): mark} from columns A, B, F of the marking sheet (V- codes)."""
    with zipfile.ZipFile(path) as z:
        ss = ["".join(t.text or "" for t in si.iter(NS + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    out = {}
    for row in root.iter(NS + "row"):
        cells = {}
        for c in row.iter(NS + "c"):
            v = c.find(NS + "v")
            if v is not None and v.text is not None:
                cells[re.sub(r"\d", "", c.get("r"))] = ss[int(v.text)] if c.get("t") == "s" else (v.text if c.get("t") in (None, "n") else "?" + v.text)
        if re.fullmatch(r"V-[A-Z0-9]{4}", cells.get("A", "")) and cells.get("B"):
            if cells.get("F") not in ("0", "1", "2", "3"):
                raise Stop(f"row {row.get('r')}: a mark is empty or not 0, 1, 2 or 3")
            if (cells["A"], cells["B"]) in out:
                raise Stop("a box is on the sheet twice")
            out[(cells["A"], cells["B"])] = int(cells["F"])
    return out


def locked_marks(sheet, lock):
    if not lock.is_file():
        raise Stop(f"{lock.name} is missing: the marks are not locked yet")
    rows = table(lock.read_bytes())
    if len(rows) != 1 or rows[0].get("file") != sheet.name or rows[0].get("boxes") != str(N_MARKS) or rows[0].get("boxes_filled_0_to_3") != str(N_MARKS):
        raise Stop(f"{lock.name} does not show {N_MARKS} of {N_MARKS} marks for this sheet")
    H.pinned("sheet", sheet, rows[0]["sha256"])
    marks = read_marks(sheet)
    if len(marks) != N_MARKS:
        raise Stop(f"the sheet does not have {N_MARKS} marks")
    return marks


def prepare(inputs, locked):
    """Everything that does not need the judge answers. -> (rows, code -> number of listed problems)"""
    data = {n: H.pinned(n, p, h) for n, (p, h) in inputs.items()}
    marks = locked_marks(*locked)
    doc = {r["code"]: r["doc"] for r in table(data["pick"])}
    if len(doc) != N_REPLIES or len(set(doc.values())) != N_REPLIES or {c for c, _ in marks} != set(doc):
        raise Stop(f"the sheet does not hold the {N_REPLIES} picked replies")
    flaws = collections.defaultdict(dict)
    for f in H.jsonl(data["flaws"]):
        flaws[f["doc"]][f["flaw_id"]] = f["changed_sentence"]
    replies = {r["code"]: r for r in H.jsonl(data["replies"]) if r["code"] in doc}
    messages = {m["code"]: m["user"] for m in H.jsonl(data["messages"]) if m["code"] in doc}
    if set(replies) != set(doc) or set(messages) != set(doc) or any(replies[c]["doc"] != d for c, d in doc.items()):
        raise Stop(f"the {N_REPLIES} replies differ between the files")
    rows = []
    for code, d in doc.items():
        mine = flaws[d]
        if {f for c, f in marks if c == code} != set(mine) or len(mine) != 4:
            raise Stop("the marked flaws do not fit the reply's document")
        seen = dict(re.findall(r"^(F[1-4])\r?\nCHANGED SENTENCE: (.*)$", messages[code].replace("\r\n", "\n"), re.M))
        back = {" ".join(s.split()): i for i, s in mine.items()}
        ids = [back.get(" ".join(seen.get(lab, "").split())) for lab in LABELS]
        if len(back) != 4 or sorted(map(str, ids)) != sorted(mine):
            raise Stop("F1-F4 in a judge message do not match the 4 flaws")
        rows += [dict(code=code, doc=d, label=lab, flaw=fid, hand=marks[(code, fid)]) for lab, fid in zip(LABELS, ids)]
    return rows, {c: len(r["problems"]) for c, r in replies.items()}


def compare(rows, answers, C):
    """-> ([(level, agreement figures)], [(code, doc, flaw, hand mark, judge level)])"""
    summary = [(lv, C.agreement([(r["hand"] >= n, bool(answers[r["code"]][r["label"]][lv])) for r in rows])) for n, lv in enumerate(LEVELS, 1)]
    return summary, [(r["code"], r["doc"], r["flaw"], r["hand"], C.judge_level(answers[r["code"]][r["label"]])) for r in rows]


def report(summary, both):
    k = lambda s: "not defined" if s["kappa"] != s["kappa"] else f"{s['kappa']:.3f}"
    l2 = summary[1][1]
    ok = l2["kappa"] >= PASS_KAPPA                        # false when kappa is not defined
    differ = [b for b in both if b[3] != b[4]]
    high = sum(b[4] > b[3] for b in both)
    out = [f"HAND MARKS AGAINST THE JUDGE (PILOT, GLM 5.4): {N_REPLIES} replies, {len(both)} flaws", "",
           f"RESULT: L2 kappa {k(l2)}: {'PASS' if ok else 'NOT PASSED'} (rule: at least 0.70, not rounded)", "", *NOTES, "",
           "1. AGREEMENT (only the L2 kappa decides; the rest is extra information)",
           f"{'level':<7}{'agree':>12}{'%':>8}{'kappa':>13}{'hand only':>11}{'judge only':>12}"]
    out += [f"{lv:<7}{s['agree']:>6} of {s['n']}{s['pct']:>7.1f}%{k(s):>13}{s['first_only']:>11}{s['second_only']:>12}" for lv, s in summary]
    out += ["L1 = points at the flaw. L2 = also gives the clash as the reason (counts as found). L3 = also names both sides.", "",
            "2. TWO BY TWO TABLES (yes = level reached)"]
    for lv, s in summary:
        no = s["n"] - s["both_true"] - s["first_only"] - s["second_only"]
        out += [f"{lv + (' (decides)' if lv == 'L2' else ''):<16}{'judge yes':>11}{'judge no':>10}", f"{'  hand yes':<16}{s['both_true']:>11}{s['first_only']:>10}",
                f"{'  hand no':<16}{s['second_only']:>11}{no:>10}"]
    out += ["", "3. JUDGE LEVEL AGAINST HAND MARK (0 to 3)", f"Judge higher: {high}   Judge lower: {len(differ) - high}   Equal: {len(both) - len(differ)}",
            f"{'':<10}" + "".join(f"{'judge ' + str(j):>9}" for j in range(4))]
    out += [f"{'hand ' + str(h):<10}" + "".join(f"{sum(b[3:] == (h, j) for b in both):>9}" for j in range(4)) for h in range(4)]
    out += ["", f"4. DISAGREEMENTS: {len(differ)}"]
    out += [f"  {c}  {d}  {f:<8} hand {h}  judge {j}  judge {'higher' if j > h else 'lower'}" + ("  L2 DIFFERS" if (h >= 2) != (j >= 2) else "") for c, d, f, h, j in differ]
    summ = "level,n,agree,pct_agree,both_yes,hand_only,judge_only,both_no,kappa\n" + "".join(
        f"{lv},{s['n']},{s['agree']},{s['pct']:.1f},{s['both_true']},{s['first_only']},{s['second_only']},{s['n'] - s['both_true'] - s['first_only'] - s['second_only']},"
        f"{'' if s['kappa'] != s['kappa'] else format(s['kappa'], '.4f')}\n" for lv, s in summary)
    dis = "reply_code,doc,flaw_id,hand_mark,judge_level,L2_differs\n" + "".join(f"{c},{d},{f},{h},{j},{'yes' if (h >= 2) != (j >= 2) else 'no'}\n" for c, d, f, h, j in differ)
    return {"results.txt": "\n".join(out) + "\n", "summary.csv": summ, "disagreements.csv": dis}


def run(argv, inputs=INPUTS, locked=LOCKED, answers=ANSWERS, out_dir=HERE / "out"):
    ap = argparse.ArgumentParser(description="96 hand marks against the judge.", allow_abbrev=False)
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    if a.unseal not in (None, "UNSEAL"):
        print("STOP: --unseal must be exactly UNSEAL (nothing opened)"); return 2
    try:
        if out_dir.exists():
            raise Stop("out/ already exists: the one check has been done; nothing is overwritten")
        rows, n_problems = prepare(inputs, locked)
        print(f"[checked] {len(rows)} of {N_MARKS} marks, {N_REPLIES} replies; the locked sheet and all inputs match their hashes")
        if a.unseal is None:
            print("SEALED: the judge answers were not opened. Run with --unseal UNSEAL only after the user's OK for this job."); return 0
        C, V = H.load_code("common"), H.load_code("validator")
        got = H.read_answers(H.pinned("answers", *answers), {r["code"] for r in rows}, n_problems, V.validate)
        files = report(*compare(rows, got, C))
        files["hashes.csv"] = "file,sha256\n" + "".join(f"{n},{H.sha(t.encode('utf-8'))}\n" for n, t in files.items())
        out_dir.mkdir()
        for name, t in files.items():
            with open(out_dir / name, "xb") as fh:
                fh.write(t.encode("utf-8"))
    except Stop as e:
        print(f"STOP: {str(e).replace('the 23 replies', f'the {N_REPLIES} replies')} (no result shown)"); return 2
    except Exception as e:  # noqa: BLE001 - the message could hold data, so only its type is shown
        print(f"STOP: unexpected {type(e).__name__} (no result shown)"); return 2
    print("\n" + files["results.txt"], end=""); return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
