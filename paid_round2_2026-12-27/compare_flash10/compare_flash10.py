"""compare_flash10.py (2026-12-27, PILOT round 2): the user's 40 locked hand marks (10 Mistral 5 Flash replies) against the judge.

  python -I -B -X utf8 compare_flash10.py                    checks the marks and inputs only; the judge answers are NOT opened
  python -I -B -X utf8 compare_flash10.py --unseal UNSEAL    the comparison; only after the user's OK for this one job

PASS RULE, set by the user before the judge ran (../handcheck_flash10/pass_rule_flash10.md): Cohen's kappa on L2 of at least 0.70 over
the 40 flaws, not rounded. If kappa is not defined, that is not a pass. L1 and L3 are reported only.
Shows: agreement and kappa at L1, L2, L3; how often the judge's level (0 to 3) is higher than, lower than or equal to the hand mark; a
table of mark against level; every disagreement by blind code and flaw.
Same method as paid round 1: compare_hand24.py is loaded unchanged (hash-pinned) for reading judge answers, and the maths is common.py's.
Only the lines of the 10 replies are parsed. The marking key and the study model list are not used. No network, no API key, no .env.
Writes out/ (must not exist): results.txt, summary.csv, disagreements.csv, hashes.csv.
"""
import argparse, collections, hashlib, importlib.util, re, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROUND, ROOT = HERE.parent, HERE.parent.parent
OLD = ROOT / "paid_round_2026-12-22" / "handcheck_compare_2026-12-26" / "compare_hand24.py"
if hashlib.sha256(OLD.read_bytes()).hexdigest() != "4e91810ea5b7814626b0d88a9a62ec2a96908e84b4f4e727b345efdbb40df19d":
    raise SystemExit("STOP: compare_hand24.py hash differs from the pinned value")
_s = importlib.util.spec_from_file_location("compare_hand24_readonly", OLD)
H = importlib.util.module_from_spec(_s); _s.loader.exec_module(H)
Stop, NS, LABELS, LEVELS, PASS_KAPPA = H.Stop, H.NS, H.LABELS, H.LEVELS, H.PASS_KAPPA
ANSWERS = (ROUND / "judge_runs" / "round2" / "calls.jsonl", "4f2adab2c30d45ce39f2c88b770260464d84c987344c76a392428aabce2781b7")
INPUTS = {
    "sheet": (ROUND / "handcheck_flash10" / "handmark_flash_10_easy_layout.xlsx", "3bc487db077fcd7f0ee79cac9eea3e6e636d1596e68ace02062ef4f8b3d996ef"),
    "replies": (ROUND / "judge_inputs" / "judge_inputs_round.jsonl", "7b5c1a0bb6063a0021b10fe5801a70ad129d0ba2f26eda38084cdb04da8ed1d3"),
    "flaws": (ROOT / "judge_2026-12-16" / "judge_inputs_2026-12-16.jsonl", "0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c"),
    "messages": (ROUND / "judge_runs" / "round2" / "messages.jsonl", "ab66dee40a2ff95d8a73f0d0b465ee6cc9d61dfd00f722185103ceca08561ad4")}


def read_marks(path):
    """{(code, flaw_id): mark} from columns A, B, F, as in paid round 1, for the Q- codes of this round."""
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
        if re.fullmatch(r"Q-[A-Z0-9]{4}", cells.get("A", "")) and cells.get("B"):
            if cells.get("F") not in ("0", "1", "2", "3"):
                raise Stop(f"row {row.get('r')}: a mark is empty or not 0, 1, 2 or 3")
            if (cells["A"], cells["B"]) in out:
                raise Stop("a box is on the sheet twice")
            out[(cells["A"], cells["B"])] = int(cells["F"])
    return out


def prepare(inputs):
    """Everything that does not need the judge answers. -> (rows, code -> number of listed problems)"""
    data = {n: H.pinned(n, p, h) for n, (p, h) in inputs.items()}
    marks = read_marks(inputs["sheet"][0])
    codes = list(dict.fromkeys(c for c, _ in marks))
    if len(marks) != 40 or len(codes) != 10:
        raise Stop("the sheet does not have 40 marks for 10 replies")
    flaws = collections.defaultdict(dict)
    for f in H.jsonl(data["flaws"]):
        flaws[f["doc"]][f["flaw_id"]] = f["changed_sentence"]
    replies = {r["code"]: r for r in H.jsonl(data["replies"]) if r["code"] in codes}
    messages = {m["code"]: m["user"] for m in H.jsonl(data["messages"]) if m["code"] in codes}
    if set(replies) != set(codes) or set(messages) != set(codes) or len({r["doc"] for r in replies.values()}) != 10:
        raise Stop("the 10 replies differ between the files")
    rows = []
    for code in codes:
        mine = flaws[replies[code]["doc"]]
        if {f for c, f in marks if c == code} != set(mine) or len(mine) != 4:
            raise Stop("the marked flaws do not fit the reply's document")
        seen = dict(re.findall(r"^(F[1-4])\r?\nCHANGED SENTENCE: (.*)$", messages[code].replace("\r\n", "\n"), re.M))
        back = {" ".join(s.split()): i for i, s in mine.items()}
        ids = [back.get(" ".join(seen.get(lab, "").split())) for lab in LABELS]
        if len(back) != 4 or sorted(map(str, ids)) != sorted(mine):
            raise Stop("F1-F4 in a judge message do not match the 4 flaws")
        rows += [dict(code=code, label=lab, flaw=fid, hand=marks[(code, fid)]) for lab, fid in zip(LABELS, ids)]
    return rows, {c: len(r["problems"]) for c, r in replies.items()}


def compare(rows, answers, C):
    summary = [(lv, C.agreement([(r["hand"] >= n, bool(answers[r["code"]][r["label"]][lv])) for r in rows])) for n, lv in enumerate(LEVELS, 1)]
    return summary, [(r["code"], r["flaw"], r["hand"], C.judge_level(answers[r["code"]][r["label"]])) for r in rows]


def report(summary, both):
    k = lambda s: "not defined" if s["kappa"] != s["kappa"] else f"{s['kappa']:.3f}"
    ok = summary[1][1]["kappa"] >= PASS_KAPPA
    high, low = [b for b in both if b[3] > b[2]], [b for b in both if b[3] < b[2]]
    out = ["HAND MARKS AGAINST THE JUDGE (PILOT round 2, Mistral 5 Flash): 10 replies, 40 flaws", "", "1. AGREEMENT",
           f"{'level':<7}{'agree':>12}{'%':>8}{'kappa':>13}{'hand only':>11}{'judge only':>12}"]
    out += [f"{lv:<7}{s['agree']:>6} of {s['n']}{s['pct']:>7.1f}%{k(s):>13}{s['first_only']:>11}{s['second_only']:>12}" for lv, s in summary]
    out += ["", f"PASS RULE: L2 kappa at least 0.70. L2 kappa {k(summary[1][1])}: {'PASS' if ok else 'NOT PASSED'}", "",
            "2. JUDGE LEVEL AGAINST HAND MARK (0 to 3)", f"Judge higher: {len(high)}", f"Judge lower:  {len(low)}", f"Equal:        {len(both) - len(high) - len(low)}", "",
            f"{'':<10}" + "".join(f"{'judge ' + str(j):>9}" for j in range(4))]
    out += [f"{'hand ' + str(h):<10}" + "".join(f"{sum(b[2:] == (h, j) for b in both):>9}" for j in range(4)) for h in range(4)]
    out += ["", f"3. DISAGREEMENTS: {len(high) + len(low)}"]
    out += [f"  {c}  {f:<8} hand {h}  judge {j}  judge {'higher' if j > h else 'lower'}" + ("  L2 DIFFERS" if (h >= 2) != (j >= 2) else "") for c, f, h, j in both if h != j]
    summ = "level,n,agree,pct_agree,both_true,hand_only,judge_only,kappa\n" + "".join(
        f"{lv},{s['n']},{s['agree']},{s['pct']:.1f},{s['both_true']},{s['first_only']},{s['second_only']},{'' if s['kappa'] != s['kappa'] else format(s['kappa'], '.4f')}\n" for lv, s in summary)
    dis = "reply_code,flaw_id,hand_mark,judge_level\n" + "".join(f"{c},{f},{h},{j}\n" for c, f, h, j in both if h != j)
    return {"results.txt": "\n".join(out) + "\n", "summary.csv": summ, "disagreements.csv": dis}


def run(argv, inputs=INPUTS, answers=ANSWERS, out_dir=HERE / "out"):
    ap = argparse.ArgumentParser(description="40 hand marks against the judge.", allow_abbrev=False)
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    if a.unseal not in (None, "UNSEAL"):
        print("STOP: --unseal must be exactly UNSEAL (nothing opened)"); return 2
    try:
        if out_dir.exists():
            raise Stop("out/ already exists; nothing is overwritten")
        rows, n_problems = prepare(inputs)
        print("[checked] 40 of 40 marks, 10 replies to 10 documents; the locked sheet and all inputs match their hashes")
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
        print(f"STOP: {str(e).replace('the 23 replies', 'the 10 replies')} (no result shown)"); return 2
    except Exception as e:  # noqa: BLE001 - the message could hold data, so only its type is shown
        print(f"STOP: unexpected {type(e).__name__} (no result shown)"); return 2
    print("\n" + files["results.txt"], end=""); return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
