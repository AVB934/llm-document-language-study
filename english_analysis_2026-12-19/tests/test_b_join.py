"""Tests for join.py (job b). No network, no model calls; outputs go to temp folders. Run: python -I tests/test_b_join.py"""
import csv, json, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                      # noqa: E402
import compare                          # noqa: E402
import join                             # noqa: E402
import seal as S                        # noqa: E402
from test_a_compare import make_fake, quiet, hand_file  # noqa: E402

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def fake_tests():
    print("\n--- fake data ---")
    tmp = Path(tempfile.mkdtemp(prefix="eb_fake_"))
    ins, run, docs, allc = make_fake(tmp)
    none = tmp / "none.csv"
    res, screen = quiet(join.run, ["--run-dir", str(run), "--out", "j1"], ins=ins, check10_file=none, out_root=tmp / "out")
    ok = isinstance(res, dict)
    check("fake join runs", ok)
    if ok:
        check("joined 3 open answered replies -> 12 rows", len(res["answers"]) == 3 and len(res["rows"]) == 12)
        check("left out: failed, invalid_json, invalid_on_recheck", sorted(w for _, w in res["left"]) == ["failed", "invalid_json", "invalid_on_recheck"])
        check("sealed, not read: 11 (1 test + 10 hand-check, no marks file)", res["n_sealed"] == 11)
        r = [x for x in res["rows"] if x[0] == "D1|mA|1"]
        check("latest record used (D1|mA|1 retry ok): levels 3,2,0,1 in F1-F4 order", [x[10] for x in r] == [3, 2, 0, 1] and [x[6] for x in r] == C.LABELS)
        check("flaw ids and slots from judge_inputs order / answer key", [x[4] for x in r] == docs["D1"] and [x[5] for x in r] == ["S1", "S2", "S3", "S4"])
        check("score_20 = parsed total; total_differs carried", all(x[12] == 15 and x[13] is False for x in res["rows"]))
        check("R-code judge record joined under its call_id", any(x[0] == "D2|mA|1" for x in res["rows"]))
        head = next(csv.reader(open(res["out"] / "join_flaw_rows.csv", encoding="utf-8")))
        check("CSV header = agreed columns (+ replica, label, judge_level, problem_no)", head == join.JOIN_HEADER)
        check("no sealed reply in the output", not any(x[0] == "D2|mA|2" for x in res["rows"]))
    res, _ = quiet(join.run, ["--run-dir", str(run), "--out", "j2"], ins=ins, check10_file=hand_file(tmp / "c10.csv", []), out_root=tmp / "out")
    check("marks file present: 10 hand-check replies join too (13 replies, sealed 1)", isinstance(res, dict) and len(res["answers"]) == 13 and res["n_sealed"] == 1)
    res, _ = quiet(join.run, ["--run-dir", str(run), "--out", "j3", "--unseal", "UNSEAL"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("FAKE data only: --unseal UNSEAL joins all 14 answered replies, sealed 0", isinstance(res, dict) and len(res["answers"]) == 14 and res["n_sealed"] == 0)
    res, _ = quiet(join.run, ["--run-dir", str(run), "--out", "j4", "--unseal", "yes"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("--unseal with another word -> STOP", isinstance(res, SystemExit) and "exactly UNSEAL" in str(res))
    res, _ = quiet(join.run, ["--run-dir", str(run), "--out", "j1"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("existing output folder refused", isinstance(res, SystemExit) and "already exists" in str(res))
    with open(run / "calls.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"model": C.JUDGE_MODEL, "code": "D9|mA|1", "status": "failed"}) + "\n")
    res, _ = quiet(join.run, ["--run-dir", str(run), "--out", "j5"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("judge record for a reply not in the parsed file -> STOP", isinstance(res, SystemExit) and "not in the parsed file" in str(res))


def real_tests():
    print("\n--- real data (sealed: practice + the 10 hand-check replies) ---")
    tmp = Path(tempfile.mkdtemp(prefix="eb_real_"))
    res, screen = quiet(join.run, ["--out", "j"], out_root=tmp)
    ok = isinstance(res, dict)
    check("join on judge_pilot_run1 runs", ok)
    if not ok:
        print(res, screen); return
    print("   " + "\n   ".join(l for l in screen.splitlines() if l.strip()))
    check("30 open replies joined (120 rows); 10 failed left out; 320 sealed, not read",
          len(res["answers"]) == 30 and len(res["rows"]) == 120 and sorted(w for _, w in res["left"]) == ["failed"] * 10 and res["n_sealed"] == 320)
    ins = C.real_inputs(check=False)
    sl = S.Seal(ins)
    check("every joined reply is open under the seal", all(sl.ok(x[0]) for x in res["rows"]))
    r2c, _ = C.load_code_key(ins)
    jrows = {(x[0], x[4]): x for x in res["rows"]}
    for name, hand in (("practice", C.PRACTICE_LEVELS), ("check-10", S.CHECK10_FILE)):
        cr, _ = quiet(compare.run, ["--run-dir", "judge_pilot_run1", "--hand", str(hand), "--out", "c_" + name], out_root=tmp)
        same = isinstance(cr, dict) and all(
            jrows[(r2c[row[1]], row[3])][7:12] == [row[8], row[9], row[10], row[7], row[11]] and jrows[(r2c[row[1]], row[3])][5] == row[4]
            for row in cr["rows"])
        check(f"join rows = compare rows for the {name} set (L1-L3, level, problem_no, slot)", same and len(cr["rows"]) == (80 if name == "practice" else 40))
    p = subprocess.run([sys.executable, "-I", "join.py", "--help"], cwd=str(C.HERE), capture_output=True, text=True)
    check("python -I join.py --help starts", p.returncode == 0 and "--run-dir" in p.stdout)


if __name__ == "__main__":
    fake_tests()
    real_tests()
    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
