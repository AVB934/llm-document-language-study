"""hit_rates.py (english_analysis_2026-12-19), job (c): per flaw, how often English finds it at L2. No network, no model calls.

  python -I hit_rates.py --join out/<join folder>/join_flaw_rows.csv [--out NAME] [--unseal UNSEAL]

* Input: a join.py output (one row per flaw per answered reply; failed / invalid replies are already left out).
* Seal: every reply in the join file must be open (or --unseal UNSEAL), else STOP before any rate is computed.
* found = L2 TRUE. For each of the 96 flaws in the answer key, found / n and percent:
    pooled_3  = all 3 study models (normally n = 15)
    pooled_2  = Gemini + Nemotron only (normally n = 10); Muse is kept as a record only
    one column group per model (normally n = 5)
  n is shown beside every rate. Flag (on pooled_3 and pooled_2 only): LOW if below 30%, HIGH if above 80%
  (exactly 30% or 80% is not flagged); "no data" when n = 0.
* Writes out/<NAME>/ (new folder): hit_rates.csv, hashes.csv.
"""
import argparse, csv, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from seal import CHECK10_FILE, Seal

OUT_ROOT = C.HERE / "out"
GEMINI, MUSE, NEMOTRON = "gemini-3.5-flash-lite", "meta/muse-ember-1.1:free", "nvidia/nemotron-3-ultra-550b-a55b:free"
MODELS3 = (GEMINI, MUSE, NEMOTRON)
MODELS2 = (GEMINI, NEMOTRON)
LOW, HIGH = 30.0, 80.0


def flag(k, n):
    if not n:
        return "no data"
    p = 100 * k / n
    return "LOW" if p < LOW else "HIGH" if p > HIGH else ""


def read_join(path, seal):
    path = Path(path)
    if not path.is_file():
        raise C.Stop(f"STOP: join file {path} not found")
    with open(path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    replies = list(dict.fromkeys(r["reply"] for r in rows))
    seal.require(replies)                                   # before anything is counted
    per = {}
    for r in rows:
        per.setdefault(r["reply"], []).append(r)
    bad = [c for c, rs in per.items() if len(rs) != 4 or len({r["model"] for r in rs}) != 1]
    if bad:
        raise C.Stop(f"STOP: {len(bad)} replies in the join file do not have exactly 4 flaw rows from one model")
    for r in rows:
        if r["L2"] not in ("True", "False"):
            raise C.Stop(f"STOP: L2 value {r['L2']!r} in the join file is not True/False")
    return rows, replies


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
    key = C.load_key(ins)
    flaws = sorted(key.values(), key=lambda f: (f["doc"], f["slot"], f["id"]))
    unknown = {r["flaw_id"] for r in rows} - set(key)
    if unknown:
        raise C.Stop(f"STOP: {len(unknown)} flaw ids in the join file are not in the answer key")
    cnt = {}                                                # (flaw, model) -> [found, n]
    for r in rows:
        c = cnt.setdefault((r["flaw_id"], r["model"]), [0, 0])
        c[0] += r["L2"] == "True"; c[1] += 1
    out_rows, flags = [], {"pooled_3": {}, "pooled_2": {}}
    for f in flaws:
        g = lambda ms: [sum(cnt.get((f["id"], m), [0, 0])[i] for m in ms) for i in (0, 1)]
        k3, n3 = g(models3); k2, n2 = g(models2)
        f3, f2 = flag(k3, n3), flag(k2, n2)
        flags["pooled_3"][f3] = flags["pooled_3"].get(f3, 0) + 1
        flags["pooled_2"][f2] = flags["pooled_2"].get(f2, 0) + 1
        row = [f["id"], f["doc"], f["slot"], k3, n3, C.fmt_pct(k3, n3), f3, k2, n2, C.fmt_pct(k2, n2), f2]
        for m in models3:
            k, n = cnt.get((f["id"], m), [0, 0]); row += [k, n, C.fmt_pct(k, n)]
        out_rows.append(row)
    short = lambda m: m.split("/")[-1].split(":")[0]
    header = ["flaw_id", "doc", "slot", "pooled3_found", "pooled3_n", "pooled3_pct", "pooled3_flag",
              "pooled2_found", "pooled2_n", "pooled2_pct", "pooled2_flag"]
    for m in models3:
        header += [f"{short(m)}_found", f"{short(m)}_n", f"{short(m)}_pct"]
    C.say(f"[join] {join_path.name}: {len(replies)} replies, {len(rows)} flaw rows | flaws in key {len(flaws)}")
    for pool, d in flags.items():
        C.say(f"[flags] {pool}: LOW {d.get('LOW', 0)} | HIGH {d.get('HIGH', 0)} | in range {d.get('', 0)} | no data {d.get('no data', 0)}")
    out = C.new_out_dir(Path(out_root) / (a.out or f"hit_rates_{join_path.parent.name}"))
    C.write_csv(out / "hit_rates.csv", header, out_rows)
    C.write_hashes(out, [("INPUT " + join_path.name, C.sha_file(join_path), join_path.stat().st_size)])
    C.say(f"[saved] {out.name}/hit_rates.csv, hashes.csv")
    return dict(out=out, rows=out_rows, header=header, flags=flags)


if __name__ == "__main__":
    run(None)
