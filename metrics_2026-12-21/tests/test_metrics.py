"""Tests for metrics.py on FAKE data only (no real reply, no judge answer, no network, no model calls).
Run from metrics_2026-12-21/:  python -I tests/test_metrics.py

The expected answers below were worked out by hand and written into this file BEFORE metrics.py existed.

Fake world: documents D1, D2, each with 4 flaws (slots S1-S4).
  A  = D1|G|1  Gemini   4 problems. D1-a L2 by p1; D1-b L3 by p2; D1-c L1 only by p3; D1-d not found.
  B  = D1|G|2  Gemini   0 problems. Nothing found.
  C  = D2|G|1  Gemini   1 problem.  p1 linked to D2-a (L2) AND to D2-b (L1 only). D2-c, D2-d not found.
  D  = D2|G|2  Gemini   judge FAILED (not in the join, listed in left_out.csv).
  E  = D1|N|1  Nemotron 5 problems. D1-a L2 by p1; D1-b L2 by p3; D1-c not found; D1-d L2 by p5.
  F  = D2|N|1  Nemotron 2 problems. Nothing found.
  M  = D1|M|1  Muse     6 problems. all 4 flaws L3 by p1..p4 (record only).

Hand-worked answers (matched = distinct problem numbers linked at L1; recall = found at L2 / 4):
  A: listed 4, matched 3, matched_L2 2, found 2 -> recall .5, precision .75, F1 .6, FP 1, FP_L2 2
  B: listed 0 -> recall 0, precision undefined, F1 undefined, FP 0
  C: listed 1, matched 1 (one problem, two flaws: counted once), found 1 -> recall .25, precision 1, F1 .4, FP 0
  D: left out, counted as judge failed
  E: listed 5, matched 3, found 3 -> recall .75, precision .6, F1 .6667, FP 2
  F: listed 2, matched 0, found 0 -> recall 0, precision 0, F1 0 (both 0), FP 2
  Gemini pooled: 12 flaws, found 3, missed 9, listed 5, matched 4, FP 1, matched_L2 3
                 recall .25, precision .8, F1 .38095, precision_L2 .6
                 per reply: recall mean .25 (sd .25, n 3); precision mean .875 (sd .17678, n 2); F1 mean .5 (sd .14142, n 2);
                 FP mean .3333 (sd .57735); listed mean 1.67; 1 reply with 0 problems; share matched 80.0% (gap -10.0)
  Nemotron:      8 flaws, found 3, missed 5, listed 7, matched 3, FP 4, matched_L2 3
                 recall .375, precision .42857, F1 .4; per reply recall .375 (sd .53033), precision .3 (sd .42426),
                 F1 .33333 (sd .4714), FP 2.0 (sd 0); listed 3.5; share 42.9% (gap -47.1)
  Gemini+Nemotron: 5 replies, 20 flaws, found 6, listed 12, matched 7, FP 5 -> recall .3, precision .58333, F1 .39623;
                 per reply recall .3, precision .5875 (n 4), F1 .41667 (n 4), FP 1.0, listed 2.4; share 58.3% (gap -31.7)
  Per type, Gemini: S1 3/2 found (66.7%), matched problems 2 (L2 2); S2 3/1 (33.3%), matched 2 (L2 1);
                    S3 3/0, matched 1 (L2 0); S4 3/0, matched 0.   (C's p1 counts in S1 and in S2.)
  Per type, Nemotron: S1 2/1 (50.0%) m1; S2 2/1 m1; S3 2/0 m0; S4 2/1 m1.
  Found / missed / unmatched: Gemini 3/9/1, Nemotron 3/5/4, Muse (record only) 4/0/2.
  Muse (record only): 4 flaws, found 4, listed 6, matched 4, recall 1, precision .66667, F1 .8, share 66.7%.
  Included: Gemini 3 in / 1 out (failed), Nemotron 2 / 0, Muse 1 / 0.
  Spot pool (unmatched at L1, Gemini + Nemotron only): A p4; E p2, E p4; F p1, F p2 = 5 (fewer than 10 each: all taken).
  Quotes: A p4 -> 'Revenue rose 5% in 2025.'; E p2 (curly) -> 'Margins fell.'; E p4 -> 'X | Y'; F p1, F p2 -> '(no quote marks)'.
"""
import contextlib, csv, io, json, socket, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import metrics as M        # noqa: E402
import common as C         # noqa: E402  (english_analysis_2026-12-19/common.py, put on the path by metrics)

RESULTS = []
TOL = 1e-3


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def close(a, b):
    return a is not None and b is not None and abs(a - b) < TOL


def quiet(fn, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            res = fn(*a, **k)
        except SystemExit as e:
            res = e
    return res, buf.getvalue()


# ================================================================ expected answers (hand-worked, written first)
EXP_REPLY = {   # cid: (listed, matched, matched_L2, found, recall, precision, f1, fp, fp_L2)
    "D1|G|1": (4, 3, 2, 2, .5, .75, .6, 1, 2),
    "D1|G|2": (0, 0, 0, 0, 0.0, None, None, 0, 0),
    "D2|G|1": (1, 1, 1, 1, .25, 1.0, .4, 0, 0),
    "D1|N|1": (5, 3, 3, 3, .75, .6, .66667, 2, 2),
    "D2|N|1": (2, 0, 0, 0, 0.0, 0.0, 0.0, 2, 2),
}
EXP_MODEL = {
    "gemini": dict(n_replies=3, n_prec_defined=2, n_zero_problems=1, flaws=12, found=3, missed=9, listed=5, matched=4,
                   unmatched=1, matched_L2=3, unmatched_L2=2, recall=.25, precision=.8, f1=.38095, precision_L2=.6,
                   mean_recall=.25, sd_recall=.25, mean_precision=.875, sd_precision=.17678, mean_f1=.5, sd_f1=.14142,
                   mean_fp=.33333, sd_fp=.57735, mean_listed=1.67, share_matched_pct=80.0, gap_pp=-10.0),
    "nemotron": dict(n_replies=2, n_prec_defined=2, n_zero_problems=0, flaws=8, found=3, missed=5, listed=7, matched=3,
                     unmatched=4, matched_L2=3, unmatched_L2=4, recall=.375, precision=.42857, f1=.4, precision_L2=.42857,
                     mean_recall=.375, sd_recall=.53033, mean_precision=.3, sd_precision=.42426, mean_f1=.33333,
                     sd_f1=.4714, mean_fp=2.0, sd_fp=0.0, mean_listed=3.5, share_matched_pct=42.9, gap_pp=-47.1),
    "gemini+nemotron": dict(n_replies=5, n_prec_defined=4, n_zero_problems=1, flaws=20, found=6, missed=14, listed=12,
                            matched=7, unmatched=5, matched_L2=6, recall=.3, precision=.58333, f1=.39623,
                            mean_recall=.3, mean_precision=.5875, mean_f1=.41667, mean_fp=1.0, mean_listed=2.4,
                            share_matched_pct=58.3, gap_pp=-31.7),
}
EXP_MUSE = dict(n_replies=1, flaws=4, found=4, missed=0, listed=6, matched=4, unmatched=2, recall=1.0, precision=.66667,
                f1=.8, share_matched_pct=66.7)
EXP_TYPE = {   # (scope, slot): (flaws, found, missed, recall_pct, matched_problems, matched_problems_L2)
    ("gemini", "S1"): (3, 2, 1, 66.7, 2, 2), ("gemini", "S2"): (3, 1, 2, 33.3, 2, 1),
    ("gemini", "S3"): (3, 0, 3, 0.0, 1, 0), ("gemini", "S4"): (3, 0, 3, 0.0, 0, 0),
    ("nemotron", "S1"): (2, 1, 1, 50.0, 1, 1), ("nemotron", "S2"): (2, 1, 1, 50.0, 1, 1),
    ("nemotron", "S3"): (2, 0, 2, 0.0, 0, 0), ("nemotron", "S4"): (2, 1, 1, 50.0, 1, 1),
}
EXP_FMU = {"gemini": (3, 9, 1), "nemotron": (3, 5, 4), "muse": (4, 0, 2)}
EXP_INCLUDED = {"gemini": (3, 1), "nemotron": (2, 0), "muse": (1, 0)}
EXP_SPOT = {("D1|G|1", 4): "Revenue rose 5% in 2025.", ("D1|N|1", 2): "Margins fell.", ("D1|N|1", 4): "X | Y",
            ("D2|N|1", 1): "(no quote marks)", ("D2|N|1", 2): "(no quote marks)"}
FAKE_REFS = {   # what "the docs" would say for the fake world; Nemotron share 42.9 vs 43 is within the 1-point tolerance
    M.GEMINI: dict(flaws=12, found=3, found_pct=25.0, mean_listed=1.67, share_matched=80),
    M.NEMOTRON: dict(flaws=8, found=3, found_pct=37.5, mean_listed=3.5, share_matched=43),
}
EXPECTED_FILES = sorted(["per_model.csv", "per_type.csv", "found_missed_unmatched.csv", "share_matched.csv", "per_reply.csv",
                         "replies_included.csv", "reference_check.csv", "RECORD_ONLY_muse_per_model.csv",
                         "RECORD_ONLY_muse_per_type.csv", "RECORD_ONLY_muse_found_missed_unmatched.csv",
                         "RECORD_ONLY_muse_per_reply.csv", "spot_check_blind.csv", "spot_check_key.csv", "hashes.csv"])

# ================================================================ fake world
G, N, MU = M.GEMINI, M.NEMOTRON, M.MUSE
TAG = {G: "G", N: "N", MU: "M"}
DOCS = {"D1": ["D1-a", "D1-b", "D1-c", "D1-d"], "D2": ["D2-a", "D2-b", "D2-c", "D2-d"]}
# reply: (doc, model, rep, problems, {flaw index: (level, problem_no)})
REPLIES = {
    "A": ("D1", G, 1, ["p one", "p two", "p three", 'The text says "Revenue rose 5% in 2025." which seems odd.'],
          {0: (2, 1), 1: (3, 2), 2: (1, 3)}),
    "B": ("D1", G, 2, [], {}),
    "C": ("D2", G, 1, ["one problem"], {0: (2, 1), 1: (1, 1)}),
    "D": ("D2", G, 2, ["x", "y"], {}),                                   # judge failed
    "E": ("D1", N, 1, ["e1", "It says \u201cMargins fell.\u201d here", "e3", 'Both "X" and "Y" clash', "e5"],
          {0: (2, 1), 1: (2, 3), 3: (2, 5)}),
    "F": ("D2", N, 1, ["no quotes at all", "single 'apostrophe' only"], {}),
    "M": ("D1", MU, 1, ["m1", "m2", "m3", "m4", "m5", "m6"], {0: (3, 1), 1: (3, 2), 2: (3, 3), 3: (3, 4)}),
}
FAILED = {"D"}


def cid(letter):
    d, m, rep = REPLIES[letter][:3]
    return f"{d}|{TAG[m]}|{rep}"


def join_rows(letters):
    rows = []
    for L in letters:
        d, m, rep, probs, found = REPLIES[L]
        for i, fid in enumerate(DOCS[d]):
            lv, pn = found.get(i, (0, 0))
            rows.append([cid(L), m, d, rep, fid, f"S{i + 1}", f"F{i + 1}", lv >= 1, lv >= 2, lv >= 3, lv, pn, 15, False])
    return rows


def make_world(tmp, test_set=(), status=None, left=None, mutate=None, n_problems=None):
    """Returns (ins, join_path, calls_path). test_set: letters marked set=test (sealed). status: letter -> status
    override in calls.jsonl. left: letters written to left_out.csv (default FAILED). mutate(rows): edits join rows.
    n_problems: letter -> stated n_problems (default len(problems))."""
    tmp = Path(tmp); tmp.mkdir(parents=True)
    status = status or {}; n_problems = n_problems or {}
    with open(tmp / "judge_inputs.jsonl", "w", encoding="utf-8") as fh:
        for d, ids in DOCS.items():
            for f in ids:
                fh.write(json.dumps({"doc": d, "flaw_id": f}) + "\n")
    key = [{"id": f, "doc": d, "slot": f"S{i}", "type": "t", "new_sentence": f"changed {f}.", "anchor": f"other {f}.",
            "anchor_same_sentence": False} for d, ids in DOCS.items() for i, f in enumerate(ids, 1)]
    (tmp / "answer_key.json").write_text(json.dumps(key), encoding="utf-8")
    with open(tmp / "parsed.jsonl", "w", encoding="utf-8") as fh:
        for L, (d, m, rep, probs, _) in REPLIES.items():
            fh.write(json.dumps({"call_id": cid(L), "doc": d, "model": m, "replica": rep, "parse_status": "ok", "total": 15,
                                 "total_differs": False, "n_problems": n_problems.get(L, len(probs)), "problems": probs}) + "\n")
    practice = [cid(L) for L in REPLIES if L not in test_set] + [f"FILL|{i}" for i in range(20 - len(REPLIES) + len(test_set))]
    with open(tmp / "sample_ids.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["call_id", "set"])
        for c in practice:
            w.writerow([c, "practice"])
        for L in test_set:
            w.writerow([cid(L), "test"])
    with open(tmp / "code_key.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["reply_code", "call_id", "set"])
        for i, L in enumerate(REPLIES):
            w.writerow([f"R-F{i:03d}", cid(L), "test" if L in test_set else "practice"])
    calls = tmp / "calls.jsonl"
    with open(calls, "w", encoding="utf-8") as fh:
        for L in REPLIES:
            st = status.get(L, "failed" if L in FAILED else "ok")
            fh.write(json.dumps({"model": C.JUDGE_MODEL, "code": cid(L), "status": st, "reply": "{}"}) + "\n")
    jdir = tmp / "join"; jdir.mkdir()
    rows = join_rows([L for L in REPLIES if L not in FAILED])
    if mutate:
        mutate(rows)
    with open(jdir / "join_flaw_rows.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(M.JOIN_HEADER); w.writerows(rows)
    with open(jdir / "left_out.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["call_id", "reason"])
        for L in (FAILED if left is None else left):
            w.writerow([cid(L), "failed"])
    ins = C.Inputs(tmp / "judge_inputs.jsonl", tmp / "code_key.csv", tmp / "none_validator.py", tmp / "parsed.jsonl",
                   tmp / "answer_key.json", tmp / "sample_ids.csv")
    return ins, jdir / "join_flaw_rows.csv", calls


def run_fake(tmp, name, out_name, args=(), refs=FAKE_REFS, pins=None, **world):
    ins, join, calls = make_world(Path(tmp) / name, **world)
    out_root = Path(tmp) / "out"
    res, screen = quiet(M.run, ["--join", str(join), "--out", out_name, *args], ins=ins, check10_file=Path(tmp) / "none.csv",
                        out_root=out_root, calls_path=calls, pins=pins, refs=refs)
    return res, screen, out_root / out_name


def read_csv(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ================================================================ tests
def main():
    tmp = Path(tempfile.mkdtemp(prefix="metrics_fake_"))

    # --- small pieces
    check("quoted(): straight quotes", M.quoted('a "Revenue rose 5% in 2025." b') == "Revenue rose 5% in 2025.")
    check("quoted(): curly quotes", M.quoted("x \u201cMargins fell.\u201d y") == "Margins fell.")
    check("quoted(): two quotes joined with ' | '", M.quoted('"X" and "Y"') == "X | Y")
    check("quoted(): apostrophes are not quotes", M.quoted("single 'apostrophe' only") == "(no quote marks)")
    check("f1(): both 0 -> 0; precision undefined -> undefined", M.f1(0.0, 0.0) == 0.0 and M.f1(None, 0.0) is None)
    check("f1(): .75 and .5 -> .6", close(M.f1(.75, .5), .6))

    # --- main fake run
    real_socket, real_conn = socket.socket, socket.create_connection
    def no_net(*a, **k):
        raise RuntimeError("network used")
    socket.socket = no_net; socket.create_connection = no_net
    try:
        res, screen, out = run_fake(tmp, "w1", "main")
    finally:
        socket.socket, socket.create_connection = real_socket, real_conn
    ok = isinstance(res, dict)
    check("fake run works with the network blocked (sealed mode, open practice replies only)", ok)
    if not ok:
        print(screen); print(res)
    if ok:
        R = res["per_reply"]
        for c, e in EXP_REPLY.items():
            r = R[c]
            got = (r["listed"], r["matched"], r["matched_L2"], r["found"], r["recall"], r["precision"], r["f1"], r["fp"], r["fp_L2"])
            same = got[:4] == e[:4] and got[7:] == e[7:] and all((g is None and x is None) or close(g, x) for g, x in zip(got[4:7], e[4:7]))
            check(f"per reply {c}: {e}", same)
        check("judge-failed reply D2|G|2 not in the per-reply results", "D2|G|2" not in R)
        for scope, e in EXP_MODEL.items():
            g = res["per_model"][scope]
            bad = [k for k, v in e.items() if not (g.get(k) == v if isinstance(v, int) else close(g.get(k), v))]
            check(f"per model {scope}: all {len(e)} expected values" + (f" (wrong: {bad})" if bad else ""), not bad)
        g = res["muse"]
        bad = [k for k, v in EXP_MUSE.items() if not (g.get(k) == v if isinstance(v, int) else close(g.get(k), v))]
        check("Muse record-only values" + (f" (wrong: {bad})" if bad else ""), not bad)
        check("Muse not in the main per-model scopes", "muse" not in res["per_model"])
        T = res["per_type"]
        check("per type (flaws, found, missed, recall %, matched, matched L2) for Gemini and Nemotron",
              all(T.get(k) == v for k, v in EXP_TYPE.items()))
        check("found / missed / unmatched: Gemini 3/9/1, Nemotron 3/5/4, Muse 4/0/2", res["fmu"] == EXP_FMU)
        check("included: Gemini 3 in 1 out, Nemotron 2/0, Muse 1/0", res["included"] == EXP_INCLUDED)
        files = sorted(p.name for p in out.iterdir())
        check("output files are exactly the expected 14", files == EXPECTED_FILES)
        main_txt = "".join((out / f).read_text(encoding="utf-8").lower() for f in
                           ("per_model.csv", "per_type.csv", "found_missed_unmatched.csv", "share_matched.csv", "per_reply.csv"))
        check("no Muse in the main tables", "muse" not in main_txt and "|m|" not in main_txt)
        sm = {r["scope"]: r for r in read_csv(out / "share_matched.csv")}
        check("share matched table: 80.0 / 42.9 / 58.3 beside reference 90, gaps -10.0 / -47.1 / -31.7",
              [(sm[s]["share_matched_pct"], sm[s]["reference_pct"], sm[s]["gap_pp"]) for s in ("gemini", "nemotron", "gemini+nemotron")]
              == [("80.0", "90", "-10.0"), ("42.9", "90", "-47.1"), ("58.3", "90", "-31.7")])
        inc = read_csv(out / "replies_included.csv")
        check("replies_included.csv: all 7 fake replies, D2|G|2 marked out with reason failed",
              len(inc) == 7 and [(r["in_totals"], r["reason"]) for r in inc if r["call_id"] == "D2|G|2"] == [("no", "failed")])
        blind = read_csv(out / "spot_check_blind.csv"); key = read_csv(out / "spot_check_key.csv")
        code2 = {r["spot_code"]: (r["call_id"], int(r["problem_no"])) for r in key}
        got = {code2[r["spot_code"]]: r["quoted"] for r in blind}
        check("spot pool: exactly the 5 unmatched Gemini/Nemotron problems, quotes as expected", got == EXP_SPOT)
        btxt = (out / "spot_check_blind.csv").read_text(encoding="utf-8").lower()
        check("spot blind file shows no model name and no call id",
              not any(s in btxt for s in ("gemini", "nemotron", "muse", "|g|", "|n|", "|m|")))
        check("spot blind file has the doc, the 4 planted sentences and blank mark columns",
              blind[0]["doc"] in ("D1", "D2") and blind[0]["flaw1_changed"].startswith("changed ") and blind[0]["your_mark"] == "")
        check("spot key has model names, one row per blind row", len(key) == len(blind) == 5 and {r["model"] for r in key} == {G, N})
        hs = read_csv(out / "hashes.csv")
        names = {r["file"] for r in hs}
        check("hashes.csv: every output file + inputs + imported scripts",
              set(EXPECTED_FILES) - {"hashes.csv"} <= names
              and all(any(n.startswith("INPUT") and t in n for n in names) for t in
                      ("join_flaw_rows.csv", "left_out.csv", "calls.jsonl", "parsed", "answer_key", "common.py", "seal.py",
                       "hit_rates.py", "metrics.py")))
        check("hashes.csv values match the files", all(C.sha_file(out / r["file"]) == r["sha256"] for r in hs if not r["file"].startswith("INPUT")))
        lines = screen.splitlines()
        ref_i = next((i for i, l in enumerate(lines) if l.startswith("[reference] all")), None)
        new_i = next((i for i, l in enumerate(lines) if l.startswith("[new]")), None)
        check("reference check passes and is printed BEFORE any new number", ref_i is not None and new_i is not None and ref_i < new_i)
        check("screen says which replies are in the totals and how the failed one is handled",
              "[replies]" in screen and "judge failed" in screen)

    # --- same spot draw on a rerun
    res2, _, out2 = run_fake(tmp, "w2", "main2")
    check("rerun gives a byte-identical spot list and key",
          isinstance(res2, dict) and (out2 / "spot_check_blind.csv").read_bytes() == (out / "spot_check_blind.csv").read_bytes()
          and (out2 / "spot_check_key.csv").read_bytes() == (out / "spot_check_key.csv").read_bytes())

    # --- draw on a bigger synthetic pool: 10 per model, spread over documents, fixed by the seed
    pool = [dict(model=m, doc=d, call_id=f"{d}|{TAG[m]}|{k}", problem_no=k) for m in (G, N)
            for d, n in (("D1", 12), ("D2", 10), ("D3", 8)) for k in range(1, n + 1)]
    p1 = M.draw_spot(pool, M.SPOT_SEED); p2 = M.draw_spot(list(reversed(pool)), M.SPOT_SEED)
    per_doc = lambda p, m: sorted(sum(1 for r in p if r["model"] == m and r["doc"] == d) for d in ("D1", "D2", "D3"))
    check("draw: 10 Gemini + 10 Nemotron", sum(r["model"] == G for r in p1) == 10 and sum(r["model"] == N for r in p1) == 10)
    check("draw: spread over documents (3/3/4 per model)", per_doc(p1, G) == [3, 3, 4] and per_doc(p1, N) == [3, 3, 4])
    check("draw: same result whatever the input order; codes SP-01..SP-20",
          [(r["spot_code"], r["call_id"]) for r in p1] == [(r["spot_code"], r["call_id"]) for r in p2]
          and sorted(r["spot_code"] for r in p1) == [f"SP-{i:02d}" for i in range(1, 21)])
    check("draw: seed is 20261221; other seed gives another pick", M.SPOT_SEED == 20261221
          and [r["call_id"] for r in M.draw_spot(pool, M.SPOT_SEED + 1)] != [r["call_id"] for r in p1])
    check("draw: Muse items are never drawn", not M.draw_spot([dict(model=MU, doc="D1", call_id="x", problem_no=1)], M.SPOT_SEED))

    # --- reference check mismatch: STOP, says which number, nothing written
    bad_refs = {G: dict(FAKE_REFS[G], found=4), N: FAKE_REFS[N]}
    res, screen, o = run_fake(tmp, "w3", "badref", refs=bad_refs)
    check("reference mismatch -> STOP naming the number (gemini found), nothing written",
          isinstance(res, SystemExit) and "gemini" in str(res).lower() and "found" in str(res) and not o.exists())
    check("reference mismatch: no new number printed", "[new]" not in screen)
    bad_share = {G: dict(FAKE_REFS[G], share_matched=82), N: FAKE_REFS[N]}
    res, _, o = run_fake(tmp, "w3b", "badshare", refs=bad_share)
    check("share matched 80.0 vs 'about 82' (more than 1 point) -> STOP", isinstance(res, SystemExit) and "share" in str(res) and not o.exists())

    # --- seal and flags
    res, _, o = run_fake(tmp, "w4", "sealed", test_set=("B",))
    check("a sealed reply in the join -> STOP SEALED, nothing written", isinstance(res, SystemExit) and "SEALED" in str(res) and not o.exists())
    res, _, o = run_fake(tmp, "w5", "unsealed", args=("--unseal", "UNSEAL"), test_set=("B",))
    check("same with --unseal UNSEAL (fake data) -> runs", isinstance(res, dict))
    res, _, o = run_fake(tmp, "w6", "wrongword", args=("--unseal", "yes"))
    check("--unseal with another word -> STOP", isinstance(res, SystemExit) and "UNSEAL" in str(res) and not o.exists())
    (tmp / "out" / "exists").mkdir(parents=True, exist_ok=True)
    res, _, _ = run_fake(tmp, "w7", "exists")
    check("output folder already exists -> STOP", isinstance(res, SystemExit) and "already exists" in str(res))

    # --- input checks
    ins, join, calls = make_world(tmp / "w8")
    res, _ = quiet(M.run, ["--join", str(join), "--out", "pin"], ins=ins, check10_file=tmp / "none.csv", out_root=tmp / "out",
                   calls_path=calls, pins={str(join): "0" * 64}, refs=FAKE_REFS)
    check("input hash differs from the pin -> STOP, nothing written", isinstance(res, SystemExit) and "hash" in str(res) and not (tmp / "out" / "pin").exists())
    res, _, o = run_fake(tmp, "w9", "status", status={"B": "failed"})
    check("a reply in the join whose latest judge status is not ok -> STOP", isinstance(res, SystemExit) and "status" in str(res) and not o.exists())
    res, _, o = run_fake(tmp, "w10", "left", left=())
    check("left_out.csv does not list the failed reply -> STOP", isinstance(res, SystemExit) and "left_out" in str(res) and not o.exists())

    def big_pn(rows):
        rows[0][11] = 9
    res, _, o = run_fake(tmp, "w11", "pn", mutate=big_pn)
    check("problem_no above the number of problems -> STOP", isinstance(res, SystemExit) and "problem_no" in str(res) and not o.exists())

    def pn_no_l1(rows):
        rows[3][11] = 4                                   # A, D1-d: level 0 but problem_no 4
    res, _, o = run_fake(tmp, "w12", "pn2", mutate=pn_no_l1)
    check("problem_no >= 1 with L1 FALSE -> STOP", isinstance(res, SystemExit) and "problem_no" in str(res) and not o.exists())

    def l1_no_pn(rows):
        rows[0][11] = 0                                   # A, D1-a: L1 TRUE but problem_no 0
    res, _, o = run_fake(tmp, "w13", "pn3", mutate=l1_no_pn)
    check("L1 TRUE with problem_no 0 -> STOP", isinstance(res, SystemExit) and "problem_no" in str(res) and not o.exists())
    res, _, o = run_fake(tmp, "w14", "np", n_problems={"A": 5})
    check("n_problems differs from the length of the problem list -> STOP", isinstance(res, SystemExit) and "problems" in str(res) and not o.exists())

    # --- source and command line
    src = (HERE / "metrics.py").read_text(encoding="utf-8")
    check("metrics.py has no network library and never names .env",
          not any(s in src for s in ("import socket", "urllib", "requests", "http.client", "httpx", ".env")))
    cp = subprocess.run([sys.executable, "-I", str(HERE / "metrics.py"), "--help"], capture_output=True, text=True, cwd=HERE)
    check("python -I metrics.py --help works", cp.returncode == 0 and "--unseal" in cp.stdout)
    check("no __pycache__ left in metrics_2026-12-21", not any(HERE.rglob("__pycache__")))

    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed", flush=True)
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
