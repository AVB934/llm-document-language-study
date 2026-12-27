"""parse_intellect_pilot.py (built 2026-12-20): offline check of the intellect pilot replies. No network, no key.

  python -I -B parse_intellect_pilot.py

Reads calls.jsonl in this folder (read only) and parses every "ok" reply with the dated parser
../parser_fix_2026-12-16/parse_reply_2026-12-16.py (hash 0f6a2a87 pinned; loaded read only, unchanged).
Each of the 120 planned calls (DOC-01..DOC-24 x replicas 1..5) gets ONE outcome:
  ok            logged ok, finish reason "stop", parser status "ok"
  cut_off       logged ok but finish reason is not "stop" (counted as FAILED; never re-sent automatically)
  parse_fail    logged ok, finish "stop", but the parser status is not "ok" (counted as FAILED)
  failed / empty / provider_mismatch / rate_limited_stop   the runner's last log status for that call (FAILED)
  left          no log line for that call (not sent yet, or the run stopped)
Flags (not failures): total_differs (stated total is not the sum of the 5 scores), no_problems (0 problems).
Writes parsed_intellect_pilot.jsonl (one line per "ok"-logged reply, the layout of parsed_pilot_2026-12-16.jsonl
plus finish_reason and outcome) and parse_report.txt (counts + a document x replica table). Refuses to overwrite
either file. Prints counts only, never reply text.
"""
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PARSER = HERE.parent / "parser_fix_2026-12-16" / "parse_reply_2026-12-16.py"
PARSER_SHA = "0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74"
MODEL = "prime-intellect/intellect-4:free"
DOCS = [f"DOC-{i:02d}" for i in range(1, 25)]
REPLICAS = 5
FAILED = ("cut_off", "parse_fail", "failed", "empty", "provider_mismatch", "rate_limited_stop")
SHORT = {"ok": "ok", "cut_off": "CUT", "parse_fail": "PARSE", "failed": "FAIL", "empty": "EMPTY",
         "provider_mismatch": "PROV", "rate_limited_stop": "429", "left": "-"}


def load_parser():
    if hashlib.sha256(PARSER.read_bytes()).hexdigest() != PARSER_SHA:
        raise SystemExit("STOP: parse_reply_2026-12-16.py hash differs")
    spec = importlib.util.spec_from_file_location("parse_reply_2026_12_16", PARSER)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def main(folder=HERE):
    folder = Path(folder)
    out_j, out_r = folder / "parsed_intellect_pilot.jsonl", folder / "parse_report.txt"
    for p in (out_j, out_r):
        if p.exists():
            raise SystemExit(f"REFUSED: {p.name} already exists; never overwritten")
    mod = load_parser()
    last, ok_rec, bad = {}, {}, 0
    for ln in (folder / "calls.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:
            bad += 1; continue
        if r.get("model_requested") != MODEL:
            continue
        if r.get("status") == "ok":
            ok_rec[r["key"]] = r                    # the runner never writes a second ok for one key
        last[r["key"]] = r
    outcome, recs, flags = {}, [], Counter()
    for d in DOCS:
        for rep in range(1, REPLICAS + 1):
            k = f"{d}|{MODEL}|{rep}"
            if k in ok_rec:
                r = ok_rec[k]
                p = mod.parse(r["reply"])
                if r.get("finish_reason") != "stop":
                    o = "cut_off"
                elif p["status"] != "ok":
                    o = "parse_fail"
                else:
                    o = "ok"
                if p.get("total_differs"):
                    flags["total_differs"] += 1
                if p.get("n_problems") == 0 and o == "ok":     # only on replies not already counted as failed
                    flags["no_problems"] += 1
                recs.append({"call_id": k, "doc": d, "model": MODEL, "replica": rep, "parse_status": p["status"],
                             "scores": p["scores"], "total": p["total"], "stated_total": p["stated_total"],
                             "total_differs": p["total_differs"], "n_problems": p["n_problems"],
                             "problems": p["problems"], "finish_reason": r.get("finish_reason"), "outcome": o})
            elif k in last:
                s = last[k].get("status")
                o = s if s in FAILED else "failed"
            else:
                o = "left"
            outcome[(d, rep)] = o
    c = Counter(outcome.values())
    n_failed = sum(c[x] for x in FAILED)
    lines = [f"parser {PARSER.name} sha256 {PARSER_SHA[:8]} | calls.jsonl unreadable lines {bad}",
             f"planned {len(outcome)} | ok {c['ok']} | FAILED {n_failed} | left {c['left']}",
             "failed by reason: " + ", ".join(f"{x} {c[x]}" for x in FAILED),
             f"flags (not failures): total_differs {flags['total_differs']}, no_problems {flags['no_problems']}",
             "", "doc     " + "  ".join(f"r{r:<5}" for r in range(1, REPLICAS + 1))]
    for d in DOCS:
        lines.append(f"{d}  " + "  ".join(f"{SHORT[outcome[(d, r)]]:<6}" for r in range(1, REPLICAS + 1)))
    with open(out_j, "w", encoding="utf-8", newline="\n") as fh:
        for rec in recs:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    out_r.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if n_failed == 0 and c["left"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
