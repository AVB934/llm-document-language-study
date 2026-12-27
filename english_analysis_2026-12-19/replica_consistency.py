"""replica_consistency.py (english_analysis_2026-12-19), job 4 of 2026-12-20: how consistent the 5 replicas of one
document and model are. No network, no model calls, no reply text read.

  python -I replica_consistency.py --join out/<join folder>/join_flaw_rows.csv [--out NAME] [--unseal UNSEAL]

* Input: a join.py output. Seal: every reply must be open, or --unseal UNSEAL.
* Cell = (model, document). Only cells with all 5 replies answered are used (5 replies, 5 different replica numbers);
  more than 5 replies in a cell -> STOP. Cells counted against docs in the answer key x 3 models.
* Flaw-by-model cell: how many of the 5 replies found the flaw (L2): 0 of 5, 1-4 of 5, 5 of 5. Shown per model
  (all slots), per slot (all models), and per model x slot (csv).
* Spread (input for the power simulation): SD (n-1) of flaws found per reply over the 5 replies of a cell, averaged
  per model; also the pooled SD = sqrt(mean within-cell variance) and the mean found per reply.
* Writes out/<NAME>/ (new folder): consistency_counts.csv, within_cell_sd.csv, cells.csv, hashes.csv.
"""
import argparse, math, statistics, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from hit_rates import MODELS3, read_join
from seal import CHECK10_FILE, Seal

OUT_ROOT = C.HERE / "out"
SLOTS = ("S1", "S2", "S3", "S4")
N_REP = 5


def short(m):
    return m.split("/")[-1].split(":")[0]


def cat(k):
    return "0of5" if k == 0 else "5of5" if k == N_REP else "1to4of5"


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
    key = C.load_key(ins)
    docs = sorted({f["doc"] for f in key.values()})
    cells = {}                                                   # (model, doc) -> reply -> rows
    for r in rows:
        cells.setdefault((r["model"], r["doc"]), {}).setdefault(r["reply"], []).append(r)
    complete, cell_rows = {}, []
    for (m, d), reps in sorted(cells.items()):
        if len(reps) > N_REP:
            raise C.Stop(f"STOP: a (model, document) cell has {len(reps)} replies, more than {N_REP}")
        nums = {rs[0]["replica"] for rs in reps.values()}
        ok = len(reps) == N_REP and len(nums) == N_REP
        found = [sum(r["L2"] == "True" for r in rs) for _, rs in sorted(reps.items(), key=lambda kv: kv[1][0]["replica"])]
        sd = statistics.stdev(found) if ok else None
        cell_rows.append([short(m), d, len(reps), ok, " ".join(map(str, found)), "" if sd is None else round(sd, 3)])
        if ok:
            complete[(m, d)] = (reps, found)
    n_cells = len(docs) * len(MODELS3)
    per_model_cells = {m: sum(1 for (mm, _) in complete if mm == m) for m in MODELS3}

    counts = {}                                                  # (model, slot) -> {cat: n}
    for (m, d), (reps, _) in complete.items():
        per_flaw = {}
        for rs in reps.values():
            for r in rs:
                pf = per_flaw.setdefault(r["flaw_id"], [r["slot"], 0, 0])
                pf[1] += r["L2"] == "True"; pf[2] += 1
        for fid, (slot, k, n) in per_flaw.items():
            if n != N_REP:
                raise C.Stop(f"STOP: flaw {fid} has {n} rows in a complete cell, expected {N_REP}")
            c = counts.setdefault((m, slot), {}); c[cat(k)] = c.get(cat(k), 0) + 1
    CATS = ("0of5", "1to4of5", "5of5")

    def tally(ms, slots):
        t = [sum(counts.get((m, s), {}).get(c, 0) for m in ms for s in slots) for c in CATS]
        return t + [sum(t)]
    count_rows = []
    for m in MODELS3:
        count_rows.append(["model", short(m), "all", *tally((m,), SLOTS)])
    count_rows.append(["model", "all_3_models", "all", *tally(MODELS3, SLOTS)])
    for s in SLOTS:
        count_rows.append(["slot", "all_3_models", s, *tally(MODELS3, (s,))])
    for m in MODELS3:
        for s in SLOTS:
            count_rows.append(["model_x_slot", short(m), s, *tally((m,), (s,))])

    sd_rows = []
    r3 = lambda x: round(x, 3) if x is not None else ""
    for name, ms in [(short(m), (m,)) for m in MODELS3] + [("all_3_models", MODELS3)]:
        fs = [found for (m, _), (_, found) in complete.items() if m in ms]
        sds = [statistics.stdev(f) for f in fs]; vs = [statistics.variance(f) for f in fs]
        sd_rows.append([name, len(fs), r3(statistics.mean([x for f in fs for x in f])) if fs else "",
                        r3(statistics.mean(sds)) if fs else "", r3(math.sqrt(statistics.mean(vs))) if fs else ""])

    C.say(f"[join] {join_path.name}: {len(replies)} replies | cells (model x doc) {n_cells} = {len(docs)} docs x 3 models | "
          f"with any reply {len(cells)} | all 5 answered {len(complete)} | "
          + ", ".join(f"{short(m)} {per_model_cells[m]}" for m in MODELS3))
    C.say(f"\nflaw-by-model cells by replies that found the flaw (L2), complete cells only")
    C.say(f"{'by':<6} {'scope':<28} {'slot':<4} {'0 of 5':>7} {'1-4 of 5':>9} {'5 of 5':>7} {'total':>6}")
    for r in count_rows:
        if r[0] != "model_x_slot":
            C.say(f"{r[0]:<6} {r[1]:<28} {r[2]:<4} {r[3]:>7} {r[4]:>9} {r[5]:>7} {r[6]:>6}")
    C.say(f"\nwithin-cell spread of flaws found per reply (complete cells)")
    C.say(f"{'scope':<28} {'cells':>6} {'mean found':>11} {'mean SD':>8} {'pooled SD':>10}")
    for r in sd_rows:
        C.say(f"{r[0]:<28} {r[1]:>6} {r[2]!s:>11} {r[3]!s:>8} {r[4]!s:>10}")
    out = C.new_out_dir(Path(out_root) / (a.out or f"replica_consistency_{join_path.parent.name}"))
    C.write_csv(out / "consistency_counts.csv", ["by", "scope", "slot", "cells_0_of_5", "cells_1_to_4_of_5", "cells_5_of_5",
                                                 "cells_total"], count_rows)
    C.write_csv(out / "within_cell_sd.csv", ["scope", "complete_cells", "mean_found_per_reply", "mean_within_cell_sd",
                                             "pooled_sd_sqrt_mean_var"], sd_rows)
    C.write_csv(out / "cells.csv", ["model", "doc", "n_replies", "complete", "found_per_reply_by_replica", "sd"], cell_rows)
    C.write_hashes(out, [("INPUT " + join_path.name, C.sha_file(join_path), join_path.stat().st_size)])
    C.say(f"[saved] {out.name}/consistency_counts.csv, within_cell_sd.csv, cells.csv, hashes.csv")
    return dict(out=out, count_rows=count_rows, sd_rows=sd_rows, cell_rows=cell_rows, n_cells=n_cells,
                n_complete=len(complete), n_any=len(cells))


if __name__ == "__main__":
    run(None)
