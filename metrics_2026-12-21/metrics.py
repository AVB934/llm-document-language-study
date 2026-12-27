"""metrics.py (metrics_2026-12-21), Step 1: precision, recall, F1 and false positives on the English pilot judge data.
No network, no model calls, no keys. Never writes into an existing file or folder.

  python -I metrics.py --join ../english_analysis_2026-12-19/out/join_judge_pilot_run1/join_flaw_rows.csv [--out NAME] [--unseal UNSEAL]

Rules (scoring rule rev2 + user decisions 2026-12-21, see CHANGES.md):
* Replies = the replies in the join file (judge answered, re-checked). The judge-failed replies (left_out.csv) are in
  no total; they are listed in replies_included.csv and counted. They are NOT counted as missed.
* Recall    = flaws found at L2 or higher / 4.
* Matched   = distinct problem numbers the judge linked to a flaw with L1 TRUE (rule section 4). A problem linked to
              two flaws counts once. Extra column: matched_L2 = distinct problem numbers linked to a flaw found at L2.
* Precision = matched / problems listed; undefined when 0 problems are listed (left out of the precision and F1
              averages, counted as n_zero_problems).
* F1        = 2PR / (P + R); 0 when P and R are both 0; undefined when P is undefined.
* False positives (unmatched) = problems listed - matched.
* Pooled values come from the totals; per-reply values are averaged (SD beside them).
* Muse is record only: RECORD_ONLY_muse_*.csv, never in the main tables.
* Before any new number is shown, the totals are compared with the numbers already in the user's docs (REFS);
  any difference -> STOP, nothing written.
* Spot-check: unmatched problems of Gemini and Nemotron only, 10 per model, seed 20261221, spread over documents;
  blind file (no model) + separate key.
* Seal (english_analysis_2026-12-19/seal.py): every reply in the join must be open, or --unseal UNSEAL.
"""
import argparse, csv, random, re, statistics, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EA = ROOT / "english_analysis_2026-12-19"
IMPORTED = {"common.py": "f320c07a17df13484c62ab01159af892367e82a78f2113cfb2e27d924f98dff6",
            "seal.py": "680da9c290d2b318c3470f7b1dd218b2b958918715a26d6907c6a38c1bba2e22",
            "hit_rates.py": "96bacb24db087818c9a5078c870c297d5c078d48422a2293b02081481132bcdf"}


def _sha(p):
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


_bad = [n for n, h in IMPORTED.items() if _sha(EA / n) != h]          # checked BEFORE any of them is run
if _bad:
    raise SystemExit(f"STOP: imported script hash differs: {_bad}")
sys.path.insert(0, str(EA))
import common as C                                                    # noqa: E402
from hit_rates import GEMINI, MUSE, NEMOTRON, read_join               # noqa: E402
from seal import CHECK10_FILE, Seal                                   # noqa: E402

OUT_ROOT = HERE / "out"
REAL_JOIN = EA / "out" / "join_judge_pilot_run1" / "join_flaw_rows.csv"
REAL_CALLS = ROOT / "judge_2026-12-17" / "judge_pilot_run1" / "calls.jsonl"
REAL_PINS = {
    str(REAL_JOIN): "b89dd725b9f027b46ae3bbf2800c135971d4b3da4e0597a9ee9185a13bf7372d",
    str(REAL_JOIN.parent / "left_out.csv"): "3a69007864a23502feea0403248c7fe08b3de58db41927e83226589033109033",
    str(REAL_CALLS): "02fe9cdfc0fdee394f27e639b42a0186102b678f07a770db59593e42e0ef374e",
}
JOIN_HEADER = ["reply", "model", "doc", "replica", "flaw_id", "slot", "label", "L1", "L2", "L3", "judge_level",
               "problem_no", "score_20", "total_differs"]
SCOPE = {GEMINI: "gemini", NEMOTRON: "nemotron", MUSE: "muse"}
MAIN = (GEMINI, NEMOTRON)
SLOTS = ("S1", "S2", "S3", "S4")
REFERENCE_PCT = 90
SPOT_SEED = 20261221
SPOT_PER_MODEL = 10
SHARE_TOL = 1.0          # "about 88%": the share matched may differ from the docs by at most 1.0 percentage point
REFS = {   # numbers already in the user's docs (2026-12-19 baseline + problem_counts), given 2026-12-21
    GEMINI: dict(flaws=480, found=239, found_pct=49.8, mean_listed=2.56, share_matched=88),
    NEMOTRON: dict(flaws=456, found=307, found_pct=67.3, mean_listed=4.06, share_matched=74),
}
QUOTE_RE = re.compile(r'"([^"]+)"|\u201c([^\u201d]+)\u201d')


# ---------------------------------------------------------------- small pieces
def quoted(text):
    parts = [(a or b).strip() for a, b in QUOTE_RE.findall(text or "")]
    parts = [p for p in parts if p]
    return " | ".join(parts) if parts else "(no quote marks)"


def f1(p, r):
    if p is None or r is None:
        return None
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


def _mean(xs):
    return statistics.mean(xs) if xs else None


def _sd(xs):
    return statistics.stdev(xs) if len(xs) >= 2 else None


def _cell(v, nd=4):
    if v is None:
        return ""
    return round(v, nd) if isinstance(v, float) else v


def draw_spot(pool, seed=SPOT_SEED, per_model=SPOT_PER_MODEL):
    """pool: dicts with model, doc, call_id, problem_no. Gemini and Nemotron only; up to per_model each, taken one
    document at a time (round robin over documents in a seeded order). Codes SP-01.. in a seeded shuffle, so the
    code order does not show the model. Same result whatever the input order."""
    pool = sorted((p for p in pool if p["model"] in MAIN), key=lambda p: (p["model"], p["doc"], p["call_id"], p["problem_no"]))
    rng = random.Random(seed)
    picks = []
    for m in MAIN:
        by_doc = {}
        for p in pool:
            if p["model"] == m:
                by_doc.setdefault(p["doc"], []).append(p)
        docs = sorted(by_doc)
        for d in docs:
            rng.shuffle(by_doc[d])
        rng.shuffle(docs)
        got = []
        while len(got) < per_model and any(by_doc[d] for d in docs):
            for d in docs:
                if by_doc[d] and len(got) < per_model:
                    got.append(by_doc[d].pop(0))
        picks += got
    rng.shuffle(picks)
    return [dict(p, spot_code=f"SP-{i:02d}") for i, p in enumerate(picks, 1)]


def check_pins(pins, join_path):
    if pins is None:
        return
    pins = {str(Path(p).resolve()): h for p, h in pins.items()}
    if str(Path(join_path).resolve()) not in pins:
        raise C.Stop(f"STOP: the join file given is not the pinned one ({join_path})")
    bad = [Path(p).name for p, h in pins.items() if not Path(p).is_file() or C.sha_file(p) != h]
    C.say(f"[hash] {len(pins)} pinned files checked: {'all OK' if not bad else 'DIFFERENT: ' + ', '.join(bad)}")
    if bad:
        raise C.Stop(f"STOP: input hash differs from the pinned value: {bad}")


def summarise(replies):
    """replies: list of per-reply dicts of one scope -> dict of totals, pooled and per-reply values."""
    s = lambda k: sum(r[k] for r in replies)
    n = len(replies)
    flaws, found, listed, matched, m2 = 4 * n, s("found"), s("listed"), s("matched"), s("matched_L2")
    rec = found / flaws if flaws else None
    prec = matched / listed if listed else None
    precs = [r["precision"] for r in replies if r["precision"] is not None]
    f1s = [r["f1"] for r in replies if r["f1"] is not None]
    recs = [r["recall"] for r in replies]; fps = [r["fp"] for r in replies]
    share = round(100 * matched / listed, 1) if listed else None
    return dict(n_replies=n, n_prec_defined=len(precs), n_zero_problems=sum(r["listed"] == 0 for r in replies),
                flaws=flaws, found=found, missed=flaws - found, listed=listed, matched=matched, unmatched=listed - matched,
                matched_L2=m2, unmatched_L2=listed - m2, recall=rec, precision=prec, f1=f1(prec, rec),
                precision_L2=(m2 / listed if listed else None),
                mean_recall=_mean(recs), sd_recall=_sd(recs), mean_precision=_mean(precs), sd_precision=_sd(precs),
                mean_f1=_mean(f1s), sd_f1=_sd(f1s), mean_fp=_mean(fps), sd_fp=_sd(fps),
                mean_listed=round(listed / n, 2) if n else None, share_matched_pct=share,
                gap_pp=round(100 * matched / listed - REFERENCE_PCT, 1) if listed else None)


PER_MODEL_COLS = ["n_replies", "n_prec_defined", "n_zero_problems", "flaws", "found", "missed", "listed", "matched",
                  "unmatched", "matched_L2", "unmatched_L2", "recall", "precision", "f1", "precision_L2", "mean_recall",
                  "sd_recall", "mean_precision", "sd_precision", "mean_f1", "sd_f1", "mean_fp", "sd_fp", "mean_listed",
                  "share_matched_pct", "gap_pp"]
REPLY_COLS = ["call_id", "model", "doc", "replica", "listed", "matched", "matched_L2", "found", "recall", "precision",
              "f1", "fp", "fp_L2"]
TYPE_COLS = ["scope", "slot", "flaws", "found", "missed", "recall_pct", "matched_problems", "matched_problems_L2"]
FMU_COLS = ["scope", "found_flaws", "missed_flaws", "unmatched_problems", "note"]
FMU_NOTE = "found and missed count flaws (L2); unmatched counts listed problems (L1 rule); no true-negative cell"


# ---------------------------------------------------------------- main
def run(argv=None, ins=None, check10_file=CHECK10_FILE, out_root=OUT_ROOT, calls_path=REAL_CALLS, pins=REAL_PINS, refs=REFS):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--join", required=True)
    ap.add_argument("--out")
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    ins = ins or C.real_inputs()
    seal = Seal(ins, a.unseal, check10_file)
    C.say(f"[seal] {seal.describe()}")
    join_path = Path(a.join) if Path(a.join).is_absolute() else (HERE / a.join)
    join_path = join_path.resolve()
    check_pins(pins, join_path)
    with open(join_path, encoding="utf-8") as fh:
        header = next(csv.reader(fh), [])
    if header != JOIN_HEADER:
        raise C.Stop(f"STOP: join file header differs from the expected columns")
    rows, replies = read_join(join_path, seal)                        # seal.require() before anything is counted
    left_path = join_path.parent / "left_out.csv"
    if not left_path.is_file():
        raise C.Stop("STOP: left_out.csv not found beside the join file")
    with open(left_path, encoding="utf-8") as fh:
        left = {r["call_id"]: r["reason"] for r in csv.DictReader(fh)}

    # --- judge statuses (not sealed): join = latest ok, left_out = latest not ok
    r2c, _ = C.load_code_key(ins)
    recs = C.Records(calls_path, r2c)
    not_ok = [c for c in replies if recs.status(c) != "ok"]
    if not_ok:
        raise C.Stop(f"STOP: {len(not_ok)} replies in the join have a latest judge status that is not ok")
    bad_status = {c for c in recs.call_ids() if recs.status(c) != "ok"}
    if bad_status != set(left) or set(left) & set(replies):
        raise C.Stop(f"STOP: left_out.csv ({len(left)}) does not match the replies whose latest judge status is not ok "
                     f"({len(bad_status)})")

    # --- per reply
    parsed = C.load_parsed(ins)
    key = C.load_key(ins)
    per = {}
    for r in rows:
        per.setdefault(r["reply"], []).append(r)
    R = {}
    for cid, rs in per.items():
        p = parsed.get(cid)
        if p is None or p["model"] != rs[0]["model"]:
            raise C.Stop(f"STOP: a join reply is missing from the parsed file, or its model differs")
        if rs[0]["model"] not in SCOPE:
            raise C.Stop(f"STOP: unknown study model in the join file")
        n = p["n_problems"]
        if len(p.get("problems", [])) != n:
            raise C.Stop("STOP: n_problems differs from the length of the problem list in the parsed file")
        m1, m2, found = set(), set(), 0
        for r in rs:
            f = key.get(r["flaw_id"])
            if f is None or f["slot"] != r["slot"]:
                raise C.Stop("STOP: a flaw id in the join is not in the answer key, or its slot differs")
            lv = [r[k] for k in ("L1", "L2", "L3")]
            if any(v not in ("True", "False") for v in lv):
                raise C.Stop("STOP: L1/L2/L3 value in the join is not True/False")
            l1, l2, l3 = (v == "True" for v in lv)
            if (l3 and not l2) or (l2 and not l1):
                raise C.Stop("STOP: levels in the join are not nested")
            pn = int(r["problem_no"])
            if (pn >= 1) != l1:
                raise C.Stop("STOP: problem_no and L1 disagree (problem_no >= 1 must mean L1 TRUE)")
            if pn > n:
                raise C.Stop("STOP: problem_no above the number of problems listed")
            if l1:
                m1.add(pn)
            if l2:
                m2.add(pn); found += 1
        rec = found / 4
        prec = len(m1) / n if n else None
        R[cid] = dict(call_id=cid, model=p["model"], doc=p["doc"], replica=p["replica"], listed=n, matched=len(m1),
                      matched_L2=len(m2), found=found, recall=rec, precision=prec, f1=f1(prec, rec), fp=n - len(m1),
                      fp_L2=n - len(m2), unmatched_nos=[k for k in range(1, n + 1) if k not in m1])

    # --- which replies are in the totals
    inc_rows, included = [], {s: [0, 0] for s in SCOPE.values()}
    for cid, p in sorted(parsed.items()):
        s = SCOPE.get(p["model"])
        if s is None:
            raise C.Stop("STOP: unknown model in the parsed file")
        if cid in R:
            inc_rows.append([cid, p["model"], p["doc"], p["replica"], "yes", ""]); included[s][0] += 1
        else:
            why = left.get(cid) or (recs.status(cid) if cid in recs else "no judge record")
            inc_rows.append([cid, p["model"], p["doc"], p["replica"], "no", why]); included[s][1] += 1
    included = {s: tuple(v) for s, v in included.items()}
    reasons = {}
    for row in inc_rows:
        if row[4] == "no":
            reasons[row[5]] = reasons.get(row[5], 0) + 1
    C.say(f"[replies] {len(R)} replies in the totals (all with a valid judge answer); {len(inc_rows) - len(R)} left out")
    for s, (i, o) in included.items():
        C.say(f"[replies]   {s}: {i} in the totals, {o} left out")
    C.say(f"[replies] left out = judge failed (no judge answer): {reasons or 'none'}. They are in no total and are "
          f"NOT counted as missed; listed in replies_included.csv.")

    # --- totals
    by = lambda models: [r for r in R.values() if r["model"] in models]
    S = {"gemini": summarise(by((GEMINI,))), "nemotron": summarise(by((NEMOTRON,))),
         "gemini+nemotron": summarise(by(MAIN))}
    muse = summarise(by((MUSE,)))

    # --- reference check BEFORE any new number is shown
    ref_rows, bad = [], []
    for m, ref in refs.items():
        s = S[SCOPE[m]]
        got = dict(flaws=s["flaws"], found=s["found"],
                   found_pct=round(100 * s["found"] / s["flaws"], 1) if s["flaws"] else None,
                   mean_listed=s["mean_listed"], share_matched=s["share_matched_pct"])
        for k, want in ref.items():
            g = got[k]
            ok = g is not None and (abs(g - want) <= SHARE_TOL if k == "share_matched" else g == want)
            ref_rows.append([SCOPE[m], k, g, want, SHARE_TOL if k == "share_matched" else 0, "ok" if ok else "DIFFERENT"])
            if not ok:
                bad.append(f"{SCOPE[m]} {k}: got {g}, docs say {want}")
    if bad:
        raise C.Stop("STOP: reference check failed (nothing written, no new number shown): " + "; ".join(bad))
    C.say(f"[reference] all {len(ref_rows)} numbers match the docs " + ", ".join(f"{r[0]} {r[1]}={r[2]}" for r in ref_rows))

    # --- per type
    def per_type(models):
        out = {}
        for slot in SLOTS:
            rs = [r for r in rows if r["model"] in models and r["slot"] == slot]
            fl, fo = len(rs), sum(r["L2"] == "True" for r in rs)
            mp = {(r["reply"], r["problem_no"]) for r in rs if r["L1"] == "True"}
            mp2 = {(r["reply"], r["problem_no"]) for r in rs if r["L2"] == "True"}
            out[slot] = (fl, fo, fl - fo, round(100 * fo / fl, 1) if fl else None, len(mp), len(mp2))
        return out
    T = {}
    for m in MAIN:
        for slot, v in per_type((m,)).items():
            T[(SCOPE[m], slot)] = v
    TM = per_type((MUSE,))
    fmu = {s: (S[s]["found"], S[s]["missed"], S[s]["unmatched"]) for s in ("gemini", "nemotron")}
    fmu["muse"] = (muse["found"], muse["missed"], muse["unmatched"])

    for s in ("gemini", "nemotron", "gemini+nemotron"):
        v = S[s]
        C.say(f"[new] {s}: n {v['n_replies']}, recall {_cell(v['recall'], 3)}, precision {_cell(v['precision'], 3)}, "
              f"F1 {_cell(v['f1'], 3)}, FP {v['unmatched']}, share matched {v['share_matched_pct']}% (reference {REFERENCE_PCT}%)")

    # --- spot pool and draw
    pool = [dict(model=r["model"], doc=r["doc"], call_id=c, problem_no=k) for c, r in R.items() if r["model"] in MAIN
            for k in r["unmatched_nos"]]
    picks = sorted(draw_spot(pool), key=lambda p: p["spot_code"])
    fbd = C.flaws_by_doc(ins)

    # --- write (only now; the folder must be new)
    out = C.new_out_dir(Path(out_root) / (a.out or f"metrics_{join_path.parent.name}"))
    C.write_csv(out / "per_model.csv", ["scope"] + PER_MODEL_COLS,
                [[s] + [_cell(S[s][k]) for k in PER_MODEL_COLS] for s in ("gemini", "nemotron", "gemini+nemotron")])
    C.write_csv(out / "RECORD_ONLY_muse_per_model.csv", ["scope"] + PER_MODEL_COLS,
                [["muse (record only)"] + [_cell(muse[k]) for k in PER_MODEL_COLS]])
    C.write_csv(out / "per_type.csv", TYPE_COLS, [[s, sl, *[_cell(x) for x in v]] for (s, sl), v in T.items()])
    C.write_csv(out / "RECORD_ONLY_muse_per_type.csv", TYPE_COLS,
                [["muse (record only)", sl, *[_cell(x) for x in v]] for sl, v in TM.items()])
    C.write_csv(out / "found_missed_unmatched.csv", FMU_COLS, [[s, *fmu[s], FMU_NOTE] for s in ("gemini", "nemotron")])
    C.write_csv(out / "RECORD_ONLY_muse_found_missed_unmatched.csv", FMU_COLS, [["muse (record only)", *fmu["muse"], FMU_NOTE]])
    C.write_csv(out / "share_matched.csv", ["scope", "listed", "matched", "share_matched_pct", "reference_pct", "gap_pp", "note"],
                [[s, S[s]["listed"], S[s]["matched"], f"{S[s]['share_matched_pct']:.1f}", REFERENCE_PCT, f"{S[s]['gap_pp']:.1f}",
                  "reference for comparison only, not a target"] for s in ("gemini", "nemotron", "gemini+nemotron")])
    rrow = lambda r: [_cell(r[k]) for k in REPLY_COLS]
    C.write_csv(out / "per_reply.csv", REPLY_COLS, [rrow(r) for c, r in sorted(R.items()) if r["model"] in MAIN])
    C.write_csv(out / "RECORD_ONLY_muse_per_reply.csv", REPLY_COLS, [rrow(r) for c, r in sorted(R.items()) if r["model"] == MUSE])
    C.write_csv(out / "replies_included.csv", ["call_id", "model", "doc", "replica", "in_totals", "reason"], inc_rows)
    C.write_csv(out / "reference_check.csv", ["scope", "item", "got", "docs", "tolerance", "result"], ref_rows)
    blind_head = ["spot_code", "doc", "problem_no", "quoted", "problem_text"]
    for i in range(1, 5):
        blind_head += [f"flaw{i}_changed", f"flaw{i}_other"]
    blind_head += ["your_mark", "your_note"]
    blind = []
    for p in picks:
        text = parsed[p["call_id"]]["problems"][p["problem_no"] - 1]
        row = [p["spot_code"], p["doc"], p["problem_no"], quoted(text), text]
        for fid in fbd[p["doc"]]:
            f = key[fid]
            row += [f["new_sentence"], "same sentence" if f.get("anchor_same_sentence") else f["anchor"]]
        blind.append(row + ["", ""])
    C.write_csv(out / "spot_check_blind.csv", blind_head, blind)
    C.write_csv(out / "spot_check_key.csv", ["spot_code", "call_id", "model", "problem_no"],
                [[p["spot_code"], p["call_id"], p["model"], p["problem_no"]] for p in picks])
    n_g = sum(p["model"] == GEMINI for p in picks); n_n = len(picks) - n_g
    C.say(f"[spot] seed {SPOT_SEED}: pool {len(pool)} unmatched problems; drawn {n_g} + {n_n} (target {SPOT_PER_MODEL} each), blind")
    inputs = [("join_flaw_rows.csv", join_path), ("left_out.csv", left_path), ("calls.jsonl", Path(calls_path)),
              (Path(ins.parsed_replies).name, ins.parsed_replies), (Path(ins.answer_key).name, ins.answer_key),
              (Path(ins.judge_inputs).name, ins.judge_inputs), (Path(ins.code_key).name, ins.code_key),
              (Path(ins.sample_ids).name, ins.sample_ids)] + [(n, EA / n) for n in IMPORTED] + [("metrics.py", Path(__file__))]
    C.write_hashes(out, [("INPUT " + n, C.sha_file(p), Path(p).stat().st_size) for n, p in inputs])
    C.say(f"[saved] {out}")
    return dict(out=out, per_reply=R, per_model=S, muse=muse, per_type=T, fmu=fmu, included=included, picks=picks)


if __name__ == "__main__":
    run()
