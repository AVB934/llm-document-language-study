# Replant 21-C4 in DOC-17 (BUS-21), 2026-12-15

The user approved this change on 2026-12-15. No model calls were made and .env was not read. Nothing is frozen and the pilot was not run.

## What changed
- **21-C3 retired.** DOC-17 sentence 31 is back to the clean wording ("…was delayed until shortly before year end.").
- **21-C4 planted.** This is an S3 flaw at sentence 45 in the Financial summary:
  - old: "We met all of our credit facility's financial covenants at year end."
  - new: "We did not meet all of our credit facility's financial covenants at year end."
- **Anchor unchanged.** Sentence 46 is still "We expect to stay within them over the next 12 months."

## Where the files are
All new files are in this folder. The live files are not changed.

- `flaw_build/flawed/DOC-01..24/document.txt`: the new DOC-17 plus 23 byte-identical copies of the other documents.
- `flaw_build/answer_key_study_2026-12-15.json` (sha256 f20201b5…), with its `.sha256` and `_meta.json`.
- `study_config/`: byte-identical copies of build_prompt.py (59eb6dc3…), prompt_v2.txt and marking_scheme_v2.txt. The copy of build_prompt.py reads `../flaw_build/flawed`, so it builds the new DOC-17 prompt.
- `prompt_hashes.csv`: all 24 prompt hashes before and after. Only DOC-17 changed: 5fc6b5e7… became c665a7b4….
- `hashes_before_after.csv`: hashes of the live files before and after the run (all unchanged) and of the new files.
- `report.txt`: the full PASS list from `plant_21C4.py`.

The backup taken before the change is in `_backups/flaw_build_2026-12-15_before_21-C4/`. It holds the key, its .sha256 and meta, DOC-17, a MANIFEST, and the hashes of all 24 flawed documents.

## Not done yet (needs the user's OK)
The new files have not been copied over the live ones. Installing them means replacing `corpus_main/flaw_build/answer_key_study.json` (with its .sha256 and meta) and `flawed/DOC-17/document.txt`. It also needs a change to `answer_key_sha256` in `pilot5_english_free/run_config.json`: today it pins 6badb819…, so the runner would stop with a key-hash alarm.
