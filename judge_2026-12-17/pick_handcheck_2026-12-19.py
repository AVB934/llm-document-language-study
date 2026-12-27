"""Pick 10 test replies (4/3/3 per study model) for a hand check of the judge, seed 20261216.
Reads: ../judge_2026-12-16/sample_ids.csv (test call_ids), judge_pilot_run1/calls.jsonl (status field only),
../judge_2026-12-16/handmark_code_key_2026-12-16.csv (columns reply_code and call_id only).
Prints only the 10 reply codes (sorted) and the per-model counts (as 4/3/3, without model names).
Writes the full pick (code + call_id) to handcheck_pick_2026-12-19.csv for the record; not printed.
Procedure: models sorted by name; rng = random.Random(20261216); the model that gets 4 = rng.choice(models);
then for each model in sorted order, rng.sample(sorted answered test call_ids of that model, k)."""
import csv, json, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261216
test = [r["call_id"] for r in csv.DictReader(open(HERE / "../judge_2026-12-16/sample_ids.csv", encoding="utf-8")) if r["set"] == "test"]
status = {}
for ln in open(HERE / "judge_pilot_run1/calls.jsonl", encoding="utf-8"):
    if ln.strip():
        r = json.loads(ln)
        status[r["code"]] = r["status"]          # later record wins; only the status field is used
with open(HERE / "../judge_2026-12-16/handmark_code_key_2026-12-16.csv", encoding="utf-8") as fh:
    key = {row["call_id"]: row["reply_code"] for row in csv.DictReader(fh)}   # only these two columns used

answered = [c for c in test if status.get(c) in ("ok", "invalid_json")]
by_model = {}
for c in sorted(answered):
    by_model.setdefault(c.split("|")[1], []).append(c)
models = sorted(by_model)
assert len(models) == 3, models
rng = random.Random(SEED)
four = rng.choice(models)
pick = []
for m in models:
    pick += rng.sample(by_model[m], 4 if m == four else 3)
assert len(pick) == 10 and all(c in key for c in pick)

with open(HERE / "handcheck_pick_2026-12-19.csv", "x", encoding="utf-8", newline="\n") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["reply_code", "call_id"])
    for c in pick:
        w.writerow([key[c], c])
print("10 reply codes:", ", ".join(sorted(key[c] for c in pick)))
print("per-model counts:", "/".join(str(n) for n in sorted((4 if m == four else 3 for m in models), reverse=True)))
