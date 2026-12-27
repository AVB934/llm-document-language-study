# Freeze declaration: English pilot (Pilot 5) setup

**The pilot setup is frozen as of 2026-12-15, 18:43 (UTC+00:00).**

The researcher declared this freeze in their own message on 2026-12-15, which also approved the 360-call English pilot run. This file was written by Claude Code on their instruction.

## What is frozen

- Every file and prompt listed in `freeze_hashes.csv` in this folder (40 files and 24 built prompts, 64 entries in all). `freeze_record.md` in this folder describes them.
- Just before this declaration, all 64 entries were re-hashed (SHA-256 and size) and all 64 matched `freeze_hashes.csv`. No file differed.
- Answer key hash at freeze: `f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a`.
- Run settings (`run_config.json`) hash at freeze: `07f9e17c83b0b7786748b4a30ec47279e1995d0e353e1f5c006366ca8e7b5534`.

## Software

- Python 3.13.9 (tags/v3.13.9:8183fa5, Oct 14 2025, 14:09:13) [MSC v.1944 64 bit (AMD64)]
- Windows 11 (10.0.26300)

## This is the PILOT freeze, not the final one

- The answer key may be rebuilt after the pilot (for example, after flaws are swapped based on pilot results).
- The final freeze of the study setup is **4 January 2027**, after the pilot swaps and the key rebuild.

## Run rules for the pilot (from the researcher's instructions)

1. Do not read, print or log `.env` or any API key. The runner may read its keys itself.
2. Do not edit any frozen file or any README. Do not use the runner's `--check` mode.
3. Free models only. Spend must stay 0. If spend goes above 0, stop.
4. If any check fails, stop and report. Do not fix anything unprompted. Do not switch or replace a model.
5. Do not open, read or judge the content of any model reply. Report counts only. Scoring comes later with a written rule.
6. Before the run: re-hash every file in `freeze_hashes.csv`; if any differs, stop. Check that `calls.jsonl` and `ALARM_STOP.json` do not exist (fresh start).
7. Run with the runner's own documented command (`--run --i-approve`), so that it can resume. If interrupted, resume; never start from scratch.
8. After the main pass, retry only technical failures (empty reply or error) ONCE with `--retry-failed`. Never retry because a reply is bad or unwanted. Anything still missing stays missing, and the number is logged.
9. If a model is stopped after 3 failures in a row, or `ALARM_STOP.json` appears, or the spend rule triggers: stop, report, and wait. Do not change models, settings or files.
10. After the run: re-hash the frozen files again and confirm they are unchanged.
