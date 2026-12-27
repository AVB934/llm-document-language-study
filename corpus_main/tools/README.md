# corpus_main/tools (copied from the Claude Code scratchpad, 2026-11-28)

Helper scripts used to write and check the manual clean documents BUS-05..BUS-28. No model calls in any of them.

- mk_common.py: write_doc / write_audit / rel / kf helpers (writes corpus_main/manual/<doc>/ files; audit.json carries text_sha)
- mk_busNN.py (BUS-19..28): one script per document; re-running rewrites that document's manual files
  (BUS-05..18 were written in an earlier session; their scripts are not here)
- precheck.py BUS-xx ...: runs the notebook's own validate_doc / check_hooks (cells 1, 3, 10) on the manual files, words per section, real-issue overlap
- report.py BUS-xx ...: hook validity after the audit and Gemma 2+/5 flags (reads corpus_main/hooks/ and clean_audit.csv)
- brief.py BUS-xx [n]: Item 1 opening + MD&A figure sentences of a filing into brief_BUS-xx.txt
- pick_sim.py / screen*.py / q.py: read-only simulation of notebook cells 6 + 8 (filing picks) and candidate screening
- replace_doc.py: replacement of a pick (provenance backup, raw swap, verified row); used for BUS-24 (BUS-22 used replace22.py)
- final_table.py: earlier tag-based table (superseded); build_final.py: complete final table -> final_table.csv / final_table.md

Note on BUS-05..18: the scripts that wrote these documents no longer exist (they were in an earlier session's scratchpad
and were not kept). The record for them is corpus_main/writer_log.jsonl (one row per file version, with files_sha) and the
audit files (corpus_main/manual/<doc>/audit.json, with text_sha, and corpus_main/audit/<doc>.json).

Paths inside the scripts point at d:/Documents/UNI-Year 5/Research_Proj_Code; mk_*.py import mk_common from the same folder.
