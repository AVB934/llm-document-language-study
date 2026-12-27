"""scores_round.py (2026-12-26): score figures of the paid English PILOT round. Offline, read-only: prints, saves nothing.

  python -I -X utf8 scores_round.py

Reads one file: parsed/parsed_round.jsonl (hash-pinned; it holds no blind codes). From each line it keeps only the
model, document, reply number, parse status, five part scores and total. The code key is never opened.
Prints group figures only. SD = sample SD (n - 1) over a model's 120 totals.
"""
import hashlib, json, sys
from pathlib import Path
from statistics import mean, stdev

PARSED = Path(__file__).resolve().parent / "parsed" / "parsed_round.jsonl"
PARSED_SHA = "53cacbe6df5aa1f352e992df3320e29c0cde9fdc1fdcb03a2f51e71153069473"
MODELS = {"google/gemini-3.8-flash": "Gemini 3.8 Flash", "google/gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
          "mistral-5-nano": "Mistral 5 Nano", "qwen/qwen4-35b-a3b": "Qwen4-35B-A3B"}
PARTS = ("Company and products", "Target market and customers", "Competition", "Strategy and growth plans", "Financial summary")
DOCS = [f"DOC-{i:02d}" for i in range(1, 25)]
REPLIES = 5


def load(raw):
    keep = ("model", "doc", "replica", "parse_status", "scores", "total")
    return [{k: r[k] for k in keep} for r in map(json.loads, raw.decode("utf-8").splitlines())]


def check(rows):
    """Every model x document x reply number exactly once, all parsed, total = sum of the five parts."""
    want = {(m, d, n) for m in MODELS for d in DOCS for n in range(1, REPLIES + 1)}
    got = [(r["model"], r["doc"], r["replica"]) for r in rows]
    if len(got) != len(want) or set(got) != want:
        raise SystemExit("STOP: not exactly 4 models x 24 documents x 5 replies")
    for r in rows:
        s = r["scores"]
        if (r["parse_status"] != "ok" or set(s) != set(PARTS) or any(type(v) is not int or not 0 <= v <= 4 for v in s.values())
                or type(r["total"]) is not int or r["total"] != sum(s.values())):
            raise SystemExit("STOP: a reply is not parsed ok, has a part score outside 0-4, or its total is not the sum")


def model_figures(rows, m):
    mine = [r for r in rows if r["model"] == m]
    t = [r["total"] for r in mine]
    gaps = []
    for d in DOCS:
        x = [r["total"] for r in mine if r["doc"] == d]
        gaps.append(max(x) - min(x))
    return dict(n=len(t), mean=mean(t), low=min(t), high=max(t), sd=stdev(t), n20=t.count(20), gap=mean(gaps),
                parts=[mean(r["scores"][p] for r in mine) for p in PARTS])


def doc_figures(rows, d):
    """The four model averages for one document (5 replies each), then the lowest and highest of those four."""
    a = [mean(r["total"] for r in rows if r["model"] == m and r["doc"] == d) for m in MODELS]
    return a + [min(a), max(a)]


def report(rows):
    check(rows)
    out = ["1. PER MODEL (total out of 20)",
           f"{'Model':<23}{'Replies':>8}{'Average':>9}{'Lowest':>8}{'Highest':>9}{'SD':>7}{'Scored 20':>11}{'Avg gap':>9}"]
    figs = {m: model_figures(rows, m) for m in MODELS}
    for m, name in MODELS.items():
        f = figs[m]
        out.append(f"{name:<23}{f['n']:>8}{f['mean']:>9.2f}{f['low']:>8}{f['high']:>9}{f['sd']:>7.2f}{f['n20']:>11}{f['gap']:>9.2f}")
    out += ["Avg gap = highest minus lowest of the 5 replies on a document, averaged over the 24 documents.", "",
            "   Average of each part (out of 4)", f"{'Part':<29}" + "".join(f"{n:>23}" for n in MODELS.values())]
    for i, p in enumerate(PARTS):
        out.append(f"{p:<29}" + "".join(f"{figs[m]['parts'][i]:>23.2f}" for m in MODELS))
    out += ["", "2. PER DOCUMENT (average of 5 replies; lowest and highest are of the four model averages)",
            f"{'Doc':<8}" + "".join(f"{n:>23}" for n in MODELS.values()) + f"{'Lowest':>9}{'Highest':>9}"]
    for d in DOCS:
        v = doc_figures(rows, d)
        out.append(f"{d:<8}" + "".join(f"{x:>23.2f}" for x in v[:4]) + f"{v[4]:>9.2f}{v[5]:>9.2f}")
    return "\n".join(out)


def main():
    raw = PARSED.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARSED_SHA:
        raise SystemExit("STOP: parsed_round.jsonl hash differs from the pinned value")
    print(report(load(raw)))


if __name__ == "__main__":
    sys.exit(main())
