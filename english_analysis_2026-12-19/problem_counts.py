"""problem_counts.py (english_analysis_2026-12-19): numbered problems per reply, and how many are not matched to a
planted flaw. No network, no model calls, no reply text read (only n_problems from the parsed file).

  python -I problem_counts.py --join out/<join folder>/join_flaw_rows.csv [--out NAME] [--unseal UNSEAL]

* Replies = the replies in the join file (answered only). n_problems from parsed_pilot_2026-12-16.jsonl.
* matched (main) = distinct problem numbers the judge linked to any planted flaw (problem_no >= 1, i.e. L1 TRUE).
  matched_L2 = distinct problem numbers linked to a flaw found at L2. unmatched = n_problems - matched.
* Seal: every reply in the join file must be open (or --unseal UNSEAL).
* Writes out/<NAME>/ (new folder): problem_counts.csv, hashes.csv.
"""
import argparse, statistics, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from hit_rates import MODELS2, MODELS3, read_join
from seal import CHECK10_FILE, Seal

OUT_ROOT = C.HERE / "out"


def run(argv, ins=None, check10_file=CHECK10_FILE, out_root=OUT_ROOT):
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
    parsed = C.load_parsed(ins)
    per = {}
    for r in rows:
        per.setdefault(r["reply"], []).append(r)
    stats = {}
    for cid, rs in per.items():
        n = parsed[cid]["n_problems"]
        m_any = {int(r["problem_no"]) for r in rs if int(r["problem_no"]) >= 1}
        m_l2 = {int(r["problem_no"]) for r in rs if r["L2"] == "True"}
        if any(p > n for p in m_any) or rs[0]["model"] != parsed[cid]["model"]:
            raise C.Stop(f"STOP: {cid}: problem_no above n_problems, or model differs from the parsed reply")
        stats[cid] = (rs[0]["model"], n, len(m_any), n - len(m_any), n - len(m_l2))
    short = lambda m: m.split("/")[-1].split(":")[0]
    scopes = [(short(m), (m,)) for m in MODELS3] + [("all_3_models", MODELS3), ("gemini+nemotron", MODELS2)]
    out_rows = []
    mean = lambda xs: round(statistics.mean(xs), 2) if xs else ""
    sd = lambda xs: round(statistics.stdev(xs), 2) if len(xs) >= 2 else ""
    C.say(f"[join] {join_path.name}: {len(per)} replies")
    C.say(f"{'scope':<28} {'n':>4} {'problems':>9} {'SD':>5} {'matched':>8} {'unmatched':>10} {'SD':>5} {'unmatched_L2':>13}")
    for name, ms in scopes:
        s = [v for v in stats.values() if v[0] in ms]
        cols = [[v[i] for v in s] for i in (1, 2, 3, 4)]
        row = [name, len(s), mean(cols[0]), sd(cols[0]), mean(cols[1]), mean(cols[2]), sd(cols[2]), mean(cols[3]),
               sum(cols[0]), sum(cols[2])]
        out_rows.append(row)
        C.say(f"{name:<28} {len(s):>4} {row[2]!s:>9} {row[3]!s:>5} {row[4]!s:>8} {row[5]!s:>10} {row[6]!s:>5} {row[7]!s:>13}")
    out = C.new_out_dir(Path(out_root) / (a.out or f"problem_counts_{join_path.parent.name}"))
    C.write_csv(out / "problem_counts.csv", ["scope", "n_replies", "mean_problems", "sd_problems", "mean_matched_any_level",
                                             "mean_unmatched", "sd_unmatched", "mean_unmatched_vs_L2", "total_problems",
                                             "total_unmatched"], out_rows)
    C.write_hashes(out, [("INPUT " + join_path.name, C.sha_file(join_path), join_path.stat().st_size),
                         ("INPUT parsed_pilot_2026-12-16.jsonl", C.sha_file(ins.parsed_replies), Path(ins.parsed_replies).stat().st_size)])
    C.say(f"[saved] {out.name}/problem_counts.csv, hashes.csv")
    return dict(out=out, rows=out_rows)


if __name__ == "__main__":
    run(None)
