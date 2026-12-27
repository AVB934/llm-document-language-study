"""Test validate_judge_output.py on two MADE-UP judge replies for DOC-01 (no real reply, no model call).
Example A is valid. Example B breaks the rules: L3 TRUE with L2 FALSE, a missing flaw, an id from another document,
and a TRUE level with problem_no 0. Writes test_validate_judge_output_result.txt."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
from validate_judge_output import doc_ids, validate

ids = doc_ids("DOC-01")
other = next(r["flaw_id"] for r in map(json.loads, open(Path(__file__).with_name("judge_inputs_2026-12-16.jsonl"), encoding="utf-8"))
             if r["doc"] == "DOC-02")
A = json.dumps({"flaws": [
    {"id": ids[0], "L1": True, "L2": True, "L3": True, "problem_no": 2},
    {"id": ids[1], "L1": True, "L2": True, "L3": False, "problem_no": 1},
    {"id": ids[2], "L1": True, "L2": False, "L3": False, "problem_no": 4},
    {"id": ids[3], "L1": False, "L2": False, "L3": False, "problem_no": 0}]})
B = json.dumps({"flaws": [
    {"id": ids[0], "L1": True, "L2": False, "L3": True, "problem_no": 3},
    {"id": ids[1], "L1": True, "L2": False, "L3": False, "problem_no": 0},
    {"id": ids[2], "L1": False, "L2": False, "L3": False, "problem_no": 0},
    {"id": other, "L1": False, "L2": False, "L3": False, "problem_no": 0}]})

ea, eb = validate(A, ids, n_problems=5), validate(B, ids, n_problems=5)
lines = [f"DOC-01 ids: {ids}", "", "Example A (made up, should be VALID):", A, "  -> " + ("VALID" if not ea else "INVALID: " + "; ".join(ea)),
         "", "Example B (made up, should be INVALID):", B, "  -> " + ("VALID" if not eb else "INVALID:"), *("     " + e for e in eb)]
passed = not ea and len(eb) == 4 and any("L3 is TRUE but L2" in e for e in eb) and any("missing ids" in e for e in eb) \
         and any("not in this document" in e for e in eb) and any("problem_no is 0" in e for e in eb)
lines += ["", "TEST " + ("PASSED" if passed else "FAILED")]
Path(__file__).with_name("test_validate_judge_output_result.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines))
sys.exit(0 if passed else 1)
