"""compare_hand24.py (2026-12-26, PILOT round): the user's 24-reply hand marks against the judge (GLM 5.3 Flash), 23 replies.

  python -I -X utf8 compare_hand24.py                    checks the marks and inputs only; the judge answers are NOT opened
  python -I -X utf8 compare_hand24.py --unseal UNSEAL    the comparison; only after the user's OK for this one job

PASS RULE, fixed by the user before the answers were opened: Cohen's kappa on L2 of at least 0.70 over all 23 replies (92 flaws).
P-ZDVF is left out (no usable judge answer). Also reported: L1, L2, L3 agreement, every disagreement (hand mark not equal to judge
level) by reply code and flaw, and L2 separately for the marks locked before the totals were opened.
Sealing: of the judge file, only the lines of the 23 replies are parsed; the other lines are only hashed with the file and skipped by
their blind code. The code key (study model names) is never opened. Error texts hold no data. No network, no API key, no .env.
F1-F4 are matched to flaw ids by the changed sentence in the very message the judge got. The maths is common.py's agreement().
Writes out/ (must not exist): results.txt, summary.csv, disagreements.csv, hashes.csv.
"""
import argparse, collections, hashlib, importlib.util, json, re, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROUND, ROOT = HERE.parent, HERE.parent.parent
JUDGE, LEFT_OUT, PASS_KAPPA = "zai-glm-5-3-flash", "P-ZDVF", 0.70
N_LOCKED = 36
LABELS, LEVELS = ("F1", "F2", "F3", "F4"), ("L1", "L2", "L3")
ANSWERS = (ROUND / "judge_v9" / "runs" / "round480" / "calls.jsonl", "2844402e600d9d7fc55282bb8a237f3e635728f54fdb09118f0dde0a0bfcadb4")
REAL_INPUTS = {
    "final": (ROUND / "handcheck_locked_final_2026-12-26" / "handmark_round_24_easy_layout_FINAL_LOCKED_2026-12-26.xlsx", "ed2e7e2ae331df0f72c51acac41496bcf787cc37e5572b2899e7d7eda02d269b"),
    "early": (ROUND / "handcheck_locked_2026-12-26" / "handmark_round_24_easy_layout_LOCKED_2026-12-26.xlsx", "0e1d9d3029b61acb19724a86624eb607160300a707b024b52ab0a44c3af07f23"),
    "pick": (ROUND / "handcheck" / "handcheck_round_pick.csv", "5fb3099b24371019273b3bb1ec7913d6a4c805fc314c6722b332a220619d395a"),
    "replies": (ROUND / "judge_inputs" / "judge_inputs_round.jsonl", "e7f232a015397e136232d5127b127872f4e6eaa1d1792d0cc8f57284c0924160"),
    "flaws": (ROOT / "judge_2026-12-16" / "judge_inputs_2026-12-16.jsonl", "0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c"),
    "messages": (ROUND / "judge_v9" / "runs" / "round480" / "messages.jsonl", "863a8b2d41b7de8f6e59affa421bcde8ede054905537db7971fc9a545999475f")}
CODE = {"common": (ROOT / "english_analysis_2026-12-19" / "common.py", "f320c07a17df13484c62ab01159af892367e82a78f2113cfb2e27d924f98dff6"),
        "validator": (ROOT / "judge_2026-12-16" / "validate_judge_output.py", "5773aca974820088854f6a3c58ad0dfd656bee8d195d41a33d0d235f15973cf6")}
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


class Stop(Exception):
    """Its text never holds data from the judge file."""


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pinned(name, path, want):
    b = Path(path).read_bytes()
    if sha(b) != want:
        raise Stop(f"{name}: hash differs from the pinned value")
    return b


def load_code(name):
    path, want = CODE[name]
    pinned(name, path, want)
    sp = importlib.util.spec_from_file_location(name + "_readonly", path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


def jsonl(b):
    return [json.loads(x) for x in b.decode("utf-8").split("\n") if x.strip()]


def read_marks(path):
    """[(row, code, flaw_id, mark or None)] from columns A, B, F of the marking sheet."""
    with zipfile.ZipFile(path) as z:
        ss = ["".join(t.text or "" for t in si.iter(NS + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    out = []
    for row in root.iter(NS + "row"):
        cells = {}
        for c in row.iter(NS + "c"):
            v = c.find(NS + "v")
            if v is not None and v.text is not None:
                cells[re.sub(r"\d", "", c.get("r"))] = ss[int(v.text)] if c.get("t") == "s" else (v.text if c.get("t") in (None, "n") else "?" + v.text)
        if re.fullmatch(r"P-[A-Z0-9]{4}", cells.get("A", "")) and cells.get("B"):
            m = cells.get("F")
            if m is not None and m not in ("0", "1", "2", "3"):
                raise Stop(f"row {row.get('r')}: a mark is not 0, 1, 2 or 3")
            out.append((int(row.get("r")), cells["A"], cells["B"], None if m is None else int(m)))
    return out


def prepare(inputs):
    """Checks everything that does not need the judge answers. -> (rows, n_problems)"""
    data = {n: pinned(n, p, h) for n, (p, h) in inputs.items()}
    final, early = read_marks(inputs["final"][0]), read_marks(inputs["early"][0])
    if [r[:3] for r in final] != [r[:3] for r in early]:
        raise Stop("the two sheets do not have the same boxes")
    if len(final) != 96 or any(r[3] is None for r in final):
        raise Stop("the final sheet does not have 96 of 96 marks")
    locked = {r[1:3]: r[3] for r in early if r[3] is not None}
    marks = {r[1:3]: r[3] for r in final}
    if len(marks) != 96 or len(locked) != N_LOCKED or any(marks[k] != v for k, v in locked.items()):
        raise Stop("the marks locked earlier are not 36 or were changed")
    doc = {c: d for _, c, d in (ln.split(",") for ln in data["pick"].decode("utf-8").splitlines()[1:])}
    flaws = collections.defaultdict(dict)
    for f in jsonl(data["flaws"]):
        flaws[f["doc"]][f["flaw_id"]] = f["changed_sentence"]
    replies = {r["code"]: r for r in jsonl(data["replies"]) if r["code"] in doc}
    messages = {m["code"]: m["user"] for m in jsonl(data["messages"]) if m["code"] in doc}
    if len(doc) != 24 or LEFT_OUT not in doc or set(doc) != set(replies) or set(doc) != set(messages) or {k[0] for k in marks} != set(doc):
        raise Stop("the 24 replies differ between the files")
    rows = []
    for code, d in doc.items():
        if replies[code]["doc"] != d or {f for c, f in marks if c == code} != set(flaws[d]) or len(flaws[d]) != 4:
            raise Stop("a reply's document or its 4 flaws do not match")
        seen = dict(re.findall(r"^(F[1-4])\r?\nCHANGED SENTENCE: (.*)$", messages[code].replace("\r\n", "\n"), re.M))
        back = {" ".join(s.split()): i for i, s in flaws[d].items()}
        ids = [back.get(" ".join(seen.get(lab, "").split())) for lab in LABELS]
        if len(back) != 4 or sorted(map(str, ids)) != sorted(flaws[d]):
            raise Stop("F1-F4 in a judge message do not match the 4 flaws")
        for lab, fid in zip(LABELS, ids):
            if code != LEFT_OUT:
                rows.append(dict(code=code, label=lab, flaw=fid, hand=marks[(code, fid)], early=(code, fid) in locked))
    return rows, {c: len(r["problems"]) for c, r in replies.items()}


def read_answers(blob, codes, n_problems, validate):
    """Parses ONLY the lines whose blind code (the first "code" field) is in codes."""
    out = {}
    for ln in blob.split(b"\n"):
        m = re.search(rb'"code": ?"([^"]+)"', ln)
        if not m or m.group(1).decode("ascii", "replace") not in codes:
            continue
        r = json.loads(ln)
        if r["code"] != m.group(1).decode() or r["code"] in out:
            raise Stop("a reply is in the judge file twice")
        if r["model_returned"] != JUDGE or r["status"] != "ok" or validate(r["reply"], list(LABELS), n_problems[r["code"]]):
            raise Stop("a judge answer for the 23 replies is not usable")
        out[r["code"]] = {i["id"]: i for i in json.loads(r["reply"])["flaws"]}
    if set(out) != set(codes):
        raise Stop("a judge answer for the 23 replies is missing")
    return out


def compare(rows, answers, C):
    pairs = lambda rs, n: [(r["hand"] >= n, bool(answers[r["code"]][r["label"]][LEVELS[n - 1]])) for r in rs]
    early = [r for r in rows if r["early"]]
    summary = [("all", lv, C.agreement(pairs(rows, n))) for n, lv in enumerate(LEVELS, 1)] + [("locked_before_totals", "L2", C.agreement(pairs(early, 2)))]
    dis = [(r["code"], r["flaw"], r["hand"], C.judge_level(answers[r["code"]][r["label"]]), r["early"]) for r in rows]
    return summary, [d for d in dis if d[2] != d[3]]


def show(rows, summary, dis):
    n = lambda rs: len({r["code"] for r in rs})
    early = [r for r in rows if r["early"]]
    k = lambda s: "not defined" if s["kappa"] != s["kappa"] else f"{s['kappa']:.3f}"
    line = lambda lv, s: f"{lv}: agree {s['agree']} of {s['n']} = {s['pct']:.1f}% (hand only {s['first_only']}, judge only {s['second_only']})"
    ok = summary[1][2]["kappa"] >= PASS_KAPPA            # not rounded; "not defined" is not a pass
    out = [f"HAND MARKS AGAINST THE JUDGE (PILOT round): {n(rows)} replies, {len(rows)} flaws. {LEFT_OUT} left out (no judge answer).", ""]
    out += [line(lv, s) for sc, lv, s in summary if sc == "all"]
    out += [f"L2 kappa: {k(summary[1][2])}   pass rule: at least 0.70   {'PASS' if ok else 'NOT PASSED'}", "",
            f"Marks locked before the totals were opened: {n(early)} replies, {len(early)} flaws", line("L2", summary[3][2]) + f", kappa {k(summary[3][2])}", "",
            f"Disagreements (hand mark not equal to judge level): {len(dis)}"]
    out += [f"  {c}  {f}  hand {h}  judge {j}" + ("  L2 DIFFERS" if (h >= 2) != (j >= 2) else "") + ("  (locked before)" if e else "") for c, f, h, j, e in dis]
    return "\n".join(out) + "\n"


def run(argv, inputs=REAL_INPUTS, answers=ANSWERS, out_dir=HERE / "out"):
    ap = argparse.ArgumentParser(description="Hand marks against the judge, 23 replies.", allow_abbrev=False)
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    if a.unseal not in (None, "UNSEAL"):
        print("STOP: --unseal must be exactly UNSEAL (nothing opened)"); return 2
    try:
        if out_dir.exists():
            raise Stop("out/ already exists; nothing is overwritten")
        rows, n_problems = prepare(inputs)
        codes, n_early = {r["code"] for r in rows}, sum(r["early"] for r in rows)
        print(f"[checked] 96 of 96 marks, {N_LOCKED} locked marks unchanged; to compare: {len(codes)} replies, {len(rows)} flaws, {n_early} of them locked before the totals")
        if a.unseal is None:
            print("SEALED: the judge answers were not opened. Run with --unseal UNSEAL only after the user's OK for this job."); return 0
        C, V = load_code("common"), load_code("validator")
        got = read_answers(pinned("answers", *answers), codes, n_problems, V.validate)
        summary, dis = compare(rows, got, C)
        text = show(rows, summary, dis)
        num = lambda x: "" if x != x else f"{x:.4f}"
        files = {"results.txt": text,
                 "summary.csv": "marks,level,n,agree,pct_agree,both_true,hand_only,judge_only,kappa\n" + "".join(
                     f"{sc},{lv},{s['n']},{s['agree']},{s['pct']:.1f},{s['both_true']},{s['first_only']},{s['second_only']},{num(s['kappa']) if lv == 'L2' else ''}\n" for sc, lv, s in summary),
                 "disagreements.csv": "reply_code,flaw_id,hand_mark,judge_level,locked_before_totals\n" + "".join(f"{c},{f},{h},{j},{'yes' if e else 'no'}\n" for c, f, h, j, e in dis)}
        files["hashes.csv"] = "file,sha256\n" + "".join(f"{n},{sha(t.encode('utf-8'))}\n" for n, t in files.items())
        out_dir.mkdir()
        for name, t in files.items():
            with open(out_dir / name, "xb") as fh:
                fh.write(t.encode("utf-8"))
    except Stop as e:
        print(f"STOP: {e} (no result shown)"); return 2
    except Exception as e:  # noqa: BLE001 - the message could hold data, so only its type is shown
        print(f"STOP: unexpected {type(e).__name__} (no result shown)"); return 2
    print(text, end=""); return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
