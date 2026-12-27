# Freeze addendum, 16 December 2026: reply parser fix

This addendum adds to the pilot 5 freeze record of 15 December 2026. It does not change `freeze_record.md`, `freeze_hashes.csv` or the freeze declaration. The frozen files are unchanged.

## What went wrong

After the 360-call pilot 5 run, the frozen reply parser (`pilot5_english_free/parse_reply.py`) rejected 45 of the 120 Gemini 3.5 Flash-Lite replies. All Nemotron and Muse Ember replies parsed.

- **43 replies used brackets around the scores.** Gemini wrote every criterion score in square brackets, for example `Competition: [3]/4`. The prompt template shows the score as `[score]/4`, and Gemini copied the brackets. The frozen parser only accepts a plain number, such as `Competition: 3/4`. All 43 replies used this one layout.
- **2 replies had a wrong total.** The five criterion scores did not add up to the stated total:
  - `DOC-06|gemini-3.5-flash-lite|4`: the scores add up to 18, but the reply states 16.
  - `DOC-09|gemini-3.5-flash-lite|5`: the scores add up to 17, but the reply states 16.

  The layout of these two replies was normal.

This was found by looking only at the shape of the score lines: digits were replaced with N and criterion names with NAME. The problem explanations were not read.

## The fix

The fix is a dated copy, `parser_fix_2026-12-16/parse_reply_2026-12-16.py`, made from the frozen parser. It has two changes:

1. **Brackets are accepted.** A criterion score can be written as `[3]/4` as well as `3/4`. The brackets must be a closed pair. A note records that brackets were used.
2. **The main score is the sum of the five criterion scores.** The total the model states on its `Score: N/20` line is kept as `stated_total`. When the two differ, `total_differs` is set to true and a note is added. A difference no longer makes the reply fail to parse.

Nothing else changed. The full line-by-line difference was shown to the researcher on 16 December 2026.

## Score rule

From now on the main score of a reply is the sum of its five criterion scores, each from 0 to 4, so out of 20. The model's stated total is kept with every reply, and `total_differs` shows when it does not equal the sum.

## Test results

The tests ran on the read-only copy of the pilot data in `pilot5_results_2026-12-16/`.

- **All replies parsed.** The new copy parsed all 360 replies: 120 of 120 for each model. Before the fix, 315 of 360 parsed.
- **No regression.** For the 315 replies the frozen parser had already accepted, the new copy gave exactly the same results. The fields compared were:
  - status
  - total
  - the five criterion scores
  - the problem list
  - the number of problems
  - which criterion names were used
  - issues
  - notes

  There were 0 differences. The problem lists were also identical for all 360 replies.
- **Self-test.** The new copy passes its self-test, 15 of 15 cases. Three of these cases are new: bracketed scores, bracketed scores with a wrong total, and an unclosed bracket. The case "scores do not add up" now expects a pass with the flag set, following the score rule above.
- **Wrong totals.** Only the 2 replies listed above have `total_differs` set to true.

## Status

- **The frozen parser stays unchanged.** `pilot5_english_free/parse_reply.py` still has SHA-256 `1a751f010c88be71ffb914d8d7e20022255989c683180f657cb7701ac71779fe`.
- **The new parser is not yet installed.** It will be installed at the final freeze on 4 January 2027.
- **The runner does not use the parser.** `run_pilot.py` does not import or call the parser, and no run setting pins the parser's hash. Replacing the parser would therefore not change how a run behaves.

## File hashes (SHA-256)

All files are in `parser_fix_2026-12-16/`.

| File | SHA-256 | Size (bytes) |
|---|---|---|
| `parse_reply_2026-12-16.py` | `0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74` | 13418 |
| `test_parser_fix.py` | `24c58e39fe7127760e2a19d33d533196afb5b70178e0bc470bb1829a6e69769e` | 8113 |
| `test_parser_fix_output.txt` | `5ed793b4106ba00ac2324ebcf13e91171835f00eae2cf28e70a67b62350072fa` | 3759 |

`test_parser_fix_output.txt` was checked on 16 December 2026: running `test_parser_fix.py` again produced the same file, byte for byte.
