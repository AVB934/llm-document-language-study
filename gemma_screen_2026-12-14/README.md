# Gemma screen, 2026-12-14 (Option A)

No model calls. Read-only on all inputs; writes only into this folder. Nothing was planted, frozen or piloted.

`screen.py` is a copy of the counting logic in `corpus_main/tools/gemma_flags_by_sentence.py`. The original was not run and not changed. The copy uses the same sentence split, the same `lir_matcher.fragments` matching and the same prompt_sha check, and a sentence counts once per review. It reads the 5 saved gemma-4-31b-it clean reviews (`corpus_main/calls/clean_test`). The cut-off is unchanged: 0 or 1 of 5 passes, 2+ of 5 fails, on both the site and the anchor.

Run it with `python gemma_screen_2026-12-14/screen.py` from the project root.

## Files
- `screen_results.csv`: the 11 rows of `candidate_flaws_s1_rewrites_v2.csv` (10 S1 rewrites plus 21-C3), with site and anchor counts and a check that each row matches the current key.
- `bus21_sentence_flags.csv`: every sentence of clean BUS-21 (DOC-17), with its section and its flag count, including 0s.
- `doc17_s3_candidate_checks.csv`: the checks on the proposed replacement S3 for DOC-17.

## Results
- The 10 S1 rewrites (07-D1r, 12-D1r, 13-D1r, 14-D2r, 15-D1r, 16-D1r, 22-D1r, 23-D1r, 25-D1r, 26-D1r): site 0/5 and anchor 0/5 for each. All pass, and all match the key.
- 21-C3 (DOC-17, S3): site 4/5, anchor 0/5. **It fails.**
- Every count matches the 29 Nov `tools/gemma_flags_by_sentence.csv`, and all 5 reviews were valid for every doc.

## Replacement S3 for DOC-17: proposal only
Only one evidence-then-conclusion pair in BUS-21 passes once 21-C1, 21-C2 and 21-C3 are excluded:
- site #45: "We met all of our credit facility's financial covenants at year end." (0/5)
- anchor #46: "We expect to stay within them over the next 12 months." (0/5)
- proposed: "We did not meet all of our credit facility's financial covenants at year end."

The other pairs fail: 24→25 (site 3/5), 33→34 (site 2/5) and 15→16 (21-C2, anchor 2/5). The rest are not evidence→conclusion pairs.

Key at the time of the screen: sha256 6badb819… (unchanged).
