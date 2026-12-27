"""list_length.py (english_analysis_2026-12-19), job 3 of 2026-12-20: flaws found per reply by length of the
problem list. No network, no model calls, no reply text read (only n_problems from the parsed file).

  python -I list_length.py --join out/<join folder>/join_flaw_rows.csv [--out NAME] [--unseal UNSEAL]

* Input: a join.py output + parsed_pilot_2026-12-16.jsonl (n_problems). Seal: every reply must be open, or --unseal UNSEAL.
* found = L2 TRUE flaws per reply (0-4). Bins of n_problems: 0 (only if any), 1, 2, 3, 4, 5-6, 7+.
* Per scope (each model, all 3 pooled): per bin n replies and mean found; and replies listing fewer than 4 problems
  (count, n, percent).
* Writes out/<NAME>/ (new folder): list_length_bins.csv, list_length_short.csv, hashes.csv.
"""
import argparse, statistics, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from hit_rates import MODELS3, read_join
from seal import CHECK10_FILE, Seal

OUT_ROOT = C.HERE / "out"
BINS = ("0", "1", "2", "3", "4", "5-6", "7+")


def short(m):
    return m.split("/")[-1].split(":")[0]


def bin_of(n):
    return str(n) if n <= 4 else "5-6" if n <= 6 else "7+"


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
    other = sorted({r["model"] for r in rows} - set(MODELS3))
    if other:
        raise C.Stop(f"STOP: unknown study model(s) in the join file: {other}")
    parsed = C.load_parsed(ins)
    per = {}
    for r in rows:
        per.setdefault(r["reply"], []).append(r)
    stats = {}
    for cid, rs in per.items():
        if cid not in parsed or parsed[cid]["model"] != rs[0]["model"]:
            raise C.Stop(f"STOP: a reply in the join file is missing from the parsed file or has a different model")
        n = int(parsed[cid]["n_problems"])
        if n < 0:
            raise C.Stop("STOP: negative n_problems in the parsed file")
        stats[cid] = (rs[0]["model"], n, sum(r["L2"] == "True" for r in rs))
    bins = [b for b in BINS if b != "0" or any(v[1] == 0 for v in stats.values())]
    scopes = [(short(m), (m,)) for m in MODELS3] + [("all_3_models", MODELS3)]
    mean = lambda xs: round(statistics.mean(xs), 2) if xs else ""
    bin_rows, short_rows = [], []
    for name, ms in scopes:
        s = [v for v in stats.values() if v[0] in ms]
        for b in bins:
            f = [v[2] for v in s if bin_of(v[1]) == b]
            bin_rows.append([name, b, len(f), mean(f)])
        k = sum(v[1] < 4 for v in s)
        short_rows.append([name, len(s), k, C.fmt_pct(k, len(s)), mean([v[1] for v in s]), mean([v[2] for v in s])])
    C.say(f"[join] {join_path.name}: {len(stats)} replies")
    C.say("mean found (L2, of 4) per reply by problems listed; [n replies]")
    C.say(f"{'scope':<28} " + " ".join(f"{b:>11}" for b in bins) + f" | {'<4 listed':>14}")
    for (name, n, k, pct, _, _) in short_rows:
        cells = [r for r in bin_rows if r[0] == name]
        C.say(f"{name:<28} " + " ".join(f"{f'{r[3]} [{r[2]}]':>11}" for r in cells) + f" | {f'{k}/{n} {pct}%':>14}")
    out = C.new_out_dir(Path(out_root) / (a.out or f"list_length_{join_path.parent.name}"))
    C.write_csv(out / "list_length_bins.csv", ["scope", "n_problems_bin", "n_replies", "mean_found"], bin_rows)
    C.write_csv(out / "list_length_short.csv", ["scope", "n_replies", "n_fewer_than_4", "pct_fewer_than_4", "mean_problems",
                                                "mean_found"], short_rows)
    C.write_hashes(out, [("INPUT " + join_path.name, C.sha_file(join_path), join_path.stat().st_size),
                         ("INPUT parsed_pilot_2026-12-16.jsonl", C.sha_file(ins.parsed_replies), Path(ins.parsed_replies).stat().st_size)])
    C.say(f"[saved] {out.name}/list_length_bins.csv, list_length_short.csv, hashes.csv")
    return dict(out=out, bin_rows=bin_rows, short_rows=short_rows)


if __name__ == "__main__":
    run(None)
