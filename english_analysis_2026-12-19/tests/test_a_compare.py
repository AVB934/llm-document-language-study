"""Tests for common.py, seal.py and compare.py (job a). No network, no model calls, no existing file changed.
Fake part: a small made-up world in a temp folder. Real part: hashes, F-label mapping vs v7, the check-10 pick,
the 17 Dec practice result (practice_run_4), the practice set in judge_pilot_run1, and the seal on real replies.
All outputs go to temp folders. Run: python -I tests/test_a_compare.py"""
import csv, io, json, random, sys, tempfile, contextlib
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common as C                      # noqa: E402
import compare                          # noqa: E402
import seal as S                        # noqa: E402

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def quiet(fn, *a, **k):
    """Run fn; return (result or Stop, screen text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            res = fn(*a, **k)
        except SystemExit as e:
            res = e
    return res, buf.getvalue()


# ================================================================ fake world
def make_fake(tmp):
    tmp = Path(tmp)
    docs = {"D1": ["A1", "A2", "A3", "A4"], "D2": ["B1", "B2", "B3", "B4"]}
    with open(tmp / "judge_inputs.jsonl", "w", encoding="utf-8") as fh:
        for d, ids in docs.items():
            for f in ids:
                fh.write(json.dumps({"doc": d, "flaw_id": f, "changed_sentence": "x", "other_sentence": "y", "clash": "z"}) + "\n")
    key = [{"id": f, "doc": d, "slot": f"S{i}", "type": "t"} for d, ids in docs.items() for i, f in enumerate(ids, 1)]
    (tmp / "answer_key.json").write_text(json.dumps(key), encoding="utf-8")
    cids = {"R-P001": "D1|mA|1", "R-P002": "D1|mB|1", "R-P003": "D2|mA|1", "R-P004": "D2|mB|1",
            "R-P005": "D1|mA|2", "R-P006": "D1|mB|2", "R-T001": "D2|mA|2"}
    check10 = {c: f"D2|mB|{i + 2}" for i, c in enumerate(S.CHECK10_CODES)}          # real code names, fake replies
    allc = {**cids, **check10}
    with open(tmp / "parsed.jsonl", "w", encoding="utf-8") as fh:
        for cid in allc.values():
            d, m, rep = cid.split("|")
            fh.write(json.dumps({"call_id": cid, "doc": d, "model": m, "replica": int(rep), "parse_status": "ok", "scores": {},
                                 "total": 15, "stated_total": 15, "total_differs": False, "n_problems": 2, "problems": ["p one", "p two"]}) + "\n")
    with open(tmp / "code_key.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["reply_code", "call_id", "set"])
        for r, c in allc.items():
            w.writerow([r, c, "practice" if r.startswith("R-P") else "test"])
    practice = [c for r, c in cids.items() if r.startswith("R-P")] + [f"DX|mA|{i}" for i in range(14)]   # 20 practice
    with open(tmp / "sample_ids.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["call_id", "set"])
        for c in practice:
            w.writerow([c, "practice"])
        for c in ["D2|mA|2"] + list(check10.values()):
            w.writerow([c, "test"])
    ins = C.Inputs(tmp / "judge_inputs.jsonl", tmp / "code_key.csv", C.real_inputs(check=False).validator,
                   tmp / "parsed.jsonl", tmp / "answer_key.json", tmp / "sample_ids.csv")

    def reply(levels):
        return json.dumps({"flaws": [{"id": lab, "L1": lv >= 1, "L2": lv >= 2, "L3": lv >= 3, "problem_no": 1 if lv else 0}
                                     for lab, lv in zip(C.LABELS, levels)]})
    J = C.JUDGE_MODEL
    rec = lambda code, st, lv=None, **x: {"model": J, "code": code, "status": st, **({"reply": reply(lv)} if lv else {}), **x}
    bad = json.dumps({"flaws": [{"id": l, "L1": False, "L2": False, "L3": True, "problem_no": 1} for l in C.LABELS]})
    lines = [rec("D1|mA|1", "failed"), rec("D1|mA|1", "ok", [3, 2, 0, 1], round="retry1"),        # latest wins -> ok
             rec("D1|mB|1", "ok", [1, 1, 1, 1]), rec("D1|mB|1", "failed", round="retry1"),       # latest wins -> failed
             rec("R-P003", "ok", [2, 0, 0, 3]),                                                  # practice-run style R-code
             rec("D2|mB|1", "ok", [0, 1, 2, 0]),
             rec("D1|mA|2", "invalid_json", reply="not json"),
             {"model": J, "code": "D1|mB|2", "status": "ok", "reply": bad},                     # fails the re-check
             rec("D2|mA|2", "ok", [3, 3, 3, 3]),
             {"model": "other/model", "code": "D2|mB|1", "status": "ok", "reply": reply([3, 3, 3, 3])}]  # other model: ignored
    lines += [rec(c, "ok", [2, 2, 2, 2]) for c in check10.values()]
    run = tmp / "run"; run.mkdir()
    with open(run / "calls.jsonl", "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(x) + "\n" for x in lines)
    return ins, run, docs, allc


def hand_file(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(C.HAND_HEADER); w.writerows(rows)
    return path


def rows_for(code, doc, ids, marks, slot=""):
    return [[code, doc, f, slot, str(m), "", "", ""] for f, m in zip(ids, marks)]


def fake_tests():
    print("\n--- fake data ---")
    tmp = Path(tempfile.mkdtemp(prefix="ea_fake_"))
    ins, run, docs, allc = make_fake(tmp)
    r2c, _ = C.load_code_key(ins)
    recs = C.Records(run / "calls.jsonl", r2c)
    check("latest record wins (failed then ok -> ok; ok then failed -> failed)", recs.status("D1|mA|1") == "ok" and recs.status("D1|mB|1") == "failed")
    check("R-code records mapped to call_id; other judge model ignored", recs.status("D2|mA|1") == "ok" and recs.n_lines == 19)
    v7 = C.load_v7()
    rng = random.Random(1)
    pairs_list = [[(rng.random() < .5, rng.random() < .4) for _ in range(30)] for _ in range(20)]
    check("kappa() equals v7 kappa() on 20 random pair sets", all(abs(C.kappa(p) - v7.kappa(p)) < 1e-12 for p in pairs_list))

    base = (rows_for("R-P001", "D1", docs["D1"], [3, 2, 0, 0]) + rows_for("R-P003", "D2", docs["D2"], [2, 2, 0, 3])
            + rows_for("R-P004", "D2", docs["D2"], [0, 1, 3, 0]) + rows_for("R-P002", "D1", docs["D1"], [1, 1, 1, 1])
            + rows_for("R-P005", "D1", docs["D1"], [0, 0, 0, 0]) + rows_for("R-P006", "D1", docs["D1"], [0, 0, 0, 0]))
    h = hand_file(tmp / "hand.csv", base)
    out_root = tmp / "out"
    res, screen = quiet(compare.run, ["--run-dir", str(run), "--hand", str(h), "--out", "c1"], ins=ins, check10_file=tmp / "none.csv", out_root=out_root)
    ok = isinstance(res, dict)
    check("fake compare runs", ok)
    if ok:
        summ = {(r[0], r[1]): r for r in res["summary"]}
        L2 = summ[("pooled", "L2")]
        check("L2 pooled: n 12, agree 11, both TRUE 5, hand only 1, judge only 0", L2[2:8] == [12, 11, 91.7, 5, 1, 0])
        check("L2 TRUE agreement 0.909 and kappa 0.833 (worked by hand)", L2[8] == 0.909 and L2[9] == 0.833)
        check("L1 pooled agree 10/12; L3 pooled agree 11/12", summ[("pooled", "L1")][3] == 10 and summ[("pooled", "L3")][3] == 11)
        check("per study model: mA L2 n 8 agree 7; mB L2 n 4 agree 4", summ[("mA", "L2")][2:4] == [8, 7] and summ[("mB", "L2")][2:4] == [4, 4])
        check("3 disagreements (mark != judge level)", len(res["dis"]) == 3)
        check("left out: failed, invalid_json, invalid_on_recheck (one each)",
              sorted(w for _, w in res["left"]) == ["failed", "invalid_json", "invalid_on_recheck"])
        filled = list(csv.DictReader(open(res["out"] / "hand_filled.csv", encoding="utf-8")))
        check("blank slot filled from the answer key; L1-L3 filled from mark",
              filled[0]["slot"] == "S1" and filled[3]["slot"] == "S4" and filled[1]["L2"] == "TRUE" and filled[1]["L3"] == "FALSE")
        check("output files written + hashes.csv", sorted(p.name for p in res["out"].iterdir()) ==
              sorted(["hand_filled.csv", "compare_rows.csv", "summary.csv", "disagreements.csv", "left_out.csv", "hashes.csv"]))
    res, _ = quiet(compare.run, ["--run-dir", str(run), "--hand", str(h), "--out", "c1"], ins=ins, check10_file=tmp / "none.csv", out_root=out_root)
    check("existing output folder refused", isinstance(res, SystemExit) and "already exists" in str(res))

    def expect_stop(name, rows, needle, **kw):
        hp = hand_file(tmp / f"h_{len(RESULTS)}.csv", rows)
        o = tmp / f"o_{len(RESULTS)}"
        res, screen = quiet(compare.run, ["--run-dir", str(run), "--hand", str(hp)] + kw.get("extra", []), ins=ins,
                            check10_file=kw.get("c10", tmp / "none.csv"), out_root=o)
        check(name, isinstance(res, SystemExit) and needle in (str(res) + screen) and not o.exists())

    expect_stop("doc not matching the answer key -> listed, STOP, nothing written",
                [["R-P001", "D2", "A1", "", "3", "", "", ""]] + rows_for("R-P001", "D1", docs["D1"][1:], [2, 0, 0]), "differs from the answer key")
    expect_stop("slot given but wrong -> STOP", rows_for("R-P001", "D1", docs["D1"], [3, 2, 0, 0], slot="S1"), "slot 'S1' differs")
    expect_stop("L column not matching mark -> STOP", [["R-P001", "D1", "A1", "", "1", "TRUE", "TRUE", "FALSE"]]
                + rows_for("R-P001", "D1", docs["D1"][1:], [2, 0, 0]), "does not match mark")
    expect_stop("mark outside 0-3 -> STOP", rows_for("R-P001", "D1", docs["D1"], [3, 2, 0, 5]), "is not 0, 1, 2 or 3")
    expect_stop("a reply missing one of its 4 flaws -> STOP", rows_for("R-P001", "D1", docs["D1"][:3], [3, 2, 0]), "has ['A1', 'A2', 'A3', 'A4']")
    bad_head = tmp / "badhead.csv"
    with open(bad_head, "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerows([["reply_code", "doc", "flaw_id", "mark"], ["R-P001", "D1", "A1", "3"]])
    res, _ = quiet(compare.run, ["--run-dir", str(run), "--hand", str(bad_head)], ins=ins, check10_file=tmp / "none.csv", out_root=tmp / "oh")
    check("wrong header -> STOP", isinstance(res, SystemExit) and "header" in str(res))
    expect_stop("SEALED: a test reply in the hand file -> refused, nothing written", rows_for("R-T001", "D2", docs["D2"], [0, 0, 0, 0]), "SEALED")
    expect_stop("SEALED: a hand-check reply while no marks file exists", rows_for("R-9PVV", "D2", docs["D2"], [2, 2, 2, 2]), "SEALED")
    c10 = hand_file(tmp / "check10_present.csv", [])
    res, _ = quiet(compare.run, ["--run-dir", str(run), "--hand", str(hand_file(tmp / "h10.csv", rows_for("R-9PVV", "D2", docs["D2"], [2, 2, 2, 2]))),
                                 "--out", "c10"], ins=ins, check10_file=c10, out_root=out_root)
    check("hand-check reply opens once the marks file exists (and agrees 4/4 on L2)",
          isinstance(res, dict) and {(r[0], r[1]): r for r in res["summary"]}[("pooled", "L2")][2:4] == [4, 4])
    res, _ = quiet(compare.run, ["--run-dir", str(run), "--hand", str(hand_file(tmp / "h11.csv", rows_for("R-T001", "D2", docs["D2"], [3, 3, 3, 3]))),
                                 "--out", "c11"], ins=ins, check10_file=tmp / "none.csv", out_root=out_root)
    check("no --unseal flag: a test reply stays sealed", isinstance(res, SystemExit) and "SEALED" in str(res))
    expect_stop("--unseal with any other word -> STOP", rows_for("R-T001", "D2", docs["D2"], [3, 3, 3, 3]), "exactly UNSEAL", extra=["--unseal", "unseal"])
    res, _ = quiet(compare.run, ["--run-dir", str(run), "--hand", str(tmp / "h11.csv"), "--out", "c12", "--unseal", "UNSEAL"],
                   ins=ins, check10_file=tmp / "none.csv", out_root=out_root)
    check("FAKE data only: --unseal UNSEAL opens a test reply", isinstance(res, dict))
    sl = S.Seal(ins, None, tmp / "none.csv")
    res, _ = quiet(sl.require, ["D2|mA|2"])
    check("Seal.require refuses and prints no code", isinstance(res, SystemExit) and "D2|mA|2" not in str(res))
    res, _ = quiet(recs.answer, "D2|mA|2", sl, lambda *a: [], 2)
    check("Records.answer asks the seal first (sealed reply refused)", isinstance(res, SystemExit) and "SEALED" in str(res))


# ================================================================ real data
def real_tests():
    print("\n--- real data (practice set only; nothing unsealed) ---")
    res, screen = quiet(C.real_inputs)
    check("real inputs: all hashes OK", isinstance(res, C.Inputs) and "all OK" in screen)
    ins = res
    r2c, c2r = C.load_code_key(ins)
    v7 = C.load_v7()
    jobs, _ = quiet(v7.build_pilot_jobs)
    parsed, fbd = C.load_parsed(ins), C.flaws_by_doc(ins)
    check("F1-F4 mapping = v7 build_pilot_jobs for all 360 replies",
          isinstance(jobs, list) and len(jobs) == 360 and all(fbd[parsed[j["call_id"]]["doc"]] == j["flaw_ids"] for j in jobs))
    recs = C.Records(C.JUDGE_DIR / "judge_pilot_run1" / "calls.jsonl", r2c)
    st = {s: sum(1 for c in recs.call_ids() if recs.status(c) == s) for s in ("ok", "failed", "invalid_json")}
    check("judge_pilot_run1: 363 records, 360 replies, latest: ok 350, failed 10, invalid_json 0",
          recs.n_lines == 363 and len(recs.call_ids()) == 360 and st == {"ok": 350, "failed": 10, "invalid_json": 0})
    check("check-10 pick recomputed with seed 20261216 = the 10 codes given on 19 Dec",
          S.recompute_check10(ins, recs) == sorted(S.CHECK10_CODES))
    # rev1 (2026-12-19, user OK): the marks file now exists, so the 10 hand-check replies are open; all else stays sealed
    sl = S.Seal(ins)
    check("marks file present: the 10 hand-check replies are open", S.CHECK10_FILE.exists() and sl.check10 == {r2c[c] for c in S.CHECK10_CODES})
    others = [c for c in parsed if c not in sl.practice and c not in sl.check10]
    check("every other reply (330 = 50 test + 280 never sampled) is sealed", len(others) == 330 and not any(sl.ok(c) for c in others))

    tmp = Path(tempfile.mkdtemp(prefix="ea_real_"))
    res, screen = quiet(compare.run, ["--run-dir", "practice_run_4", "--hand", str(C.PRACTICE_LEVELS), "--out", "p4"], out_root=tmp)
    ok = isinstance(res, dict)
    check("practice_run_4 + practice hand levels: compare runs", ok)
    if ok:
        summ = {(r[0], r[1]): r for r in res["summary"]}
        check("reproduces 17 Dec: L1 80/80 = 100%", summ[("pooled", "L1")][2:5] == [80, 80, 100.0])
        check("reproduces 17 Dec: L2 79/80 = 98.8%, kappa 0.971", summ[("pooled", "L2")][2:5] == [80, 79, 98.8] and summ[("pooled", "L2")][9] == 0.971)
        check("reproduces 17 Dec: L3 98.8%", summ[("pooled", "L3")][4] == 98.8)
        check("reproduces 17 Dec: 1 disagreement, nothing left out", len(res["dis"]) == 1 and not res["left"])
        print("   [screen, practice_run_4]\n   " + "\n   ".join(l for l in screen.splitlines() if l.strip()))
    res, screen = quiet(compare.run, ["--run-dir", "judge_pilot_run1", "--hand", str(C.PRACTICE_LEVELS), "--out", "pilot_practice"], out_root=tmp)
    check("judge_pilot_run1, practice set (20 replies): compare runs", isinstance(res, dict))
    if isinstance(res, dict):
        print("   [screen, judge_pilot_run1 practice set]\n   " + "\n   ".join(l for l in screen.splitlines() if l.strip()))

    test_ids = [c for c in C.sample_sets(ins)["test"] if c2r[c] not in S.CHECK10_CODES]
    c10 = r2c[S.CHECK10_CODES[0]]
    mk = lambda cid: rows_for(c2r[cid], parsed[cid]["doc"], fbd[parsed[cid]["doc"]], [0, 0, 0, 0])
    for label, rows, sealed_cid in (("a sealed test reply outside the 10", mk(test_ids[0]), test_ids[0]),
                                    ("another sealed test reply outside the 10", mk(test_ids[-1]), test_ids[-1]),
                                    ("a hand-check reply mixed with one sealed reply (whole file refused)", mk(c10) + mk(test_ids[1]), test_ids[1])):
        hp = hand_file(tmp / f"sealed_{len(RESULTS)}.csv", rows)
        o = tmp / f"o_{len(RESULTS)}"
        res, screen = quiet(compare.run, ["--run-dir", "judge_pilot_run1", "--hand", str(hp)], out_root=o)
        check(f"real data: {label} -> SEALED, nothing written, no code printed",
              isinstance(res, SystemExit) and "SEALED" in str(res) and not o.exists() and sealed_cid not in screen + str(res))
    res, _ = quiet(compare.run, ["--run-dir", "judge_pilot_run1", "--hand", str(hand_file(tmp / "one_c10.csv", mk(c10))), "--out", "one_c10"], out_root=tmp)
    check("real data: a hand-check reply alone is open now (compare runs)", isinstance(res, dict))


def command_line_test():
    import subprocess
    p = subprocess.run([sys.executable, "-I", "compare.py", "--help"], cwd=str(C.HERE), capture_output=True, text=True)
    check("python -I compare.py --help starts (imports work under -I)", p.returncode == 0 and "--run-dir" in p.stdout)


if __name__ == "__main__":
    command_line_test()
    fake_tests()
    real_tests()
    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
