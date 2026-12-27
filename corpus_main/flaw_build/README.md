# corpus_main/flaw_build

Flaw planting for the main study. Nothing here writes to `corpus_main/manual/` (read only).

## Files

- `check_candidates.py`: read-only checks on the candidate flaw files (site and anchor each appear exactly once in
  `manual/<doc>/document.txt`, proposed change differs from the site, rose/fell direction recomputed from "to X from Y",
  same site sentence used twice in one document). Writes `check_candidates_report.csv`. Fixes nothing.
- `plant_flaws.py DECISIONS.csv [--out DIR] [--candidates-dir DIR]`: builds the flawed copies and the answer key.
  - Candidates: every `corpus_main/tools/candidate_flaws_*.csv` (batch 1 v5, S4 additions, batches 2-4; v3 and v4 are retired, v4 is in `tools/retired/`).
  - "Same sentence" anchors (the S4 W rows): the key's `anchor` is the flawed `new_sentence`, with `anchor_same_sentence: true`
    and the original note in `anchor_note`. The scorer matches these rows against `new_sentence`.
  - Decisions file columns: `id, decision (yes / maybe / no), slot (S1..S4)`. Only `yes` rows are planted.
  - Output: `flawed/<doc>/document.txt`, `answer_key_study.json`, `answer_key_study.sha256`, `answer_key_study_meta.json`.
  - Refuses (writes nothing) if: an id is unknown or listed twice; a site sentence is not found exactly once; a document
    does not have exactly one flaw for each of S1-S4; two chosen flaws touch the same sentence (same or overlapping site,
    one flaw's site is another's anchor, or two flaws share a verbatim anchor); any output file already exists.
  - Each flawed copy is built from the raw bytes of the clean `document.txt` (CRLF kept). Only the chosen site sentences
    change; the script undoes every change and checks the result equals the clean bytes exactly.
- Real run 2026-12-12 on `tools/decisions_final.csv`: 24 documents, 96 flaws, in `flawed/` and `answer_key_study*`.
- Renamed 2026-12-12: `flawed/BUS-05..BUS-28` became `flawed/DOC-01..DOC-24` and the key's `doc` field was updated to match.
  `doc_name_map.csv` maps each new name to its old one (and so to `manual/<old_name>/`). The key before the rename and its hash
  are kept in `old_names/`. New key sha256: b6aa7766f99e805c953d235aabd46d761dba338568b43a14bf19989b1f97167e.
  `plant_flaws.py` now writes the DOC names itself, using `doc_name_map.csv` (`--name-map` to use another map); the decisions and
  candidate files keep the BUS names. A test run into a temporary folder on 2026-12-12 reproduced `flawed/` and the key byte for byte.
- `_test/`: output of the dry run on the fake decisions file. Not study files.

## Answer key hash and line endings (remember this)

- The hash is made the same way as the pilot key: SHA-256 of the text `json.dumps(key, ensure_ascii=False, indent=1)`.
- **Difference from the pilot:** `answer_key_study.json` is written as raw bytes with **LF** line endings, so
  `sha256sum answer_key_study.json` equals the hash stored in `answer_key_study.sha256`.
  The pilot key (`corpus_main/answer_key_main.json`) was saved with `write_text`, which on Windows wrote **CRLF**;
  its stored hash matches the LF text, not the file bytes on disk. To check the pilot key, hash the file after
  replacing CRLF with LF.
- Do not open and re-save `answer_key_study.json` in an editor that converts line endings: the hash will no longer match.

## Key hash changed on 2026-12-13 (S1 changes)

- On 2026-12-13 the 17 approved S1 changes in `tools/s1_changes_approved.csv` were applied (7 swaps to spares, 10 rewrites).
  Changed: `flawed/` for DOC-01, 03, 05, 06, 08, 09, 10, 11, 12, 13, 16, 17, 18, 19, 20, 21, 22, plus the key, hash and meta.
  DOC-02, 04, 07, 14, 15, 23, 24 are byte-identical to before.
- **New key sha256: 1ddddae5e40d340a982dda4879f2dcfec90f6715c7d4ffc092e5b0daa6945bbb** (was b6aa7766f99e805c953d235aabd46d761dba338568b43a14bf19989b1f97167e).
- The old key, hash and meta are in `old_names/before_s1_changes_2026-12-13/`. Backup of the state before the change, and the
  inputs used (rewrites candidate file, decisions file, check_candidates copy and its report):
  `Research_Proj_Code/_backups/flaw_build_2026-12-13_before_s1/` (its `inputs/` folder).

## Key hash changed again on 2026-12-13 (DOC-17: 21-C1 to 21-C3)

- Later on 2026-12-13, row 18 of `tools/s1_changes_approved_v2.csv` was applied: in DOC-17, 21-C1 (S3) was retired (its sentence
  is back to the original wording) and a new S3 flaw, 21-C3, was planted at a new sentence. Only `flawed/DOC-17/` and the key,
  hash and meta changed; the other 23 documents are byte-identical to before.
- 21-C3 has the type of 21-C1. It was not screened with Gemma (to be screened later with the 10 rewrites).
- **New key sha256: 6badb81926a4af3c56b8779c3f741267ff397b35df85a1cee3f5be654b1e499d** (was 1ddddae5e40d340a982dda4879f2dcfec90f6715c7d4ffc092e5b0daa6945bbb).
- The old key, hash and meta are in `old_names/before_s1_v2_changes_2026-12-13/`. Backup of the state before the change, and the
  inputs used (rewrites file with 21-C3, decisions file, check_candidates copy and its report):
  `Research_Proj_Code/_backups/flaw_build_2026-12-13_before_s1_v2/` (its `inputs/` folder). To rebuild, use these inputs, not the first ones.
