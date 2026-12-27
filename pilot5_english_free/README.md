# pilot5_english_free: running the free pilot

The script and settings of the free pilot of 15 December 2026: 24 documents, 3 free models, 5 replies each. All 360 replies arrived.

**The replies are in `pilot5_results_2026-12-16/`.**

- `run_pilot.py`: the run script. Later scripts load it by hash, so please do not edit it.
- `run_config.json`, `run_order.json`, `rate_limits.json`: models, order of the calls, limits.
- `parse_reply.py`: the first parser. A corrected copy is in `parser_fix_2026-12-16/`.
- `attempts.jsonl`, `spend_checks.jsonl`, `run_stdout_2026-12-15.txt`, `run_times_2026-12-15.txt`, `test_run_stdout.txt`: records of the
  run. The results folder has exact copies.
