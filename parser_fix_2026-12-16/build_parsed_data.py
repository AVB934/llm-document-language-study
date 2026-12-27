"""Build pilot5_results_2026-12-16/parsed_pilot_2026-12-16.jsonl from the read-only snapshot copy of calls.jsonl,
using ONLY parse_reply_2026-12-16.py (dated copy; not installed). Prints counts only, never reply text.
Then writes results_hashes_2026-12-16.csv = results_hashes.csv + one new line (the old file is not changed).
No network, no model calls."""
import csv, hashlib, importlib.util, json, os, stat, sys
from collections import Counter
from pathlib import Path

ROOT = Path(r"d:\Documents\UNI-Year 5\Research_Proj_Code")
SNAP = ROOT / "pilot5_results_2026-12-16"
OUT = SNAP / "parsed_pilot_2026-12-16.jsonl"
OLD_H, NEW_H = SNAP / "results_hashes.csv", SNAP / "results_hashes_2026-12-16.csv"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("fix", ROOT / "parser_fix_2026-12-16" / "parse_reply_2026-12-16.py")
fix = importlib.util.module_from_spec(spec); spec.loader.exec_module(fix)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

for p in (OUT, NEW_H):
    if p.exists(): sys.exit(f"STOP: {p.name} already exists")
calls_hash = sha(SNAP / "calls.jsonl")
listed = {r["copied_file"]: r["sha256"] for r in csv.DictReader(open(OLD_H, encoding="utf-8"))}
if listed["calls.jsonl"] != calls_hash: sys.exit("STOP: snapshot calls.jsonl does not match results_hashes.csv")

recs, stat_c, keys = [], Counter(), set()
for ln in open(SNAP / "calls.jsonl", encoding="utf-8"):
    r = json.loads(ln)
    p = fix.parse(r["reply"])
    stat_c[(r["model_requested"], p["status"])] += 1
    keys.add(r["key"])
    recs.append({"call_id": r["key"], "doc": r["doc"], "model": r["model_requested"], "replica": r["replica"],
                 "parse_status": p["status"], "scores": p["scores"], "total": p["total"],
                 "stated_total": p["stated_total"], "total_differs": p["total_differs"],
                 "n_problems": p["n_problems"], "problems": p["problems"]})
with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    for rec in recs: fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

# read back and check
back = [json.loads(l) for l in open(OUT, encoding="utf-8")]
ok = (len(back) == 360 == len(keys) and back == recs
      and all(len(b["problems"]) == b["n_problems"] for b in back)
      and all(b["total"] == sum(b["scores"].values()) for b in back if b["total"] is not None))
h, size = sha(OUT), OUT.stat().st_size

old_text = OLD_H.read_bytes().decode("utf-8")
NEW_H.write_bytes((old_text + ("" if old_text.endswith(("\n", "\r\n")) else "\r\n")).encode("utf-8"))
with open(NEW_H, "a", newline="", encoding="utf-8") as fh:
    csv.writer(fh).writerow(["parsed_pilot_2026-12-16.jsonl", h, size,
                             "built 2026-12-16 by parser_fix_2026-12-16/build_parsed_data.py with parse_reply_2026-12-16.py from the snapshot calls.jsonl"])
for p in (OUT, NEW_H): os.chmod(p, stat.S_IREAD)

print("records:", len(back), "| unique call ids:", len(keys), "| read-back checks:", "OK" if ok else "FAIL")
for (m, s), c in sorted(stat_c.items()): print(f"   {m:42} {s:12} {c}")
print("total_differs True:", sum(b["total_differs"] is True for b in back), "| total None:", sum(b["total"] is None for b in back))
print("problems kept:", sum(b["n_problems"] for b in back))
print(f"parsed_pilot_2026-12-16.jsonl  sha256 {h}  size {size}")
print(f"results_hashes_2026-12-16.csv  sha256 {sha(NEW_H)}  rows {sum(1 for _ in csv.DictReader(open(NEW_H, encoding='utf-8')))}")
print("old results_hashes.csv starts the new file unchanged:", NEW_H.read_bytes().startswith(OLD_H.read_bytes()))
if not ok: sys.exit("STOP: check failed")
