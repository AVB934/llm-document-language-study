"""Tests for repeat.py (job d). No network, no model calls; outputs go to temp folders. Run: python -I tests/test_d_repeat.py"""
import json, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                      # noqa: E402
import repeat as R                      # noqa: E402
import seal as S                        # noqa: E402
from test_a_compare import make_fake, quiet, hand_file  # noqa: E402

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def reply(levels):
    return json.dumps({"flaws": [{"id": lab, "L1": lv >= 1, "L2": lv >= 2, "L3": lv >= 3, "problem_no": 1 if lv else 0}
                                 for lab, lv in zip(C.LABELS, levels)]})


def fake_tests():
    print("\n--- fake data ---")
    tmp = Path(tempfile.mkdtemp(prefix="ed_fake_"))
    ins, run_a, docs, allc = make_fake(tmp)
    run_b = tmp / "run_b"; run_b.mkdir()
    J = C.JUDGE_MODEL
    ok = lambda c, lv: {"model": J, "code": c, "status": "ok", "reply": reply(lv)}
    lines = [ok("D1|mA|1", [3, 2, 1, 1]),            # A [3,2,0,1]: F3 differs at L1
             ok("D1|mB|1", [1, 1, 1, 1]),            # A latest failed -> left out
             ok("D2|mA|1", [2, 0, 0, 3]),            # same as A (A has it under its R-code)
             {"model": J, "code": "D2|mB|1", "status": "failed"}, ok("D2|mB|1", [0, 1, 3, 0]),   # latest ok; A [0,1,2,0]: F3 differs at L3
             ok("D1|mB|2", [0, 0, 0, 0]),            # A fails the re-check -> left out
             ok("D2|mA|2", [3, 3, 3, 3])]            # sealed test reply
    lines += [ok(c, [2, 2, 2, 2]) for r, c in allc.items() if r in S.CHECK10_CODES]
    with open(run_b / "calls.jsonl", "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(x) + "\n" for x in lines)
    none = tmp / "none.csv"
    res, screen = quiet(R.run, ["--run-a", str(run_a), "--run-b", str(run_b), "--out", "r1"], ins=ins, check10_file=none, out_root=tmp / "out")
    good = isinstance(res, dict)
    check("fake repeat runs", good)
    if good:
        sm = {(r[0], r[1]): r for r in res["summary"]}
        check("answered in both: 3 replies; sealed, not read 11; left out 3", len(res["both"]) == 3 and res["n_sealed"] == 11 and len(res["left"]) == 3)
        check("left-out reasons per run (A failed / A invalid_json + B no_record / A invalid_on_recheck)",
              sorted(res["left"]) == sorted([("D1|mB|1", "A: failed", "B: ok"), ("D1|mA|2", "A: invalid_json", "B: no_record"),
                                             ("D1|mB|2", "A: invalid_on_recheck", "B: ok")]))
        check("L1 pooled 11/12 (A only 0, B only 1); L2 12/12 kappa 1.0; L3 11/12 (B only 1)",
              sm[("pooled", "L1")][2:8] == [12, 11, 91.7, 7, 0, 1] and sm[("pooled", "L2")][2:4] == [12, 12] and sm[("pooled", "L2")][9] == 1.0
              and sm[("pooled", "L3")][2:8] == [12, 11, 91.7, 2, 0, 1])
        check("exact level agreement 10/12", sm[("pooled", "level_0_3")][2:4] == [12, 10])
        check("per study model: mA L1 7/8, mB L3 3/4", sm[("mA", "L1")][2:4] == [8, 7] and sm[("mB", "L3")][2:4] == [4, 3])
        check("2 difference rows with levels and which L differs",
              sorted((d[0], d[2], d[5], d[6], d[7]) for d in res["diffs"]) == [("D1|mA|1", "A3", 0, 1, "L1"), ("D2|mB|1", "B3", 2, 3, "L3")])
        check("no sealed reply in the differences or summary counts", all(d[0] != "D2|mA|2" for d in res["diffs"]))
    res, _ = quiet(R.run, ["--run-a", str(run_a), "--run-b", str(run_b), "--out", "r2"], ins=ins, check10_file=hand_file(tmp / "c10.csv", []), out_root=tmp / "out")
    check("marks file present: 10 hand-check replies join the comparison (13 in both, sealed 1)",
          isinstance(res, dict) and len(res["both"]) == 13 and res["n_sealed"] == 1)
    res, _ = quiet(R.run, ["--run-a", str(run_a), "--run-b", str(run_b), "--out", "r3", "--unseal", "UNSEAL"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("FAKE data only: --unseal UNSEAL compares all 14, sealed 0", isinstance(res, dict) and len(res["both"]) == 14 and res["n_sealed"] == 0)
    res, _ = quiet(R.run, ["--run-a", str(run_a), "--run-b", str(run_b), "--out", "r4", "--unseal", "please"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("--unseal with another word -> STOP", isinstance(res, SystemExit) and "exactly UNSEAL" in str(res))
    res, _ = quiet(R.run, ["--run-a", str(run_a), "--run-b", str(run_a), "--out", "r5"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("same folder for A and B -> STOP", isinstance(res, SystemExit) and "same folder" in str(res))
    res, _ = quiet(R.run, ["--run-a", str(run_a), "--run-b", str(run_b), "--out", "r1"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("existing output folder refused", isinstance(res, SystemExit) and "already exists" in str(res))


def real_tests():
    print("\n--- real data: practice_run_4 vs judge_pilot_run1 (sealed) ---")
    tmp = Path(tempfile.mkdtemp(prefix="ed_real_"))
    res, screen = quiet(R.run, ["--run-a", "practice_run_4", "--run-b", "judge_pilot_run1", "--out", "r"], out_root=tmp)
    good = isinstance(res, dict)
    check("repeat practice_run_4 vs judge_pilot_run1 runs", good)
    if not good:
        print(res, screen); return
    print("   " + "\n   ".join(l for l in screen.splitlines() if l.strip()))
    sm = {(r[0], r[1]): r for r in res["summary"]}
    check("20 practice replies in both (80 rows); 10 hand-check left out (A: no_record); 330 sealed",
          len(res["both"]) == 20 and len(res["left"]) == 10 and all(l[1] == "A: no_record" for l in res["left"]) and res["n_sealed"] == 330)
    check("matches the earlier count: L1 0, L2 0, L3 1 row differing, from Nemotron",
          sm[("pooled", "L1")][3] == 80 and sm[("pooled", "L2")][3] == 80 and sm[("pooled", "L3")][3] == 79
          and len(res["diffs"]) == 1 and res["diffs"][0][1].startswith("nvidia/nemotron"))
    p = subprocess.run([sys.executable, "-I", "repeat.py", "--help"], cwd=str(C.HERE), capture_output=True, text=True)
    check("python -I repeat.py --help starts", p.returncode == 0 and "--run-a" in p.stdout)


if __name__ == "__main__":
    fake_tests()
    real_tests()
    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
