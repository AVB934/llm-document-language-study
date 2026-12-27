"""Tests for hit_rates.py (job c). No network, no model calls; outputs go to temp folders. Run: python -I tests/test_c_hit_rates.py"""
import csv, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                      # noqa: E402
import hit_rates as H                   # noqa: E402
import join                             # noqa: E402
import seal as S                        # noqa: E402
from test_a_compare import make_fake, quiet, hand_file  # noqa: E402

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def write_join(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(join.JOIN_HEADER); w.writerows(rows)
    return path


def fake_join(ids, docs, plan):
    """plan: doc -> {model: [k per flaw]}: flaw i found in the first k of that model's 5 replies."""
    rows, it = [], iter(ids)
    for doc, by_model in plan.items():
        for m, ks in by_model.items():
            for rep in range(5):
                cid = next(it)
                for lab, fid, k in zip(C.LABELS, docs[doc], ks):
                    found = rep < k
                    rows.append([cid, m, doc, rep + 1, fid, f"S{C.LABELS.index(lab) + 1}", lab, found, found, False,
                                 2 if found else 0, 1 if found else 0, 15, False])
    return rows


def fake_tests():
    print("\n--- fake data ---")
    tmp = Path(tempfile.mkdtemp(prefix="ec_fake_"))
    ins, run, docs, allc = make_fake(tmp)
    c10 = hand_file(tmp / "c10.csv", [])
    sl = S.Seal(ins, None, c10)
    ids = sorted(sl.allowed)                                      # 30 open fake ids
    G, M, N = H.GEMINI, H.MUSE, H.NEMOTRON
    plan = {"D1": {G: [5, 1, 5, 5], N: [3, 1, 4, 5], M: [4, 2, 4, 5]},
            "D2": {G: [2, 0, 3, 4], N: [1, 0, 3, 4], M: [0, 0, 3, 5]}}
    jp = write_join(tmp / "join.csv", fake_join(ids, docs, plan))
    res, screen = quiet(H.run, ["--join", str(jp), "--out", "h1"], ins=ins, check10_file=c10, out_root=tmp / "out")
    ok = isinstance(res, dict)
    check("fake hit_rates runs", ok)
    if ok:
        by = {r[0]: r for r in res["rows"]}
        check("A1: pooled3 12/15 = 80.0% not flagged; pooled2 8/10 = 80.0% not flagged", by["A1"][3:11] == [12, 15, "80.0", "", 8, 10, "80.0", ""])
        check("A2: pooled3 4/15 LOW; pooled2 2/10 LOW", by["A2"][3:11] == [4, 15, "26.7", "LOW", 2, 10, "20.0", "LOW"])
        check("A3: pooled3 13/15 HIGH; pooled2 9/10 HIGH", by["A3"][6] == "HIGH" and by["A3"][10] == "HIGH" and by["A3"][7:9] == [9, 10])
        check("B1: pooled3 3/15 = 20% LOW but pooled2 3/10 = 30.0% not flagged (edge)", by["B1"][3:11] == [3, 15, "20.0", "LOW", 3, 10, "30.0", ""])
        check("B4: pooled3 13/15 HIGH; pooled2 8/10 = 80% not flagged", by["B4"][6] == "HIGH" and by["B4"][7:11] == [8, 10, "80.0", ""])
        check("per-model columns: n 5 beside each rate (A1 gemini 5/5, muse 4/5, nemotron 3/5)",
              by["A1"][11:20] == [5, 5, "100.0", 4, 5, "80.0", 3, 5, "60.0"])
        check("Muse counts only in pooled3, never in pooled2", by["B4"][7] == 8 and by["B4"][3] == 13)
        check("flag counts: pooled3 LOW 3 HIGH 3; pooled2 LOW 2 HIGH 2",   # rev1 2026-12-19: expected numbers corrected (user OK)
              res["flags"]["pooled_3"].get("LOW") == 3 and res["flags"]["pooled_3"].get("HIGH") == 3
              and res["flags"]["pooled_2"].get("LOW") == 2 and res["flags"]["pooled_2"].get("HIGH") == 2)
    rows = fake_join(ids, docs, plan)
    drop = rows[-4][0]                                            # one Muse D2 reply missing (e.g. failed)
    jp2 = write_join(tmp / "join_missing.csv", [r for r in rows if r[0] != drop])
    res, _ = quiet(H.run, ["--join", str(jp2), "--out", "h2"], ins=ins, check10_file=c10, out_root=tmp / "out")
    check("a left-out reply lowers n: D2 flaws pooled3 n 14, pooled2 n 10, muse n 4",
          isinstance(res, dict) and all(r[4] == 14 and r[8] == 10 and r[15] == 4 for r in res["rows"] if r[1] == "D2"))
    res, _ = quiet(H.run, ["--join", str(jp), "--out", "h3"], ins=ins, check10_file=tmp / "none.csv", out_root=tmp / "out")
    check("SEALED: join file with hand-check replies but no marks file -> STOP, nothing written",
          isinstance(res, SystemExit) and "SEALED" in str(res) and not (tmp / "out" / "h3").exists())
    bad = [r[:] for r in rows]; bad[0][1] = "some/other-model"
    for r in bad[:4]:
        r[1] = "some/other-model"
    res, _ = quiet(H.run, ["--join", str(write_join(tmp / "j_bad.csv", bad)), "--out", "h4"], ins=ins, check10_file=c10, out_root=tmp / "out")
    check("unknown study model -> STOP", isinstance(res, SystemExit) and "unknown study model" in str(res))
    res, _ = quiet(H.run, ["--join", str(write_join(tmp / "j3.csv", rows[1:])), "--out", "h5"], ins=ins, check10_file=c10, out_root=tmp / "out")
    check("a reply with 3 flaw rows -> STOP", isinstance(res, SystemExit) and "exactly 4 flaw rows" in str(res))
    check("flag(): 29.9% LOW, 30% none, 80% none, 80.1% HIGH, n 0 no data",
          H.flag(299, 1000) == "LOW" and H.flag(3, 10) == "" and H.flag(8, 10) == "" and H.flag(801, 1000) == "HIGH" and H.flag(0, 0) == "no data")


def real_tests():
    print("\n--- real data (sealed join: practice + the 10 hand-check replies) ---")
    tmp = Path(tempfile.mkdtemp(prefix="ec_real_"))
    jr, _ = quiet(join.run, ["--out", "j"], out_root=tmp)
    res, screen = quiet(H.run, ["--join", str(jr["out"] / "join_flaw_rows.csv"), "--out", "h"], out_root=tmp)
    ok = isinstance(res, dict)
    check("hit_rates on the sealed real join runs", ok)
    if not ok:
        print(res, screen); return
    print("   " + "\n   ".join(l for l in screen.splitlines() if l.strip()))
    check("96 flaws listed; pooled3 n sums to 120 rows", len(res["rows"]) == 96 and sum(r[4] for r in res["rows"]) == 120)
    direct = {}
    for r in jr["rows"]:
        d = direct.setdefault(r[4], [0, 0]); d[0] += bool(r[8]); d[1] += 1
    check("pooled3 found/n = direct count from the join rows for every flaw",
          all([r[3], r[4]] == direct.get(r[0], [0, 0]) for r in res["rows"]))
    check("pooled2 n excludes Muse rows", sum(r[8] for r in res["rows"]) == sum(1 for r in jr["rows"] if r[1] != H.MUSE))
    p = subprocess.run([sys.executable, "-I", "hit_rates.py", "--help"], cwd=str(C.HERE), capture_output=True, text=True)
    check("python -I hit_rates.py --help starts", p.returncode == 0 and "--join" in p.stdout)


if __name__ == "__main__":
    fake_tests()
    real_tests()
    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
