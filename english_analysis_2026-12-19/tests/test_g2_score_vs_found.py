"""Tests for score_vs_found.py on fake data only (no --unseal). No network, no model calls.
Run: python -I tests/test_g2_score_vs_found.py"""
import statistics, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                       # noqa: E402
import score_vs_found as S               # noqa: E402
from fake_world_g import G, M, N, join_rows, make_world, write_join  # noqa: E402
from test_a_compare import quiet         # noqa: E402

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


lv = lambda k: [2] * k + [1] * (4 - k)                                  # k flaws found at L2, the rest L1 only
GF, GS = [0, 1, 2, 3, 4], [10, 12, 11, 15, 18]                          # rho 0.9 by hand
NF, NS = [2] * 5, [14, 15, 16, 17, 18]                                  # found constant -> rho blank
MF, MS = [4, 3, 3, 1, 0], [12, 14, 14, 16, 20]                          # ties; ranks mirror -> rho -1.0
SPEC = ([("D1", G, i + 1, lv(f), s, i == 0) for i, (f, s) in enumerate(zip(GF, GS))]
        + [("D1", N, i + 1, lv(f), s) for i, (f, s) in enumerate(zip(NF, NS))]
        + [("D2", M, i + 1, lv(f), s) for i, (f, s) in enumerate(zip(MF, MS))])


def main():
    tmp = Path(tempfile.mkdtemp(prefix="g2_fake_"))
    ins = make_world(tmp / "w"); none = tmp / "none.csv"; out = tmp / "out"
    check("spearman() equals statistics.correlation(method='ranked') with ties",
          all(abs(S.spearman(x, y) - statistics.correlation(x, y, method="ranked")) < 1e-12
              for x, y in [(GF, GS), (MF, MS), (GF + NF + MF, GS + NS + MS), ([1, 1, 2, 2, 3], [5, 3, 3, 1, 1])]))
    check("spearman(): constant side -> nan", S.spearman(NF, NS) != S.spearman(NF, NS))
    j = write_join(tmp / "join.csv", join_rows(SPEC))
    res, screen = quiet(S.run, ["--join", str(j), "--out", "a"], ins=ins, check10_file=none, out_root=out)
    ok = isinstance(res, dict)
    check("fake run works (sealed mode, open practice replies only)", ok)
    if ok:
        R = {r[0]: r[1:] for r in res["rows"]}
        check("Gemini: n 5, rho 0.9, found 2.0, score 13.2, bins 0-1 2/11.0, 2 1/11.0, 3-4 2/16.5, differs 1",
              R["gemini-3.5-flash-lite"] == [5, 0.9, 2.0, 13.2, 2, 11.0, 1, 11.0, 2, 16.5, 1])
        check("Nemotron: rho blank (found constant), only bin 2 filled (5 / 16.0), empty bins blank",
              R["nemotron-3-ultra-550b-a55b"] == [5, "", 2.0, 16.0, 0, "", 5, 16.0, 0, "", 0])
        check("Muse: rho -1.0 with ties, bins 0-1 2/18.0, 2 0/blank, 3-4 3/13.33",
              R["muse-ember-1.1"] == [5, -1.0, 2.2, 15.2, 2, 18.0, 0, "", 3, 13.33, 0])
        rho3 = round(statistics.correlation(GF + NF + MF, GS + NS + MS, method="ranked"), 3)
        check(f"all 3 pooled: n 15, rho {rho3}, bins 4/14.5, 6/15.17, 5/14.6",
              R["all_3_models"] == [15, rho3, 2.07, 14.8, 4, 14.5, 6, 15.17, 5, 14.6, 1])
        check("output files written", sorted(p.name for p in res["out"].iterdir()) == ["hashes.csv", "score_vs_found.csv"])
    rows = join_rows(SPEC); rows[1][12] = 99
    res, _ = quiet(S.run, ["--join", str(write_join(tmp / "jbad.csv", rows)), "--out", "b"], ins=ins, check10_file=none, out_root=out)
    check("score differs across one reply's rows -> STOP, nothing written", isinstance(res, SystemExit) and "different score_20" in str(res) and not (out / "b").exists())
    rows = join_rows(SPEC)
    for r in rows[:4]:
        r[12] = "abc"
    res, _ = quiet(S.run, ["--join", str(write_join(tmp / "jbad2.csv", rows)), "--out", "c"], ins=ins, check10_file=none, out_root=out)
    check("score not a number -> STOP, nothing written", isinstance(res, SystemExit) and "not a number" in str(res) and not (out / "c").exists())
    res, _ = quiet(S.run, ["--join", str(write_join(tmp / "jsealed.csv", join_rows(SPEC + [("D2", G, 5, lv(1), 15)]))), "--out", "d"],
                   ins=ins, check10_file=none, out_root=out)
    check("SEALED: a sealed reply in the join file -> STOP, nothing written", isinstance(res, SystemExit) and "SEALED" in str(res) and not (out / "d").exists())
    p = subprocess.run([sys.executable, "-I", "score_vs_found.py", "--help"], cwd=str(C.HERE), capture_output=True, text=True)
    check("python -I score_vs_found.py --help starts", p.returncode == 0 and "--join" in p.stdout)


if __name__ == "__main__":
    main()
    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
