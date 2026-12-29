"""score_glm54.py (2026-12-28, PILOT): GLM 5.4's own score out of 20, over its 120 replies. Needs no judge and opens no judge answer.

  python -I -B -X utf8 score_glm54.py            prints, saves nothing

The figures come from paid_round_2026-12-22/scores_round.py (hash-pinned, unchanged), as for the other models: SD = sample SD (n - 1).
All 120 replies are usable, so none is left out. The totals are also added up again straight from the raw replies, as a second count.
"""
import hashlib, importlib.util, json, statistics as st, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CODE, CODE_SHA = ROOT / "paid_round_2026-12-22" / "scores_round.py", "80a773cb0bea5229cbb1680f2e19ebaf2d2ed3c072c7b2ec52aaf214ea5e60ab"
MODEL = "zai-glm-5-4"
if hashlib.sha256(CODE.read_bytes()).hexdigest() != CODE_SHA:
    raise SystemExit("STOP: scores_round.py hash differs from the pinned value")
_s = importlib.util.spec_from_file_location("scores_round_readonly", CODE)
S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
S.MODELS = {MODEL: "GLM 5.4"}


def figures(parsed, raw_dir):
    rows = S.load(parsed)
    S.check(rows)
    f = S.model_figures(rows, MODEL)
    again = []
    for p in sorted(Path(raw_dir).iterdir()):
        c = json.loads(p.read_bytes())["choices"][0]["message"]["content"]
        t = c if isinstance(c, str) else "".join(x["text"] for x in c if x.get("type") == "text")
        again.append(sum(v for k, v in json.loads(t).items() if k != "flaw_description"))
    if sorted(again) != sorted(r["total"] for r in rows) or abs(st.stdev(again) - f["sd"]) > 1e-9:
        raise SystemExit("STOP: the second count from the raw replies differs")
    return f, again


if __name__ == "__main__":
    f, again = figures((HERE / "parsed" / "parsed_round.jsonl").read_bytes(), ROOT / "glm54_mistral_run_2026-12-28" / "raw" / MODEL)
    print(f"GLM 5.4, {f['n']} replies, score out of 20 (strict JSON format off)\nMean {f['mean']:.2f} | SD {f['sd']:.2f} | lowest {f['low']} | "
          f"highest {f['high']} | median {st.median(again):g} | scored 20: {f['n20']} | average gap within a document {f['gap']:.2f}")
    print("Average of each part (out of 4): " + " | ".join(f"{p} {v:.2f}" for p, v in zip(S.PARTS, f["parts"])))
    print("Second count from the raw replies: same")
