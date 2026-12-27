"""score_vs_found.py (english_analysis_2026-12-19), job 2 of 2026-12-20: does the score a model gives track the flaws
it finds? No network, no model calls, no reply text read.

  python -I score_vs_found.py --join out/<join folder>/join_flaw_rows.csv [--out NAME] [--unseal UNSEAL]

* Input: a join.py output. Seal: every reply in it must be open, or --unseal UNSEAL.
* Per reply: found = L2 TRUE flaws (0-4); score = score_20 (parsed `total`, the same on all 4 rows, else STOP).
* Per scope (each model, all 3 pooled): n, Spearman rho (average ranks for ties; blank if either side is constant),
  mean score for found 0-1, 2, 3-4 with n for each, and how many replies have total_differs TRUE.
* Writes out/<NAME>/ (new folder): score_vs_found.csv, hashes.csv.
"""
import argparse, math, statistics, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from hit_rates import MODELS3, read_join
from seal import CHECK10_FILE, Seal

OUT_ROOT = C.HERE / "out"
BINS = (("0-1", (0, 1)), ("2", (2,)), ("3-4", (3, 4)))


def short(m):
    return m.split("/")[-1].split(":")[0]


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i]); r = [0.0] * len(xs); i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    if len(x) < 2:
        return float("nan")
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = sum((a - mx) ** 2 for a in rx); syy = sum((b - my) ** 2 for b in ry)
    return sxy / math.sqrt(sxx * syy) if sxx and syy else float("nan")


def per_reply(rows):
    per = {}
    for r in rows:
        per.setdefault(r["reply"], []).append(r)
    out = {}
    for cid, rs in per.items():
        if len({r["score_20"] for r in rs}) != 1:
            raise C.Stop("STOP: a reply has different score_20 values on its flaw rows")
        try:
            score = float(rs[0]["score_20"])
        except ValueError:
            raise C.Stop(f"STOP: score_20 value {rs[0]['score_20']!r} is not a number")
        out[cid] = (rs[0]["model"], sum(r["L2"] == "True" for r in rs), score, rs[0]["total_differs"] == "True")
    return out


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
    stats = per_reply(rows)
    scopes = [(short(m), (m,)) for m in MODELS3] + [("all_3_models", MODELS3)]
    mean = lambda xs: round(statistics.mean(xs), 2) if xs else ""
    out_rows = []
    for name, ms in scopes:
        s = [v for v in stats.values() if v[0] in ms]
        f, sc = [v[1] for v in s], [v[2] for v in s]
        rho = spearman(f, sc)
        row = [name, len(s), "" if math.isnan(rho) else round(rho, 3), mean(f), mean(sc)]
        for _, ks in BINS:
            b = [v[2] for v in s if v[1] in ks]; row += [len(b), mean(b)]
        row.append(sum(v[3] for v in s))
        out_rows.append(row)
    C.say(f"[join] {join_path.name}: {len(stats)} replies")
    C.say(f"{'scope':<28} {'n':>4} {'rho':>7} {'found':>6} {'score':>6} | {'0-1: n':>6} {'mean':>6} | {'2: n':>5} {'mean':>6} | {'3-4: n':>6} {'mean':>6} | {'differs':>7}")
    for r in out_rows:
        C.say(f"{r[0]:<28} {r[1]:>4} {r[2]!s:>7} {r[3]!s:>6} {r[4]!s:>6} | {r[5]:>6} {r[6]!s:>6} | {r[7]:>5} {r[8]!s:>6} | {r[9]:>6} {r[10]!s:>6} | {r[11]:>7}")
    out = C.new_out_dir(Path(out_root) / (a.out or f"score_vs_found_{join_path.parent.name}"))
    C.write_csv(out / "score_vs_found.csv", ["scope", "n_replies", "spearman_rho", "mean_found", "mean_score_20",
                                             "n_found_0_1", "mean_score_found_0_1", "n_found_2", "mean_score_found_2",
                                             "n_found_3_4", "mean_score_found_3_4", "n_total_differs"], out_rows)
    C.write_hashes(out, [("INPUT " + join_path.name, C.sha_file(join_path), join_path.stat().st_size)])
    C.say(f"[saved] {out.name}/score_vs_found.csv, hashes.csv")
    return dict(out=out, rows=out_rows)


if __name__ == "__main__":
    run(None)
