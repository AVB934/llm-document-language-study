"""compare_flash24.py (2026-12-27, PILOT round 2): second hand check. The user's 96 locked hand marks (24 new Mistral 5 Flash replies)
against the judge.

  python -I -B -X utf8 compare_flash24.py                    checks the marks and inputs only; the judge answers are NOT opened
  python -I -B -X utf8 compare_flash24.py --unseal UNSEAL    the comparison; only after the user's OK for this one job

PASS RULE, set by the user before any result of this check was opened (../handcheck_flash24/pass_rule_flash24.md): Cohen's kappa on L2 of
at least 0.70 over the 96 flaws, not rounded. If kappa is not defined, that is not a pass. Percent agreement, L1 and L3 are extra
information only. The first check (10 replies) stays NOT PASSED, and both checks are reported.
Needs ../handcheck_flash24/hashes_locked_flash24.csv, written when the marks are locked (file, locked_utc, boxes, boxes_filled_0_to_3,
sha256, as in the first check). Without it, or if the sheet changed after locking, the script stops.
Same method and tables as the first check: compare_flash10.py is loaded unchanged (hash-pinned). Only the lines of the 24 replies are
parsed. The marking key, the study model list and the first check's results are not used. No network, no API key, no .env.
Writes out/ (must not exist): results.txt, summary.csv, disagreements.csv, hashes.csv.
"""
import argparse, collections, csv, hashlib, importlib.util, io, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROUND = HERE.parent
FIRST = ROUND / "compare_flash10" / "compare_flash10.py"
if hashlib.sha256(FIRST.read_bytes()).hexdigest() != "e708eaa9ca2d2801bffa1bcf57cec36581de62a95f103758f4ad5c7011a13279":
    raise SystemExit("STOP: compare_flash10.py hash differs from the pinned value")
_s = importlib.util.spec_from_file_location("compare_flash10_readonly", FIRST)
F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)
H, Stop, LABELS, PASS_KAPPA = F.H, F.Stop, F.LABELS, F.PASS_KAPPA
N_REPLIES, N_MARKS = 24, 96
HC = ROUND / "handcheck_flash24"
ANSWERS = F.ANSWERS
LOCKED = (HC / "handmark_flash_24_easy_layout.xlsx", HC / "hashes_locked_flash24.csv")
INPUTS = {
    "pass rule": (HC / "pass_rule_flash24.md", "b72f245aeb4b746817b7daa1703780ad1d591bab679c80069b4643818eb59124"),
    "pick": (HC / "handcheck_flash24_pick.csv", "e1e88a414e3ef2ad74aaecf398b9fed80bb4d8775d4aef67dba51bca5b2c3cc3"),
    "first pick": (ROUND / "handcheck_flash10" / "handcheck_flash10_pick.csv", "f3a936f052d6262b95b59e1cd576cafa8c2c79384aaf83ed478a21b7842a3a99"),
    **{n: F.INPUTS[n] for n in ("replies", "flaws", "messages")}}


def table(b):
    return list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"), newline="")))


def locked_marks(sheet, lock):
    """The marks, only if the lock file exists and the sheet is still the locked one."""
    if not lock.is_file():
        raise Stop(f"{lock.name} is missing: the marks are not locked yet")
    rows = table(lock.read_bytes())
    if len(rows) != 1 or rows[0].get("file") != sheet.name or rows[0].get("boxes") != str(N_MARKS) or rows[0].get("boxes_filled_0_to_3") != str(N_MARKS):
        raise Stop(f"{lock.name} does not show {N_MARKS} of {N_MARKS} marks for this sheet")
    H.pinned("sheet", sheet, rows[0]["sha256"])
    marks = F.read_marks(sheet)
    if len(marks) != N_MARKS:
        raise Stop(f"the sheet does not have {N_MARKS} marks")
    return marks


def prepare(inputs, locked):
    """Everything that does not need the judge answers. -> (rows, code -> number of listed problems)"""
    data = {n: H.pinned(n, p, h) for n, (p, h) in inputs.items()}
    marks = locked_marks(*locked)
    doc = {r["code"]: r["doc"] for r in table(data["pick"])}
    if len(doc) != N_REPLIES or {c for c, _ in marks} != set(doc):
        raise Stop(f"the sheet does not hold the {N_REPLIES} picked replies")
    if set(doc) & {r["code"] for r in table(data["first pick"])}:
        raise Stop("a reply of the first check is in this check")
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
        rows += [dict(code=code, label=lab, flaw=fid, hand=marks[(code, fid)]) for lab, fid in zip(LABELS, ids)]
    return rows, {c: len(r["problems"]) for c, r in replies.items()}


def report(summary, both):
    """The first check's report with this check's numbers and wording."""
    files = F.report(summary, both)
    text = files["results.txt"]
    for old, new in (("10 replies, 40 flaws", f"{N_REPLIES} new replies, {N_MARKS} flaws (second check)"),
                     ("1. AGREEMENT\n", "1. AGREEMENT (only the L2 kappa decides; percent agreement is extra information)\n")):
        if text.count(old) != 1:
            raise Stop("the report text is not as expected")
        text = text.replace(old, new)
    files["results.txt"] = text + "\nThe first check (10 replies, 40 flaws) stays NOT PASSED. Both checks are reported.\n"
    return files


def run(argv, inputs=INPUTS, locked=LOCKED, answers=ANSWERS, out_dir=HERE / "out"):
    ap = argparse.ArgumentParser(description="96 hand marks against the judge.", allow_abbrev=False)
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    if a.unseal not in (None, "UNSEAL"):
        print("STOP: --unseal must be exactly UNSEAL (nothing opened)"); return 2
    try:
        if out_dir.exists():
            raise Stop("out/ already exists; nothing is overwritten")
        rows, n_problems = prepare(inputs, locked)
        print(f"[checked] {len(rows)} of {N_MARKS} marks, {N_REPLIES} new replies; the locked sheet and all inputs match their hashes")
        if a.unseal is None:
            print("SEALED: the judge answers were not opened. Run with --unseal UNSEAL only after the user's OK for this job."); return 0
        C, V = H.load_code("common"), H.load_code("validator")
        got = H.read_answers(H.pinned("answers", *answers), {r["code"] for r in rows}, n_problems, V.validate)
        files = report(*F.compare(rows, got, C))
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
