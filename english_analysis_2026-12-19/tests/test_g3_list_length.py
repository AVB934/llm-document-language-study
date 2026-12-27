"""Tests for list_length.py on fake data only (no --unseal). No network, no model calls.
Run: python -I tests/test_g3_list_length.py"""
import subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                       # noqa: E402
import list_length as L                  # noqa: E402
from fake_world_g import G, M, N, cid, join_rows, make_world, write_join  # noqa: E402
from test_a_compare import quiet         # noqa: E402

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


lv = lambda k: [2] * k + [0] * (4 - k)
PLAN = ([("D1", G, i + 1, n, f) for i, (n, f) in enumerate(zip([1, 2, 4, 5, 9], [0, 1, 2, 2, 3]))]
        + [("D2", G, i + 1, n, f) for i, (n, f) in enumerate(zip([3, 6, 7, 4], [1, 2, 4, 0]))]
        + [("D1", N, i + 1, 8, 1) for i in range(5)])
SPEC = [(d, m, r, lv(f), 15) for d, m, r, _, f in PLAN]
NP = {cid(d, m, r): n for d, m, r, n, _ in PLAN}


def main():
    tmp = Path(tempfile.mkdtemp(prefix="g3_fake_"))
    ins = make_world(tmp / "w", NP); none = tmp / "none.csv"; out = tmp / "out"
    check("bin_of: 1-4 own bin, 5-6, 7+", [L.bin_of(n) for n in (0, 1, 4, 5, 6, 7, 30)] == ["0", "1", "4", "5-6", "5-6", "7+", "7+"])
    j = write_join(tmp / "join.csv", join_rows(SPEC))
    res, screen = quiet(L.run, ["--join", str(j), "--out", "a"], ins=ins, check10_file=none, out_root=out)
    ok = isinstance(res, dict)
    check("fake run works (sealed mode, open practice replies only)", ok)
    if ok:
        B = {(r[0], r[1]): r[2:] for r in res["bin_rows"]}
        S = {r[0]: r[1:] for r in res["short_rows"]}
        g = "gemini-3.5-flash-lite"
        check("no reply with 0 problems -> no '0' bin", not any(r[1] == "0" for r in res["bin_rows"]))
        check("Gemini bins: 1 [1] 0.0, 2 [1] 1.0, 3 [1] 1.0, 4 [2] 1.0, 5-6 [2] 2.0, 7+ [2] 3.5",
              [B[(g, b)] for b in ("1", "2", "3", "4", "5-6", "7+")] == [[1, 0.0], [1, 1.0], [1, 1.0], [2, 1.0], [2, 2.0], [2, 3.5]])
        check("Gemini fewer than 4: 3/9 = 33.3%, mean problems 4.56, mean found 1.67", S[g] == [9, 3, "33.3", 4.56, 1.67])
        n_ = "nemotron-3-ultra-550b-a55b"
        check("Nemotron: all 5 in 7+ (mean 1.0), other bins 0 / blank, fewer than 4: 0/5 0.0%",
              B[(n_, "7+")] == [5, 1.0] and B[(n_, "1")] == [0, ""] and S[n_] == [5, 0, "0.0", 8.0, 1.0])
        check("Muse with no replies: n 0, share blank", S["muse-ember-1.1"] == [0, 0, "", "", ""])
        check("all 3 pooled: 3/14 = 21.4%; 7+ bin 7 replies mean 1.71", S["all_3_models"][:3] == [14, 3, "21.4"] and B[("all_3_models", "7+")] == [7, 1.71])
        check("output files written", sorted(p.name for p in res["out"].iterdir()) == ["hashes.csv", "list_length_bins.csv", "list_length_short.csv"])
    ins0 = make_world(tmp / "w0", {**NP, cid("D1", G, 1): 0})
    res, _ = quiet(L.run, ["--join", str(j), "--out", "z"], ins=ins0, check10_file=none, out_root=out)
    check("a reply with 0 problems -> '0' bin shown (Gemini 0 [1] 0.0, 1 [0])",
          isinstance(res, dict) and [r[2:] for r in res["bin_rows"] if r[0] == "gemini-3.5-flash-lite" and r[1] in ("0", "1")] == [[1, 0.0], [0, ""]])
    rows = join_rows(SPEC)
    for r in rows[:4]:
        r[1] = M
    res, _ = quiet(L.run, ["--join", str(write_join(tmp / "jbad.csv", rows)), "--out", "b"], ins=ins, check10_file=none, out_root=out)
    check("model in join differs from parsed file -> STOP, nothing written", isinstance(res, SystemExit) and "different model" in str(res) and not (out / "b").exists())
    res, _ = quiet(L.run, ["--join", str(write_join(tmp / "jsealed.csv", join_rows(SPEC + [("D2", G, 5, lv(1), 15)]))), "--out", "d"],
                   ins=ins, check10_file=none, out_root=out)
    check("SEALED: a sealed reply in the join file -> STOP, nothing written", isinstance(res, SystemExit) and "SEALED" in str(res) and not (out / "d").exists())
    p = subprocess.run([sys.executable, "-I", "list_length.py", "--help"], cwd=str(C.HERE), capture_output=True, text=True)
    check("python -I list_length.py --help starts", p.returncode == 0 and "--join" in p.stdout)


if __name__ == "__main__":
    main()
    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
