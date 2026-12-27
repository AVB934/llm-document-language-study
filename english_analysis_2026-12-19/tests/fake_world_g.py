"""Fake world for the 2026-12-20 tests (test_g1..test_g4). Fake data only: no real reply, no judge answer, no --unseal.

20 open practice replies (the seal needs exactly 20), real study model names, fake documents D1 / D2:
  D1 x Gemini 1-5, D1 x Nemotron 1-5, D2 x Muse 1-5  (complete cells)
  D2 x Gemini 1-4, D2 x Nemotron 1                    (incomplete cells); D1 x Muse has no reply
plus one sealed test reply D2|G|5.
"""
import csv, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common as C        # noqa: E402
import hit_rates as H     # noqa: E402
import join as J          # noqa: E402

G, M, N = H.GEMINI, H.MUSE, H.NEMOTRON
TAG = {G: "G", M: "M", N: "N"}
DOCS = {"D1": ["D1-a", "D1-b", "D1-c", "D1-d"], "D2": ["D2-a", "D2-b", "D2-c", "D2-d"]}
PRACTICE = ([("D1", G, i) for i in range(1, 6)] + [("D1", N, i) for i in range(1, 6)] + [("D2", M, i) for i in range(1, 6)]
            + [("D2", G, i) for i in range(1, 5)] + [("D2", N, 1)])
SEALED = [("D2", G, 5)]


def cid(doc, model, rep):
    return f"{doc}|{TAG[model]}|{rep}"


def make_world(tmp, n_problems=None):
    """n_problems: call_id -> n (default 4). Returns Inputs."""
    tmp = Path(tmp); tmp.mkdir(parents=True, exist_ok=True)
    n_problems = n_problems or {}
    with open(tmp / "judge_inputs.jsonl", "w", encoding="utf-8") as fh:
        for d, ids in DOCS.items():
            for f in ids:
                fh.write(json.dumps({"doc": d, "flaw_id": f}) + "\n")
    key = [{"id": f, "doc": d, "slot": f"S{i}", "type": "t"} for d, ids in DOCS.items() for i, f in enumerate(ids, 1)]
    (tmp / "answer_key.json").write_text(json.dumps(key), encoding="utf-8")
    allr = PRACTICE + SEALED
    with open(tmp / "parsed.jsonl", "w", encoding="utf-8") as fh:
        for d, m, rep in allr:
            c = cid(d, m, rep); n = n_problems.get(c, 4)
            fh.write(json.dumps({"call_id": c, "doc": d, "model": m, "replica": rep, "parse_status": "ok", "total": 15,
                                 "total_differs": False, "n_problems": n}) + "\n")
    with open(tmp / "code_key.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["reply_code", "call_id", "set"])
        for i, (d, m, rep) in enumerate(allr):
            w.writerow([f"R-F{i:03d}", cid(d, m, rep), "practice" if (d, m, rep) in PRACTICE else "test"])
    with open(tmp / "sample_ids.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["call_id", "set"])
        for d, m, rep in allr:
            w.writerow([cid(d, m, rep), "practice" if (d, m, rep) in PRACTICE else "test"])
    return C.Inputs(tmp / "judge_inputs.jsonl", tmp / "code_key.csv", tmp / "none_validator.py", tmp / "parsed.jsonl",
                    tmp / "answer_key.json", tmp / "sample_ids.csv")


def join_rows(spec):
    """spec: list of (doc, model, rep, levels[4], score[, total_differs]); level 0-3 -> L1/L2/L3."""
    rows = []
    for s in spec:
        d, m, rep, lv, score = s[:5]; differs = s[5] if len(s) > 5 else False
        for i, (fid, v) in enumerate(zip(DOCS[d], lv)):
            rows.append([cid(d, m, rep), m, d, rep, fid, f"S{i + 1}", C.LABELS[i], v >= 1, v >= 2, v >= 3, v, (i + 1) if v else 0,
                         score, differs])
    return rows


def write_join(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(J.JOIN_HEADER); w.writerows(rows)
    return path
