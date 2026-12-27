"""Tests for problem_counts.py on fake data only (no --unseal, no real reply data). No network, no model calls.
Run: python -I tests/test_f_problem_counts.py"""
import json, statistics, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                      # noqa: E402
import hit_rates as H                   # noqa: E402
import problem_counts as P              # noqa: E402
from test_a_compare import make_fake, quiet  # noqa: E402
from test_c_hit_rates import write_join  # noqa: E402

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="ef_fake_"))
    ins, run, docs, allc = make_fake(tmp)
    G, M, N = H.GEMINI, H.MUSE, H.NEMOTRON
    # (call_id, model, n_problems, problem_no per flaw F1-F4, L2 per flaw); L1 = problem_no >= 1
    plan = [("D1|mA|1", G, 5, [1, 2, 3, 0], [True, False, True, False]),   # any {1,2,3}: unmatched 2 | L2 {1,3}: 3
            ("D1|mB|1", G, 2, [0, 0, 0, 0], [False] * 4),                  # unmatched 2 | L2: 2
            ("D2|mA|1", N, 4, [1, 2, 3, 4], [True] * 4),                   # unmatched 0 | L2: 0
            ("D2|mB|1", M, 10, [2, 2, 0, 0], [True, True, False, False])]  # any {2}: unmatched 9 | L2: 9
    info = {p[0]: p for p in plan}
    parsed = [json.loads(l) for l in open(ins.parsed_replies, encoding="utf-8")]
    with open(ins.parsed_replies, "w", encoding="utf-8") as fh:
        for r in parsed:
            if r["call_id"] in info:
                _, m, n, _, _ = info[r["call_id"]]
                r.update(model=m, n_problems=n, problems=[f"p{i}" for i in range(n)])
            fh.write(json.dumps(r) + "\n")

    def rows_of(pl):
        out = []
        for cid, m, n, pnos, l2 in pl:
            doc = cid.split("|")[0]
            for i, (fid, pno, two) in enumerate(zip(docs[doc], pnos, l2)):
                out.append([cid, m, doc, 1, fid, f"S{i + 1}", C.LABELS[i], pno >= 1, two, False, (2 if two else 1 if pno else 0), pno, 15, False])
        return out

    none = tmp / "none.csv"
    res, screen = quiet(P.run, ["--join", str(write_join(tmp / "join.csv", rows_of(plan))), "--out", "p1"], ins=ins, check10_file=none, out_root=tmp / "out")
    ok = isinstance(res, dict)
    check("fake problem_counts runs (sealed mode; only open fake practice replies)", ok)
    if ok:
        by = {r[0]: r for r in res["rows"]}
        g, n_, m = by["gemini-3.5-flash-lite"], by["nemotron-3-ultra-550b-a55b"], by["muse-ember-1.1"]
        check("Gemini: n 2, problems 3.5 (SD 2.12), matched 1.5, unmatched 2.0 (SD 0.0), unmatched vs L2 2.5",
              g[1:8] == [2, 3.5, round(statistics.stdev([5, 2]), 2), 1.5, 2.0, 0.0, 2.5])
        check("matched vs unmatched: a problem linked at L1 only counts as matched (main) but unmatched in the L2-only column",
              g[5] == 2.0 and g[7] == 2.5)
        check("Nemotron: n 1, problems 4, SD blank (n 1), unmatched 0, L2-only 0", n_[1:8] == [1, 4, "", 4, 0, "", 0])
        check("Muse: two flaws on the same problem count once -> unmatched 9 of 10", m[1:8] == [1, 10, "", 1, 9, "", 9])
        a3 = by["all_3_models"]
        check("all 3: problems 5.25, unmatched 3.25 (SD of [2,2,0,9]), L2-only 3.5, totals 21 / 13",
              a3[1:3] == [4, 5.25] and a3[5] == 3.25 and a3[6] == round(statistics.stdev([2, 2, 0, 9]), 2) and a3[7] == 3.5 and a3[8:] == [21, 13])
        gn = by["gemini+nemotron"]
        check("Gemini+Nemotron: problems 3.67, unmatched 1.33, L2-only 1.67 (Muse excluded)", gn[1:3] == [3, 3.67] and gn[5] == 1.33 and gn[7] == 1.67)
        check("output files written", sorted(p.name for p in res["out"].iterdir()) == ["hashes.csv", "problem_counts.csv"])
    bad = [list(p) for p in plan]; bad[2][3] = [1, 2, 3, 5]                  # problem 5 > 4 problems
    res, _ = quiet(P.run, ["--join", str(write_join(tmp / "jbad.csv", rows_of(bad))), "--out", "p2"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("problem_no above n_problems -> STOP, nothing written", isinstance(res, SystemExit) and "above n_problems" in str(res) and not (tmp / "out" / "p2").exists())
    sealed = plan + [("D2|mA|2", G, 2, [0, 0, 0, 0], [False] * 4)]
    res, _ = quiet(P.run, ["--join", str(write_join(tmp / "jsealed.csv", rows_of(sealed))), "--out", "p3"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("SEALED: a test reply in the join file -> STOP, nothing written", isinstance(res, SystemExit) and "SEALED" in str(res) and not (tmp / "out" / "p3").exists())
    p = subprocess.run([sys.executable, "-I", "problem_counts.py", "--help"], cwd=str(C.HERE), capture_output=True, text=True)
    check("python -I problem_counts.py --help starts", p.returncode == 0 and "--join" in p.stdout)


if __name__ == "__main__":
    main()
    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
