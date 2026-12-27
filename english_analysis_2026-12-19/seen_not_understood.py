"""seen_not_understood.py (english_analysis_2026-12-19), job 1 of 2026-12-20: flaws the judge saw (L1 TRUE) but did
not count as understood (L2 FALSE). No network, no model calls, no reply text read.

  python -I seen_not_understood.py --join out/<join folder>/join_flaw_rows.csv [--out NAME] [--unseal UNSEAL]

* Input: a join.py output (one row per flaw per answered reply). Seal: every reply in it must be open, or --unseal UNSEAL.
* Table A, per scope (each model, all 3 models pooled) and slot (S1-S4, all): flaw rows n, L1 TRUE, L1 TRUE and L2
  FALSE ("seen only"), L2 TRUE, and the share of L1 TRUE that are L2 TRUE. Every row must have L2 TRUE -> L1 TRUE.
* Table B: the flaws no model found (named; default 05-C1, 19-L1, 25-C1, 28-C1) then the other LOW flaws (pooled
  3-model L2 rate below 30%, the hit_rates.py rule): L1 TRUE count out of n per model and pooled, plus pooled L2.
  A named flaw that is not 0 found in the join is reported on screen, not dropped.
* Writes out/<NAME>/ (new folder): seen_not_understood_by_slot.csv, low_flaws_L1.csv, hashes.csv.
"""
import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from hit_rates import LOW, MODELS3, read_join
from seal import CHECK10_FILE, Seal

OUT_ROOT = C.HERE / "out"
NAMED_ZERO = ("05-C1", "19-L1", "25-C1", "28-C1")
SLOTS = ("S1", "S2", "S3", "S4")


def short(m):
    return m.split("/")[-1].split(":")[0]


def check_rows(rows, key):
    other = sorted({r["model"] for r in rows} - set(MODELS3))
    if other:
        raise C.Stop(f"STOP: unknown study model(s) in the join file: {other}")
    if {r["flaw_id"] for r in rows} - set(key):
        raise C.Stop("STOP: flaw ids in the join file are not in the answer key")
    for r in rows:
        if r["L1"] not in ("True", "False"):
            raise C.Stop(f"STOP: L1 value {r['L1']!r} in the join file is not True/False")
        if r["L2"] == "True" and r["L1"] != "True":
            raise C.Stop(f"STOP: a row has L2 TRUE but L1 FALSE ({r['flaw_id']})")


def run(argv, ins=None, check10_file=CHECK10_FILE, out_root=OUT_ROOT, named_zero=NAMED_ZERO):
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
    key = C.load_key(ins)
    check_rows(rows, key)
    T = lambda v: v == "True"
    scopes = [(short(m), (m,)) for m in MODELS3] + [("all_3_models", MODELS3)]

    a_rows = []
    for name, ms in scopes:
        for slot in SLOTS + ("all",):
            rs = [r for r in rows if r["model"] in ms and (slot == "all" or r["slot"] == slot)]
            l1 = sum(T(r["L1"]) for r in rs); l2 = sum(T(r["L2"]) for r in rs)
            a_rows.append([name, slot, len(rs), l1, l1 - l2, l2, C.fmt_pct(l2, l1)])

    cnt = {}                                                     # (flaw, model) -> [L1, L2, n]
    for r in rows:
        c = cnt.setdefault((r["flaw_id"], r["model"]), [0, 0, 0])
        c[0] += T(r["L1"]); c[1] += T(r["L2"]); c[2] += 1
    pool = lambda fid, i: sum(cnt.get((fid, m), [0, 0, 0])[i] for m in MODELS3)
    low = [f for f in sorted(key, key=lambda f: (key[f]["doc"], key[f]["slot"], f))
           if pool(f, 2) and 100 * pool(f, 1) / pool(f, 2) < LOW]
    zero = [f for f in low if pool(f, 1) == 0]
    if set(zero) != set(named_zero):
        C.say(f"[check] flaws with 0 found in the join differ from the named list: join {sorted(zero)} | named {sorted(named_zero)}")
    order = list(named_zero) + [f for f in low if f not in named_zero]
    b_rows = []
    for fid in order:
        row = [fid, key[fid]["slot"] if fid in key else "", "named: no model found" if fid in named_zero else "other LOW"]
        for m in MODELS3:
            c = cnt.get((fid, m), [0, 0, 0]); row += [c[0], c[2]]
        row += [pool(fid, 0), pool(fid, 2), pool(fid, 1)]
        b_rows.append(row)

    C.say(f"[join] {join_path.name}: {len(replies)} replies, {len(rows)} flaw rows")
    C.say(f"\nA. seen (L1) but not understood (L2)\n{'scope':<28} {'slot':<4} {'n':>5} {'L1':>5} {'L1notL2':>8} {'L2':>5} {'L2/L1%':>7}")
    for r in a_rows:
        C.say(f"{r[0]:<28} {r[1]:<4} {r[2]:>5} {r[3]:>5} {r[4]:>8} {r[5]:>5} {r[6]:>7}")
    C.say(f"\nB. L1 TRUE / n for the named and other LOW flaws ({len(low)} LOW in the join)")
    C.say(f"{'flaw':<8} {'slot':<4} {'group':<22} " + " ".join(f"{short(m)[:10]:>10}" for m in MODELS3) + f" {'pooled L1':>10} {'pooled L2':>10}")
    for r in b_rows:
        per = " ".join(f"{f'{r[3 + 2 * i]}/{r[4 + 2 * i]}':>10}" for i in range(3))
        C.say(f"{r[0]:<8} {r[1]:<4} {r[2]:<22} {per} {f'{r[9]}/{r[10]}':>10} {f'{r[11]}/{r[10]}':>10}")
    out = C.new_out_dir(Path(out_root) / (a.out or f"seen_not_understood_{join_path.parent.name}"))
    C.write_csv(out / "seen_not_understood_by_slot.csv", ["scope", "slot", "n_rows", "L1_true", "L1_true_L2_false", "L2_true",
                                                          "pct_L2_of_L1"], a_rows)
    hb = ["flaw_id", "slot", "group"]
    for m in MODELS3:
        hb += [f"{short(m)}_L1_true", f"{short(m)}_n"]
    C.write_csv(out / "low_flaws_L1.csv", hb + ["pooled3_L1_true", "pooled3_n", "pooled3_L2_true"], b_rows)
    C.write_hashes(out, [("INPUT " + join_path.name, C.sha_file(join_path), join_path.stat().st_size)])
    C.say(f"[saved] {out.name}/seen_not_understood_by_slot.csv, low_flaws_L1.csv, hashes.csv")
    return dict(out=out, a_rows=a_rows, b_rows=b_rows, low=low, zero=zero)


if __name__ == "__main__":
    run(None)
