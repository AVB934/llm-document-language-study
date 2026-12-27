"""join.py (english_analysis_2026-12-19), job (b): one row per flaw per reply. No network, no model calls.

  python -I join.py [--run-dir judge_pilot_run1] [--out NAME] [--unseal UNSEAL]

* The LATEST judge record per reply is used. Replies whose latest status is not ok (failed / invalid_json /
  provider_mismatch / no record), and ok replies failing the re-check with validate_judge_output.py, go to
  left_out.csv and get no rows.
* Seal: while sealed only the open replies (20 practice + the 10 hand-check replies once their marks file exists)
  get rows; sealed replies are skipped without being read, and only their number is printed.
* Columns: reply (call_id), model, doc, replica, flaw_id, slot (S1-S4, answer key), label (F1-F4), L1, L2, L3,
  judge_level, problem_no, score_20 (parsed `total`), total_differs.
* Writes out/<NAME>/ (new folder): join_flaw_rows.csv, left_out.csv, hashes.csv.
"""
import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from seal import CHECK10_FILE, Seal

OUT_ROOT = C.HERE / "out"
JOIN_HEADER = ["reply", "model", "doc", "replica", "flaw_id", "slot", "label", "L1", "L2", "L3", "judge_level", "problem_no",
               "score_20", "total_differs"]


def run(argv, ins=None, check10_file=CHECK10_FILE, out_root=OUT_ROOT, run_root=C.JUDGE_DIR):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", default="judge_pilot_run1")
    ap.add_argument("--out")
    ap.add_argument("--unseal")
    ap.add_argument("--model", default=C.JUDGE_MODEL)
    a = ap.parse_args(argv)
    ins = ins or C.real_inputs()
    seal = Seal(ins, a.unseal, check10_file)
    C.say(f"[seal] {seal.describe()}")
    run_dir = Path(a.run_dir) if Path(a.run_dir).is_absolute() else Path(run_root) / a.run_dir
    key, fbd, parsed = C.load_key(ins), C.flaws_by_doc(ins), C.load_parsed(ins)
    r2c, _ = C.load_code_key(ins)
    bad = [c for c, r in parsed.items() if r["parse_status"] != "ok"]
    if bad:
        raise C.Stop(f"STOP: {len(bad)} parsed replies are not parse_status ok")
    recs = C.Records(run_dir / "calls.jsonl", r2c, a.model)
    extra = [c for c in recs.call_ids() if c not in parsed]
    if extra:
        raise C.Stop(f"STOP: {len(extra)} judge records are for replies not in the parsed file")
    validate = C.load_validator(ins)
    answers, left, n_sealed = C.open_answers(recs, seal, validate, parsed)
    rows = []
    for cid in sorted(answers):
        p = parsed[cid]
        for lab, fid in zip(C.LABELS, fbd[p["doc"]]):
            if key[fid]["doc"] != p["doc"]:
                raise C.Stop(f"STOP: {fid} is not a flaw of {p['doc']} in the answer key")
            j = answers[cid][lab]
            rows.append([cid, p["model"], p["doc"], p["replica"], fid, key[fid]["slot"], lab, j["L1"], j["L2"], j["L3"],
                         C.judge_level(j), j["problem_no"], p["total"], p["total_differs"]])
    C.say(f"[records] {run_dir.name}/calls.jsonl: {recs.n_lines} records, {len(recs.call_ids())} replies (latest used) | sha256 {recs.sha[:8]}")
    C.say(f"[join] replies in parsed file {len(parsed)} | joined {len(answers)} ({len(rows)} flaw rows) | left out {len(left)} "
          f"({', '.join(f'{w} {sum(1 for _, x in left if x == w)}' for w in sorted({w for _, w in left})) or 'none'}) | sealed, not read {n_sealed}")
    out = C.new_out_dir(Path(out_root) / (a.out or f"join_{run_dir.name}"))
    C.write_csv(out / "join_flaw_rows.csv", JOIN_HEADER, rows)
    C.write_csv(out / "left_out.csv", ["call_id", "reason"], left)
    C.write_hashes(out, [("INPUT " + run_dir.name + "/calls.jsonl", recs.sha, recs.path.stat().st_size)])
    C.say(f"[saved] {out.name}/join_flaw_rows.csv, left_out.csv, hashes.csv")
    return dict(out=out, rows=rows, left=left, n_sealed=n_sealed, answers=answers)


if __name__ == "__main__":
    run(None)
