"""Tests for replica_consistency.py on fake data only (no --unseal). No network, no model calls.
Run: python -I tests/test_g4_replica_consistency.py"""
import math, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                       # noqa: E402
import replica_consistency as R          # noqa: E402
from fake_world_g import DOCS, G, M, N, join_rows, make_world, write_join  # noqa: E402
from test_a_compare import quiet         # noqa: E402

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


L = lambda bits: [2 if b else 0 for b in bits]
FOUND = {("D1", G): [[1, 1, 0, 0], [1, 0, 0, 0], [1, 1, 0, 0], [1, 0, 0, 0], [1, 1, 0, 0]],   # per flaw 5,3,0,0 | per reply 2 1 2 1 2
         ("D1", N): [[1, 1, 1, 1]] * 4 + [[1, 1, 1, 0]],                                     # 5,5,5,4 | 4 4 4 4 3
         ("D2", M): [[0, 1, 0, 0]] + [[0, 0, 0, 0]] * 4,                                     # 0,1,0,0 | 1 0 0 0 0
         ("D2", G): [[1, 1, 1, 1]] * 4,                                                      # incomplete (4 replies)
         ("D2", N): [[1, 1, 1, 1]]}                                                          # incomplete (1 reply)
SPEC = [(d, m, i + 1, L(b), 15) for (d, m), reps in FOUND.items() for i, b in enumerate(reps)]


def main():
    tmp = Path(tempfile.mkdtemp(prefix="g4_fake_"))
    ins = make_world(tmp / "w"); none = tmp / "none.csv"; out = tmp / "out"
    j = write_join(tmp / "join.csv", join_rows(SPEC))
    res, screen = quiet(R.run, ["--join", str(j), "--out", "a"], ins=ins, check10_file=none, out_root=out)
    ok = isinstance(res, dict)
    check("fake run works (sealed mode, all 20 open practice replies)", ok)
    if ok:
        check("cells: 6 in key (2 docs x 3), 5 with any reply, 3 complete", (res["n_cells"], res["n_any"], res["n_complete"]) == (6, 5, 3))
        CR = {(r[0], r[1], r[2]): r[3:] for r in res["count_rows"]}
        check("per model: Gemini 0of5 2 / 1-4 1 / 5of5 1; Nemotron 0/1/3; Muse 3/1/0; incomplete cells left out",
              CR[("model", "gemini-3.5-flash-lite", "all")] == [2, 1, 1, 4] and CR[("model", "nemotron-3-ultra-550b-a55b", "all")] == [0, 1, 3, 4]
              and CR[("model", "muse-ember-1.1", "all")] == [3, 1, 0, 4])
        check("all 3 pooled: 5 / 3 / 4 of 12", CR[("model", "all_3_models", "all")] == [5, 3, 4, 12])
        check("per slot: S1 1/0/2, S2 0/2/1, S3 2/0/1, S4 2/1/0",
              [CR[("slot", "all_3_models", s)] for s in ("S1", "S2", "S3", "S4")] == [[1, 0, 2, 3], [0, 2, 1, 3], [2, 0, 1, 3], [2, 1, 0, 3]])
        check("model x slot: Gemini S2 = 1-4 of 5 (3 of 5)", CR[("model_x_slot", "gemini-3.5-flash-lite", "S2")] == [0, 1, 0, 1])
        SD = {r[0]: r[1:] for r in res["sd_rows"]}
        check("SD Gemini: 1 cell, mean found 1.6, SD 0.548 (found 2 1 2 1 2)", SD["gemini-3.5-flash-lite"] == [1, 1.6, 0.548, 0.548])
        check("SD Nemotron 0.447 (4 4 4 4 3), Muse 0.447 (1 0 0 0 0)",
              SD["nemotron-3-ultra-550b-a55b"] == [1, 3.8, 0.447, 0.447] and SD["muse-ember-1.1"] == [1, 0.2, 0.447, 0.447])
        check("SD all 3: mean of SDs 0.481, pooled sqrt(mean var) 0.483, mean found 1.867",
              SD["all_3_models"] == [3, 1.867, round((math.sqrt(.3) + 2 * math.sqrt(.2)) / 3, 3), round(math.sqrt(.7 / 3), 3)]
              and SD["all_3_models"][2:] == [0.481, 0.483])
        cells = {(r[0], r[1]): r[2:] for r in res["cell_rows"]}
        check("cells.csv: Gemini D2 has 4 replies, not complete, no SD", cells[("gemini-3.5-flash-lite", "D2")] == [4, False, "4 4 4 4", ""])
        check("output files written", sorted(p.name for p in res["out"].iterdir()) == ["cells.csv", "consistency_counts.csv", "hashes.csv", "within_cell_sd.csv"])
    rows = join_rows(SPEC)
    for r, fid in zip(rows[-4:], DOCS["D1"]):                         # the D2|N|1 reply moved into the Gemini D1 cell
        r[1], r[2], r[3], r[4] = G, "D1", 6, fid
    res, _ = quiet(R.run, ["--join", str(write_join(tmp / "j6.csv", rows)), "--out", "b"], ins=ins, check10_file=none, out_root=out)
    check("6 replies in one cell -> STOP, nothing written", isinstance(res, SystemExit) and "more than 5" in str(res) and not (out / "b").exists())
    rows = join_rows(SPEC)
    for r in rows[-4:]:                                               # D2|N|1 becomes a 5th Gemini D2 reply with a repeated replica 4
        r[1], r[3] = G, 4
    res, _ = quiet(R.run, ["--join", str(write_join(tmp / "jdup.csv", rows)), "--out", "c"], ins=ins, check10_file=none, out_root=out)
    check("5 replies but a repeated replica number -> cell not complete (still 3 complete)",
          isinstance(res, dict) and res["n_complete"] == 3 and {(r[0], r[1]): r[2:4] for r in res["cell_rows"]}[("gemini-3.5-flash-lite", "D2")] == [5, False])
    res, _ = quiet(R.run, ["--join", str(write_join(tmp / "jsealed.csv", join_rows(SPEC + [("D2", G, 5, L([1, 1, 1, 1]), 15)]))), "--out", "d"],
                   ins=ins, check10_file=none, out_root=out)
    check("SEALED: a sealed reply in the join file -> STOP, nothing written", isinstance(res, SystemExit) and "SEALED" in str(res) and not (out / "d").exists())
    p = subprocess.run([sys.executable, "-I", "replica_consistency.py", "--help"], cwd=str(C.HERE), capture_output=True, text=True)
    check("python -I replica_consistency.py --help starts", p.returncode == 0 and "--join" in p.stdout)


if __name__ == "__main__":
    main()
    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
