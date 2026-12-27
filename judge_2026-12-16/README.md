# judge_2026-12-16: preparing the judge

What the judge is told, and the sheets for marking by hand. No model was called in this step.

| File | What it is |
|---|---|
| `judge_instructions_v1.txt` | The instructions sent to the judge |
| `scoring_rule_v1_2026-12-16_rev2.md` | The full rule for "found" (levels 1 to 3). The two older versions are kept |
| `clash_sentences_v1_APPROVED.json` | One sentence per flaw that says what does not fit |
| `judge_inputs_2026-12-16.jsonl` | The 96 planted flaws as the judge sees them |
| `validate_judge_output.py` | Checks that a judge answer has the right form |
| `handmark_*.xlsx`, `sample_ids.csv` | Sheets for marking by hand, and the replies picked for them |
| `build_judge_prep.py` | Made the inputs, samples and sheets |

Later scripts check the hashes of some of these files, so please do not edit or re-save them. The key that links the sheets to the
replies was left out of this repository.
