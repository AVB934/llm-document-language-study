"""Tests for baseline.py (job e). No network, no model calls; outputs go to temp folders. Run: python -I tests/test_e_baseline.py"""
import json, statistics, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import baseline as B                    # noqa: E402
import common as C                      # noqa: E402
import hit_rates as H                   # noqa: E402
import join                             # noqa: E402
from test_a_compare import make_fake, quiet  # noqa: E402
from test_c_hit_rates import write_join  # noqa: E402

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def fake_tests():
    print("\n--- fake data ---")
    tmp = Path(tempfile.mkdtemp(prefix="ee_fake_"))
    ins, run, docs, allc = make_fake(tmp)
    G, M, N = H.GEMINI, H.MUSE, H.NEMOTRON
    # 6 open practice replies: (call_id, model, found per slot S1-S4, total, total_differs)
    plan = [("D1|mA|1", G, [1, 1, 0, 0], 15, False), ("D1|mB|1", G, [1, 1, 1, 1], 17, True),
            ("D2|mA|1", N, [0, 0, 0, 0], 10, False),
            ("D2|mB|1", M, [1, 1, 1, 1], 18, False), ("D1|mA|2", M, [1, 1, 1, 1], 20, False), ("D1|mB|2", M, [1, 1, 1, 1], 19, True)]
    parsed = [json.loads(l) for l in open(ins.parsed_replies, encoding="utf-8")]
    info = {p[0]: p for p in plan}
    with open(ins.parsed_replies, "w", encoding="utf-8") as fh:
        for r in parsed:
            if r["call_id"] in info:
                _, m, _, tot, dif = info[r["call_id"]]
                r.update(model=m, total=tot, total_differs=dif)
            fh.write(json.dumps(r) + "\n")
    rows = []
    for cid, m, f, tot, dif in plan:
        doc = cid.split("|")[0]
        for i, (fid, k) in enumerate(zip(docs[doc], f)):
            rows.append([cid, m, doc, 1, fid, f"S{i + 1}", C.LABELS[i], bool(k), bool(k), False, 2 if k else 0, 1 if k else 0, tot, dif])
    jp = write_join(tmp / "join.csv", rows)
    none = tmp / "none.csv"
    res, screen = quiet(B.run, ["--join", str(jp), "--out", "b1"], ins=ins, check10_file=none, out_root=tmp / "out")
    ok = isinstance(res, dict)
    check("fake baseline runs", ok)
    if ok:
        bm = {r[0]: r for r in res["by_model"]}
        g = bm["gemini-3.5-flash-lite"]
        check("Gemini: n 2, found 6, mean 3.0/4, SD 1.41, 75.0%, score 16.0 (SD 1.41), total_differs 1",
              g[1:] == [2, 6, 3.0, round(statistics.stdev([2, 4]), 2), "75.0", 16.0, 1.41, 1])
        check("Nemotron: n 1, found 0, mean 0/4, SD blank (n 1), 0.0%, score 10", bm["nemotron-3-ultra-550b-a55b"][1:8] == [1, 0, 0, "", "0.0", 10, ""])
        check("Muse: n 3, found 12, mean 4.0, 100.0%, score 19.0, total_differs 1", [bm["muse-ember-1.1"][i] for i in (1, 2, 3, 5, 6, 8)] == [3, 12, 4, "100.0", 19, 1])
        check("all 3: n 6, found 18, mean 3.0, 75.0%, score 16.5, total_differs 2", [bm["all_3_models"][i] for i in (1, 2, 3, 5, 6, 8)] == [6, 18, 3, "75.0", 16.5, 2])
        check("Gemini+Nemotron: n 3, found 6, mean 2.0, 50.0%, score 14.0", [bm["gemini+nemotron"][i] for i in (1, 2, 3, 5, 6)] == [3, 6, 2, "50.0", 14])
        bs = {(r[0], r[1]): r for r in res["by_slot"]}
        check("per slot: Gemini S1 2/2 100%, S3 1/2 50%; all-3 S3 4/6 66.7%; G+N S1 2/3 66.7%",
              bs[("gemini-3.5-flash-lite", "S1")][2:] == [2, 2, "100.0"] and bs[("gemini-3.5-flash-lite", "S3")][2:] == [2, 1, "50.0"]
              and bs[("all_3_models", "S3")][2:] == [6, 4, "66.7"] and bs[("gemini+nemotron", "S1")][2:] == [3, 2, "66.7"])
        check("output files written", sorted(p.name for p in res["out"].iterdir()) == ["baseline_by_model.csv", "baseline_by_model_slot.csv", "hashes.csv"])
    bad = [r[:] for r in rows]
    for r in bad[:4]:
        r[12] = 14
    res, screen = quiet(B.run, ["--join", str(write_join(tmp / "jbad.csv", bad)), "--out", "b2"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("score_20 not equal to the parsed total -> STOP, nothing written",
          isinstance(res, SystemExit) and "do not match the parsed" in str(res) and not (tmp / "out" / "b2").exists())
    bad = [r[:] for r in rows]; bad[0][5], bad[1][5] = "S2", "S1"
    bad[1][5] = "S1"; bad[0][5] = "S1"
    res, _ = quiet(B.run, ["--join", str(write_join(tmp / "jslot.csv", bad)), "--out", "b3"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("slots not S1-S4 once each -> STOP", isinstance(res, SystemExit) and "do not match" in str(res))
    sealed = rows + [["D2|mA|2", G, "D2", 2, f, f"S{i + 1}", C.LABELS[i], True, True, False, 2, 1, 15, False] for i, f in enumerate(docs["D2"])]
    res, _ = quiet(B.run, ["--join", str(write_join(tmp / "jsealed.csv", sealed)), "--out", "b4"], ins=ins, check10_file=none, out_root=tmp / "out")
    check("SEALED: a test reply in the join file -> STOP, nothing written", isinstance(res, SystemExit) and "SEALED" in str(res) and not (tmp / "out" / "b4").exists())


def real_tests():
    print("\n--- real data (sealed join: practice + the 10 hand-check replies) ---")
    tmp = Path(tempfile.mkdtemp(prefix="ee_real_"))
    jr, _ = quiet(join.run, ["--out", "j"], out_root=tmp)
    res, screen = quiet(B.run, ["--join", str(jr["out"] / "join_flaw_rows.csv"), "--out", "b"], out_root=tmp)
    ok = isinstance(res, dict)
    check("baseline on the sealed real join runs", ok)
    if not ok:
        print(res, screen); return
    print("   " + "\n   ".join(l for l in screen.splitlines() if l.strip()))
    bm = {r[0]: r for r in res["by_model"]}
    check("all 3 models: n 30 replies; found = L2 TRUE rows in the join", bm["all_3_models"][1] == 30 and bm["all_3_models"][2] == sum(bool(r[8]) for r in jr["rows"]))
    check("per-model n add up to 30; G+N n = Gemini + Nemotron", sum(bm[k][1] for k in ("gemini-3.5-flash-lite", "muse-ember-1.1", "nemotron-3-ultra-550b-a55b")) == 30
          and bm["gemini+nemotron"][1] == bm["gemini-3.5-flash-lite"][1] + bm["nemotron-3-ultra-550b-a55b"][1])
    parsed = C.load_parsed(C.real_inputs(check=False))
    reps = {r[0] for r in jr["rows"]}
    check("mean score = mean parsed total of the 30 joined replies", bm["all_3_models"][6] == round(statistics.mean(parsed[c]["total"] for c in reps), 2))
    check("slot rows: 5 scopes x 4 slots", len(res["by_slot"]) == 20)
    p = subprocess.run([sys.executable, "-I", "baseline.py", "--help"], cwd=str(C.HERE), capture_output=True, text=True)
    check("python -I baseline.py --help starts", p.returncode == 0 and "--join" in p.stdout)


if __name__ == "__main__":
    fake_tests()
    real_tests()
    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
