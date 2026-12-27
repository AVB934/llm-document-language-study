"""compare.py (english_analysis_2026-12-19), job (a): judge vs the user's hand marks. No network, no model calls.

  python -I compare.py --run-dir judge_pilot_run1 --hand inputs/handmarks_check10_levels.csv [--out NAME] [--unseal UNSEAL]

* --run-dir: a run folder inside judge_2026-12-17/ (or a full path). The LATEST record per reply is used.
* --hand: a levels CSV with the header reply_code,doc,flaw_id,slot,mark,L1,L2,L3 (the practice format).
  mark 0-3; found = mark 2 or 3. A blank slot is filled from the answer key; a slot that is given must equal the key.
  doc must equal the answer key's doc for the flaw and the parsed reply's doc; each reply needs exactly its 4 flaws.
  L1/L2/L3 may be blank (filled from mark) or TRUE/FALSE equal to mark >= 1/2/3. Any mismatch: listed, then STOP.
* Seal (seal.py): every reply in the hand file must be open, or the script stops before reading any judge answer.
* Gives, pooled and per study model, for L1, L2, L3: n, percent agreement, both TRUE / hand only / judge only,
  agreement on the TRUE cases 2a/(2a+b+c), and Cohen's kappa (reported on L2). Same maths as compare() in v7.
* Writes into out/<NAME>/ (a new folder; nothing is overwritten): hand_filled.csv, compare_rows.csv, summary.csv,
  disagreements.csv, left_out.csv, hashes.csv.
"""
import argparse, csv, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves the script folder off sys.path
import common as C
from seal import CHECK10_FILE, Seal

OUT_ROOT = C.HERE / "out"


def read_hand(path, ins, key, fbd, parsed, r2c):
    """-> (rows filled, list of mismatch strings). Never reads judge output."""
    with open(path, encoding="utf-8-sig") as fh:
        rd = csv.DictReader(fh)
        header = rd.fieldnames
        rows = [dict(r) for r in rd]
    if header != C.HAND_HEADER:
        raise C.Stop(f"STOP: {Path(path).name} header is {header}; expected {C.HAND_HEADER}")
    bad, out, per_reply = [], [], {}
    for i, r in enumerate(rows, 2):
        r = {k: (v or "").strip() for k, v in r.items()}
        where = f"line {i} ({r['reply_code']} {r['flaw_id']})"
        cid = r2c.get(r["reply_code"])
        if not cid:
            bad.append(f"{where}: reply_code not in the code key"); continue
        k = key.get(r["flaw_id"])
        if not k:
            bad.append(f"{where}: flaw_id not in the answer key"); continue
        if r["doc"] != k["doc"]:
            bad.append(f"{where}: doc {r['doc']!r} differs from the answer key ({k['doc']})")
        if cid in parsed and parsed[cid]["doc"] != k["doc"]:
            bad.append(f"{where}: the reply is for {parsed[cid]['doc']}, but the flaw belongs to {k['doc']}")
        if r["slot"] == "":
            r["slot"] = k["slot"]
        elif r["slot"] != k["slot"]:
            bad.append(f"{where}: slot {r['slot']!r} differs from the answer key ({k['slot']})")
        if r["mark"] not in ("0", "1", "2", "3"):
            bad.append(f"{where}: mark {r['mark']!r} is not 0, 1, 2 or 3"); continue
        m = int(r["mark"])
        for n, lv in enumerate(C.LEVELS, 1):
            want = "TRUE" if m >= n else "FALSE"
            if r[lv] == "":
                r[lv] = want
            elif r[lv].upper() != want:
                bad.append(f"{where}: {lv} {r[lv]!r} does not match mark {m}")
            else:
                r[lv] = want
        r["call_id"] = cid
        per_reply.setdefault(r["reply_code"], []).append(r["flaw_id"])
        out.append(r)
    for code, ids in per_reply.items():
        doc = parsed.get(r2c[code], {}).get("doc")
        need = fbd.get(doc, [])
        if sorted(ids) != sorted(need) or len(ids) != 4:
            bad.append(f"{code}: flaws given {sorted(ids)} but the reply's document {doc} has {sorted(need)}")
    return out, bad


def run(argv, ins=None, check10_file=CHECK10_FILE, out_root=OUT_ROOT, run_root=C.JUDGE_DIR):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--hand", required=True)
    ap.add_argument("--out")
    ap.add_argument("--unseal")
    ap.add_argument("--model", default=C.JUDGE_MODEL)
    a = ap.parse_args(argv)

    ins = ins or C.real_inputs()
    seal = Seal(ins, a.unseal, check10_file)
    C.say(f"[seal] {seal.describe()}")
    run_dir = Path(a.run_dir) if Path(a.run_dir).is_absolute() else Path(run_root) / a.run_dir
    hand_path = Path(a.hand) if Path(a.hand).is_absolute() else (C.HERE / a.hand)
    if not hand_path.is_file():
        raise C.Stop(f"STOP: hand file {hand_path} not found")

    key, fbd, parsed = C.load_key(ins), C.flaws_by_doc(ins), C.load_parsed(ins)
    r2c, _ = C.load_code_key(ins)
    hand, bad = read_hand(hand_path, ins, key, fbd, parsed, r2c)
    filled = sum(1 for r in hand if r["slot"])
    if bad:
        C.say(f"[hand] {len(bad)} mismatch(es) in {hand_path.name}:")
        for b in bad:
            C.say("  " + b)
        raise C.Stop("STOP: the hand file does not match the answer key / replies (nothing written)")
    cids = list(dict.fromkeys(r["call_id"] for r in hand))
    C.say(f"[hand] {hand_path.name}: {len(hand)} rows, {len(cids)} replies, slot filled/checked from the answer key, docs match")
    seal.require(cids)                                     # before any judge answer is read

    recs = C.Records(run_dir / "calls.jsonl", r2c, a.model)
    validate = C.load_validator(ins)
    C.say(f"[records] {run_dir.name}/calls.jsonl: {recs.n_lines} records, {len(recs.call_ids())} replies (latest record used) | sha256 {recs.sha[:8]}")

    left, rows, dis = [], [], []
    pairs = {}                                             # (scope, level) -> [(hand, judge)]
    answers = {}
    for cid in cids:
        flaws, why = recs.answer(cid, seal, validate, parsed[cid]["n_problems"])
        if why:
            left.append((cid, why))
        else:
            answers[cid] = flaws
    for r in hand:
        cid = r["call_id"]
        if cid not in answers:
            continue
        lab = C.LABELS[fbd[parsed[cid]["doc"]].index(r["flaw_id"])]
        j = answers[cid][lab]
        jl, m, model = C.judge_level(j), int(r["mark"]), parsed[cid]["model"]
        for n, lv in enumerate(C.LEVELS, 1):
            for scope in ("pooled", model):
                pairs.setdefault((scope, lv), []).append((m >= n, bool(j[lv])))
        rows.append([model, r["reply_code"], r["doc"], r["flaw_id"], r["slot"], lab, m, jl, j["L1"], j["L2"], j["L3"], j["problem_no"]])
        if m != jl:
            probs = parsed[cid]["problems"]
            ptext = probs[j["problem_no"] - 1] if 1 <= j["problem_no"] <= len(probs) else "(none)"
            dis.append([model, r["reply_code"], lab, r["flaw_id"], r["slot"], m, jl, j["problem_no"], ptext])

    scopes = ["pooled"] + sorted({s for s, _ in pairs if s != "pooled"})
    summary = []
    for scope in scopes:
        C.say(f"\n=== {scope} ===")
        for lv in C.LEVELS:
            s = C.agreement(pairs.get((scope, lv), []))
            summary.append([scope, lv, s["n"], s["agree"], round(s["pct"], 1), s["both_true"], s["first_only"], s["second_only"],
                            round(s["true_agree"], 3), round(s["kappa"], 3) if lv == "L2" else ""])
            if s["n"]:
                C.say(f"  {lv}: n {s['n']} | agreement {s['agree']}/{s['n']} = {s['pct']:.1f}% | both TRUE {s['both_true']}, "
                      f"hand only {s['first_only']}, judge only {s['second_only']} | TRUE agreement {s['true_agree']:.3f}"
                      + (f" | Cohen's kappa {s['kappa']:.3f}" if lv == "L2" else ""))
    C.say(f"\n[left out] {len(left)} replies: " + (", ".join(f"{w} {sum(1 for _, x in left if x == w)}" for w in sorted({w for _, w in left})) or "none"))
    C.say(f"[disagreements] hand mark != judge level: {len(dis)} (see disagreements.csv)")

    out = C.new_out_dir(Path(out_root) / (a.out or f"compare_{hand_path.stem}_{run_dir.name}"))
    C.write_csv(out / "hand_filled.csv", C.HAND_HEADER, [[r[k] for k in C.HAND_HEADER] for r in hand])
    C.write_csv(out / "compare_rows.csv", ["study_model", "reply_code", "doc", "flaw_id", "slot", "label", "hand_mark", "judge_level",
                                           "judge_L1", "judge_L2", "judge_L3", "judge_problem_no"], rows)
    C.write_csv(out / "summary.csv", ["scope", "level", "n", "agree", "pct_agree", "both_true", "hand_only", "judge_only",
                                      "true_agreement", "kappa_L2"], summary)
    C.write_csv(out / "disagreements.csv", ["study_model", "reply_code", "label", "flaw_id", "slot", "hand_mark", "judge_level",
                                            "judge_problem_no", "problem_text"], dis)
    C.write_csv(out / "left_out.csv", ["call_id", "reason"], left)
    C.write_hashes(out, [("INPUT " + hand_path.name, C.sha_file(hand_path), hand_path.stat().st_size),
                         ("INPUT " + run_dir.name + "/calls.jsonl", recs.sha, recs.path.stat().st_size)])
    C.say(f"[saved] {out.relative_to(C.HERE) if out.is_relative_to(C.HERE) else out}")
    return dict(out=out, summary=summary, left=left, dis=dis, rows=rows)


if __name__ == "__main__":
    run(None)
