"""repeat.py (english_analysis_2026-12-19), job (d): agreement between two judge runs. No network, no model calls.

  python -I repeat.py --run-a RUN_A --run-b RUN_B [--out NAME] [--unseal UNSEAL]

* RUN_A / RUN_B: run folders inside judge_2026-12-17/ (or full paths). The LATEST record per reply in each run is used.
* Replies: every reply that has a record in either run. Sealed replies are skipped without being read (count only).
  Open replies not answered (status ok + re-check passed) in BOTH runs go to left_out.csv with the reason per run.
* Per flaw, pooled and per study model, for L1, L2, L3: n, percent agreement, TRUE in both / A only / B only,
  agreement on the TRUE cases 2a/(2a+b+c), Cohen's kappa (reported on L2); also exact level (0-3) agreement.
* Writes out/<NAME>/ (new folder): repeat_summary.csv, repeat_differences.csv, left_out.csv, hashes.csv.
"""
import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from seal import CHECK10_FILE, Seal

OUT_ROOT = C.HERE / "out"


def run(argv, ins=None, check10_file=CHECK10_FILE, out_root=OUT_ROOT, run_root=C.JUDGE_DIR):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-a", required=True)
    ap.add_argument("--run-b", required=True)
    ap.add_argument("--out")
    ap.add_argument("--unseal")
    ap.add_argument("--model", default=C.JUDGE_MODEL)
    a = ap.parse_args(argv)
    ins = ins or C.real_inputs()
    seal = Seal(ins, a.unseal, check10_file)
    C.say(f"[seal] {seal.describe()}")
    rd = lambda x: Path(x) if Path(x).is_absolute() else Path(run_root) / x
    dir_a, dir_b = rd(a.run_a), rd(a.run_b)
    if dir_a.resolve() == dir_b.resolve():
        raise C.Stop("STOP: --run-a and --run-b are the same folder")
    key, fbd, parsed = C.load_key(ins), C.flaws_by_doc(ins), C.load_parsed(ins)
    r2c, _ = C.load_code_key(ins)
    ra, rb = C.Records(dir_a / "calls.jsonl", r2c, a.model), C.Records(dir_b / "calls.jsonl", r2c, a.model)
    ids = sorted(set(ra.call_ids()) | set(rb.call_ids()))
    extra = [c for c in ids if c not in parsed]
    if extra:
        raise C.Stop(f"STOP: {len(extra)} judge records are for replies not in the parsed file")
    open_ids = [c for c in ids if seal.ok(c)]
    n_sealed = len(ids) - len(open_ids)
    validate = C.load_validator(ins)
    ans_a, left_a, _ = C.open_answers(ra, seal, validate, parsed, open_ids)
    ans_b, left_b, _ = C.open_answers(rb, seal, validate, parsed, open_ids)
    why_a, why_b = dict(left_a), dict(left_b)
    both = [c for c in open_ids if c in ans_a and c in ans_b]
    left = [(c, f"A: {why_a.get(c, 'ok')}", f"B: {why_b.get(c, 'ok')}") for c in open_ids if c not in both]

    pairs, lvl, diffs = {}, {}, []
    for cid in both:
        p = parsed[cid]
        for lab, fid in zip(C.LABELS, fbd[p["doc"]]):
            ja, jb = ans_a[cid][lab], ans_b[cid][lab]
            for scope in ("pooled", p["model"]):
                for lv in C.LEVELS:
                    pairs.setdefault((scope, lv), []).append((bool(ja[lv]), bool(jb[lv])))
                lvl.setdefault(scope, []).append(C.judge_level(ja) == C.judge_level(jb))
            if any(ja[lv] != jb[lv] for lv in C.LEVELS):
                diffs.append([cid, p["model"], fid, key[fid]["slot"], lab, C.judge_level(ja), C.judge_level(jb),
                              " ".join(lv for lv in C.LEVELS if ja[lv] != jb[lv])])
    C.say(f"[runs] A {dir_a.name}: {ra.n_lines} records, {len(ra.call_ids())} replies | B {dir_b.name}: {rb.n_lines} records, "
          f"{len(rb.call_ids())} replies (latest used)")
    C.say(f"[replies] in either run {len(ids)} | sealed, not read {n_sealed} | open {len(open_ids)} | answered in both {len(both)} "
          f"({4 * len(both)} flaw rows) | left out {len(left)}")
    scopes = ["pooled"] + sorted({s for s, _ in pairs if s != "pooled"})
    summary = []
    for scope in scopes:
        C.say(f"\n=== {scope} ===")
        for lv in C.LEVELS:
            s = C.agreement(pairs.get((scope, lv), []))
            summary.append([scope, lv, s["n"], s["agree"], round(s["pct"], 1), s["both_true"], s["first_only"], s["second_only"],
                            round(s["true_agree"], 3), round(s["kappa"], 3) if lv == "L2" else ""])
            if s["n"]:
                C.say(f"  {lv}: n {s['n']} | agreement {s['agree']}/{s['n']} = {s['pct']:.1f}% | TRUE in both {s['both_true']}, "
                      f"A only {s['first_only']}, B only {s['second_only']} | TRUE agreement {s['true_agree']:.3f}"
                      + (f" | Cohen's kappa {s['kappa']:.3f}" if lv == "L2" else ""))
        e = lvl.get(scope, [])
        summary.append([scope, "level_0_3", len(e), sum(e), round(100 * sum(e) / len(e), 1) if e else "", "", "", "", "", ""])
        if e:
            C.say(f"  exact level: {sum(e)}/{len(e)} = {100 * sum(e) / len(e):.1f}%")
    C.say(f"\n[differences] flaw rows differing at any level: {len(diffs)} (see repeat_differences.csv)")
    out = C.new_out_dir(Path(out_root) / (a.out or f"repeat_{dir_a.name}_vs_{dir_b.name}"))
    C.write_csv(out / "repeat_summary.csv", ["scope", "level", "n", "agree", "pct_agree", "true_in_both", "a_only", "b_only",
                                             "true_agreement", "kappa_L2"], summary)
    C.write_csv(out / "repeat_differences.csv", ["call_id", "study_model", "flaw_id", "slot", "label", "level_a", "level_b",
                                                 "levels_differing"], diffs)
    C.write_csv(out / "left_out.csv", ["call_id", "run_a", "run_b"], left)
    C.write_hashes(out, [("INPUT A " + dir_a.name + "/calls.jsonl", ra.sha, ra.path.stat().st_size),
                         ("INPUT B " + dir_b.name + "/calls.jsonl", rb.sha, rb.path.stat().st_size)])
    C.say(f"[saved] {out.name}/repeat_summary.csv, repeat_differences.csv, left_out.csv, hashes.csv")
    return dict(out=out, summary=summary, diffs=diffs, left=left, n_sealed=n_sealed, both=both)


if __name__ == "__main__":
    run(None)
