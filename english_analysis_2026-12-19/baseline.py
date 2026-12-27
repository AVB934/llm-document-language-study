"""baseline.py (english_analysis_2026-12-19), job (e): English baseline per model and per flaw type. No network, no model calls.

  python -I baseline.py --join out/<join folder>/join_flaw_rows.csv [--out NAME] [--unseal UNSEAL]

* Input: a join.py output (answered replies only; failed / invalid replies already left out).
* Seal: every reply in the join file must be open (or --unseal UNSEAL), else STOP before anything is counted.
* found = L2 TRUE. Scopes: each study model, all 3 models, Gemini + Nemotron.
  baseline_by_model.csv: n replies, flaws found, mean flaws found per reply (out of 4) with SD, percent found
    (found / 4n), mean score out of 20 (parsed `total`) with SD, and how many replies have total_differs.
  baseline_by_model_slot.csv: per scope and slot S1-S4: n replies, found, percent found (= mean found per reply, out of 1).
* score_20 and total_differs in the join file are checked against the parsed replies (must be equal).
* Writes out/<NAME>/ (new folder): baseline_by_model.csv, baseline_by_model_slot.csv, hashes.csv.
"""
import argparse, statistics, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from hit_rates import MODELS2, MODELS3, read_join
from seal import CHECK10_FILE, Seal

OUT_ROOT = C.HERE / "out"
SLOTS = ("S1", "S2", "S3", "S4")


def sd(xs):
    return round(statistics.stdev(xs), 2) if len(xs) >= 2 else ""


def run(argv, ins=None, check10_file=CHECK10_FILE, out_root=OUT_ROOT, models3=MODELS3, models2=MODELS2):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--join", required=True)
    ap.add_argument("--out")
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    ins = ins or C.real_inputs()
    seal = Seal(ins, a.unseal, check10_file)
    C.say(f"[seal] {seal.describe()}")
    join_path = Path(a.join) if Path(a.join).is_absolute() else C.HERE / a.join
    rows, replies = read_join(join_path, seal)
    other = sorted({r["model"] for r in rows} - set(models3))
    if other:
        raise C.Stop(f"STOP: unknown study model(s) in the join file: {other}")
    parsed = C.load_parsed(ins)
    per = {}
    for r in rows:
        per.setdefault(r["reply"], []).append(r)
    bad = []
    for cid, rs in per.items():
        p = parsed.get(cid)
        if p is None:
            bad.append(f"{cid}: not in the parsed replies"); continue
        if any(int(r["score_20"]) != p["total"] or (r["total_differs"] == "True") != p["total_differs"] or r["model"] != p["model"] for r in rs):
            bad.append(f"{cid}: score_20 / total_differs / model differ from the parsed reply")
        if any(r["slot"] not in SLOTS for r in rs) or sorted(r["slot"] for r in rs) != list(SLOTS):
            bad.append(f"{cid}: slots are not S1-S4 once each")
    if bad:
        for b in bad[:20]:
            C.say("  " + b)
        raise C.Stop(f"STOP: {len(bad)} replies in the join file do not match the parsed replies")

    short = lambda m: m.split("/")[-1].split(":")[0]
    scopes = [(short(m), (m,)) for m in models3] + [("all_3_models", tuple(models3)), ("gemini+nemotron", tuple(models2))]
    by_model, by_slot = [], []
    C.say(f"[join] {join_path.name}: {len(per)} replies, {len(rows)} flaw rows")
    C.say(f"{'scope':<34} {'n':>4} {'found':>6} {'mean/4':>7} {'SD':>5} {'% found':>8} {'score/20':>9} {'SD':>5} {'total_differs':>14}")
    for name, ms in scopes:
        reps = [cid for cid, rs in per.items() if rs[0]["model"] in ms]
        found = [sum(r["L2"] == "True" for r in per[c]) for c in reps]
        score = [parsed[c]["total"] for c in reps]
        n = len(reps)
        mean_f = round(statistics.mean(found), 2) if n else ""
        pct = C.fmt_pct(sum(found), 4 * n)
        mean_s = round(statistics.mean(score), 2) if n else ""
        n_diff = sum(parsed[c]["total_differs"] for c in reps)
        by_model.append([name, n, sum(found), mean_f, sd(found), pct, mean_s, sd(score), n_diff])
        C.say(f"{name:<34} {n:>4} {sum(found):>6} {mean_f!s:>7} {sd(found)!s:>5} {pct:>8} {mean_s!s:>9} {sd(score)!s:>5} {n_diff:>14}")
        for s in SLOTS:
            k = sum(1 for c in reps for r in per[c] if r["slot"] == s and r["L2"] == "True")
            by_slot.append([name, s, n, k, C.fmt_pct(k, n)])
    C.say("\nper slot, % found (n replies):")
    for name, _ in scopes:
        C.say(f"  {name:<34} " + "  ".join(f"{r[1]} {r[4] or '-'}% ({r[2]})" for r in by_slot if r[0] == name))
    out = C.new_out_dir(Path(out_root) / (a.out or f"baseline_{join_path.parent.name}"))
    C.write_csv(out / "baseline_by_model.csv", ["scope", "n_replies", "flaws_found", "mean_found_per_reply_of_4", "sd_found",
                                                "pct_found", "mean_score_20", "sd_score_20", "n_total_differs"], by_model)
    C.write_csv(out / "baseline_by_model_slot.csv", ["scope", "slot", "n_replies", "found", "pct_found"], by_slot)
    C.write_hashes(out, [("INPUT " + join_path.name, C.sha_file(join_path), join_path.stat().st_size)])
    C.say(f"[saved] {out.name}/baseline_by_model.csv, baseline_by_model_slot.csv, hashes.csv")
    return dict(out=out, by_model=by_model, by_slot=by_slot)


if __name__ == "__main__":
    run(None)
