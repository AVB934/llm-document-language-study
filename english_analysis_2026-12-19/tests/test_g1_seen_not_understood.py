"""Tests for seen_not_understood.py on fake data only (no --unseal). No network, no model calls.
Run: python -I tests/test_g1_seen_not_understood.py"""
import subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                       # noqa: E402
import seen_not_understood as S          # noqa: E402
from fake_world_g import G, M, N, join_rows, make_world, write_join  # noqa: E402
from test_a_compare import quiet         # noqa: E402

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


# levels per flaw (S1-S4); hand-worked expectations below
SPEC = [("D1", G, 1, [1, 1, 2, 0], 15), ("D1", G, 2, [1, 0, 3, 0], 15), ("D1", G, 3, [1, 1, 2, 0], 15),
        ("D1", N, 1, [2, 2, 1, 0], 15), ("D1", N, 2, [1, 1, 1, 0], 15),
        ("D2", M, 1, [1, 1, 1, 1], 15), ("D2", G, 1, [2, 0, 0, 0], 15)]
ZERO = ("D1-d", "D2-b", "D2-c", "D2-d")


def main():
    tmp = Path(tempfile.mkdtemp(prefix="g1_fake_"))
    ins = make_world(tmp / "w"); none = tmp / "none.csv"; out = tmp / "out"
    j = write_join(tmp / "join.csv", join_rows(SPEC))
    res, screen = quiet(S.run, ["--join", str(j), "--out", "a"], ins=ins, check10_file=none, out_root=out, named_zero=ZERO)
    ok = isinstance(res, dict)
    check("fake run works (sealed mode, open practice replies only)", ok)
    if ok:
        A = {(r[0], r[1]): r[2:] for r in res["a_rows"]}
        check("Gemini S1: n 4, L1 4, seen only 3, L2 1, 25.0%", A[("gemini-3.5-flash-lite", "S1")] == [4, 4, 3, 1, "25.0"])
        check("Gemini S2: n 4, L1 2, seen only 2, L2 0, 0.0%", A[("gemini-3.5-flash-lite", "S2")] == [4, 2, 2, 0, "0.0"])
        check("Gemini S3: L1 3, L2 3 -> 100.0%", A[("gemini-3.5-flash-lite", "S3")] == [4, 3, 0, 3, "100.0"])
        check("Gemini S4: no L1 -> share blank", A[("gemini-3.5-flash-lite", "S4")] == [4, 0, 0, 0, ""])
        check("Gemini all: n 16, L1 9, seen only 5, L2 4, 44.4%", A[("gemini-3.5-flash-lite", "all")] == [16, 9, 5, 4, "44.4"])
        check("Nemotron all: n 8, L1 6, seen only 4, L2 2, 33.3%; S3 0.0%",
              A[("nemotron-3-ultra-550b-a55b", "all")] == [8, 6, 4, 2, "33.3"] and A[("nemotron-3-ultra-550b-a55b", "S3")] == [2, 2, 2, 0, "0.0"])
        check("Muse all: n 4, L1 4, seen only 4, 0.0%", A[("muse-ember-1.1", "all")] == [4, 4, 4, 0, "0.0"])
        check("all 3 pooled: n 28, L1 19, seen only 13, L2 6, 31.6%", A[("all_3_models", "all")] == [28, 19, 13, 6, "31.6"])
        check("LOW flaws = D1-a, D1-b (20%) + the 4 with 0 found; zero set matches the named list, no [check] line",
              sorted(res["low"]) == ["D1-a", "D1-b", "D1-d", "D2-b", "D2-c", "D2-d"] and sorted(res["zero"]) == sorted(ZERO) and "[check]" not in screen)
        B = {r[0]: r for r in res["b_rows"]}
        check("table B order: named first, then other LOW", [r[0] for r in res["b_rows"]] == list(ZERO) + ["D1-a", "D1-b"])
        check("D1-d: Gemini 0/3, Muse 0/0, Nemotron 0/2, pooled L1 0/5, L2 0", B["D1-d"][3:] == [0, 3, 0, 0, 0, 2, 0, 5, 0])
        check("D2-b: Gemini 0/1, Muse 1/1, pooled L1 1/2", B["D2-b"][3:] == [0, 1, 1, 1, 0, 0, 1, 2, 0])
        check("D1-a: Gemini 3/3, Nemotron 2/2, pooled L1 5/5, L2 1", B["D1-a"][3:] == [3, 3, 0, 0, 2, 2, 5, 5, 1] and B["D1-a"][2] == "other LOW")
        check("output files written", sorted(p.name for p in res["out"].iterdir()) == ["hashes.csv", "low_flaws_L1.csv", "seen_not_understood_by_slot.csv"])
    res, screen = quiet(S.run, ["--join", str(j), "--out", "b"], ins=ins, check10_file=none, out_root=out, named_zero=("D1-a", "D1-d", "D2-b", "D2-c"))
    check("named list differs from the data -> [check] line on screen, named flaws still listed",
          isinstance(res, dict) and "[check]" in screen and [r[0] for r in res["b_rows"]][:4] == ["D1-a", "D1-d", "D2-b", "D2-c"])
    rows = join_rows(SPEC)
    rows[2][7], rows[2][8] = False, True                              # one row: L1 FALSE, L2 TRUE
    res, _ = quiet(S.run, ["--join", str(write_join(tmp / "jbad.csv", rows)), "--out", "c"], ins=ins, check10_file=none, out_root=out)
    check("L2 TRUE with L1 FALSE -> STOP, nothing written", isinstance(res, SystemExit) and "L2 TRUE but L1 FALSE" in str(res) and not (out / "c").exists())
    res, _ = quiet(S.run, ["--join", str(write_join(tmp / "jsealed.csv", join_rows(SPEC + [("D2", G, 5, [1, 1, 1, 1], 15)]))), "--out", "d"],
                   ins=ins, check10_file=none, out_root=out)
    check("SEALED: a sealed reply in the join file -> STOP, nothing written", isinstance(res, SystemExit) and "SEALED" in str(res) and not (out / "d").exists())
    res, _ = quiet(S.run, ["--join", str(j), "--out", "a"], ins=ins, check10_file=none, out_root=out, named_zero=ZERO)
    check("existing output folder -> STOP (nothing overwritten)", isinstance(res, SystemExit) and "already exists" in str(res))
    p = subprocess.run([sys.executable, "-I", "seen_not_understood.py", "--help"], cwd=str(C.HERE), capture_output=True, text=True)
    check("python -I seen_not_understood.py --help starts", p.returncode == 0 and "--join" in p.stdout)


if __name__ == "__main__":
    main()
    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
