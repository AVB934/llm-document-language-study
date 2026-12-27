"""Check one judge reply against the required form. No network, no model calls.

Checks:
  1. the whole reply is valid JSON (surrounding whitespace allowed, nothing else);
  2. it is {"flaws": [...]} with no other top-level keys;
  3. each item has exactly the keys id, L1, L2, L3, problem_no; L1-L3 are true/false; problem_no is a whole number >= 0;
  4. the ids are exactly the document's 4 flaw ids (from judge_inputs_2026-12-16.jsonl), each once;
  5. nesting: L3 -> L2 -> L1;
  6. problem_no is 0 when all levels are FALSE and >= 1 when any level is TRUE
     (and, if the number of problems is given, not more than that number).

Use as a module: validate(reply_text, expected_ids, n_problems=None) -> list of error strings (empty = valid).
Or from the command line: python -I validate_judge_output.py <reply_file> <DOC-xx> [n_problems]"""
import json, sys
from pathlib import Path

INPUTS = Path(__file__).with_name("judge_inputs_2026-12-16.jsonl")
LEVELS = ("L1", "L2", "L3")
ITEM_KEYS = {"id", *LEVELS, "problem_no"}

def doc_ids(doc):
    return [r["flaw_id"] for r in map(json.loads, open(INPUTS, encoding="utf-8")) if r["doc"] == doc]

def validate(text, expected_ids, n_problems=None):
    try:
        obj = json.loads(text)
    except (json.JSONDecodeError, TypeError) as e:
        return [f"not valid JSON: {e}"]
    if not isinstance(obj, dict) or set(obj) != {"flaws"}:
        return ['top level must be an object with the single key "flaws"']
    flaws = obj["flaws"]
    if not isinstance(flaws, list):
        return ['"flaws" must be a list']
    errs, seen = [], []
    for k, it in enumerate(flaws, 1):
        where = f"item {k}"
        if not isinstance(it, dict):
            errs.append(f"{where}: not an object"); continue
        if set(it) != ITEM_KEYS:
            errs.append(f"{where}: keys must be exactly {sorted(ITEM_KEYS)}, got {sorted(it)}"); continue
        where = f"item {k} ({it['id']})"
        seen.append(it["id"])
        if not all(type(it[l]) is bool for l in LEVELS):
            errs.append(f"{where}: L1, L2, L3 must be true or false"); continue
        pn = it["problem_no"]
        if type(pn) is not int or pn < 0:
            errs.append(f"{where}: problem_no must be a whole number >= 0"); continue
        if it["L3"] and not it["L2"]: errs.append(f"{where}: L3 is TRUE but L2 is FALSE")
        if it["L2"] and not it["L1"]: errs.append(f"{where}: L2 is TRUE but L1 is FALSE")
        any_true = it["L1"] or it["L2"] or it["L3"]
        if any_true and pn == 0: errs.append(f"{where}: a level is TRUE but problem_no is 0")
        if not any_true and pn != 0: errs.append(f"{where}: all levels FALSE but problem_no is {pn}")
        if n_problems is not None and pn > n_problems: errs.append(f"{where}: problem_no {pn} > {n_problems} problems")
    if len(flaws) != len(expected_ids): errs.append(f"expected {len(expected_ids)} flaws, got {len(flaws)}")
    dup = sorted({i for i in seen if seen.count(i) > 1})
    if dup: errs.append(f"duplicate ids: {dup}")
    missing, extra = sorted(set(expected_ids) - set(seen)), sorted(set(seen) - set(expected_ids))
    if missing: errs.append(f"missing ids: {missing}")
    if extra: errs.append(f"ids not in this document: {extra}")
    return errs

if __name__ == "__main__":
    if len(sys.argv) not in (3, 4): sys.exit(__doc__)
    ids = doc_ids(sys.argv[2])
    if len(ids) != 4: sys.exit(f"STOP: {sys.argv[2]} does not have 4 flaws in {INPUTS.name}")
    errs = validate(Path(sys.argv[1]).read_text(encoding="utf-8"), ids, int(sys.argv[3]) if len(sys.argv) == 4 else None)
    print("VALID" if not errs else "INVALID\n  " + "\n  ".join(errs))
    sys.exit(1 if errs else 0)
