# paid_round_2026-12-22 — PILOT

**THIS IS A PILOT ROUND. IT IS NOT MAIN-STUDY DATA.** The professor asked for one more English round with paid
models. The main English replies are run fresh in January 2027 (same runner, unchanged and pinned by hash; new
folder and new config with "phase": "main"). Every log record here carries "phase": "pilot", and every run prints the
PILOT label from round_config.json.

- Plan: PLAN_paid_round_2026-12-22.md (approved 2026-12-22)
- Runner: run_round.py (imports paid_test_2026-12-21/paid_test_rev1.py, hash-pinned, unchanged)
- Settings: round_config.json (caps Qwen $1, Nano $2, Gemini 3.8 Flash $6, Flash-Lite $1, round $10; balance every 10)
- Order of calls: run_order.json (fixed seed 20261222; the runner refuses a changed file)
- Tests: tests/test_run_round.py (offline, sockets blocked), output tests/test_output_2026-12-22.txt
- Changes and hashes: CHANGES.md

Commands (from this folder; each real run only after the user's separate OK):

    python -I run_round.py --status
    python -I run_round.py --balance
    python -I run_round.py --dry-run --model <id>
    python -I run_round.py --run --model <id> --i-approve [--max-calls K]
    python -I run_round.py --run --model <id> --i-approve --retry-rejected
    python -I run_round.py --close --model <id> --i-approve

Models in order: qwen/qwen4-35b-a3b, mistral-5-nano, google/gemini-3.8-flash, google/gemini-3.5-flash-lite (baseline).
