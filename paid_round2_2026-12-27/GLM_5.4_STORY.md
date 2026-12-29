# What happened with GLM 5.4

**In short:** GLM 5.4 failed most of its first tests, so it was left out of paid round 2. We looked for the reason, switched one setting off, and
tested again. Then the full run worked: **120 of 120 replies are usable.** They have now been judged:
GLM 5.4 found **424 of the 480 planted flaws (88.3%)**. The hand check of the judge **passed narrowly** (kappa 0.715; the rule was at least
0.70).

| Step | Service | Strict JSON format | Usable replies |
|---|---|---|---|
| 1. First tests, 27 December | Mistral | On | 1 of 4 |
| 2. Test on another service, 27 December | OpenRouter (run by Z.ai) | On | 3 of 3 |
| 3. Test with the setting off, 28 December | Mistral | **Off** | 6 of 6 |
| 4. **Full run, 28 December** | Mistral | **Off** | **120 of 120** |

Step 5, the judging and the results, came on 28 and 29 December.

**The strict JSON format** is a setting that forces a model to answer in a fixed form. With it off, our prompt still asks for that form, but
nothing forces it.

## Step 1: the first tests failed

The plan was 24 documents with 5 replies each, through Mistral's service. First came small test calls, which do not count as data.

| Document | Token limit | Tokens used | Time | Cost | Usable? | What happened |
|---|---|---|---|---|---|---|
| DOC-14 | 128,000 | 128,000 | 1,018 s | $0.566 | **No** | Wrote the start of an answer, then about 3.8 million blank characters, until the limit cut it off |
| DOC-18 | 32,000 | 6,073 | 47 s | $0.029 | Yes | A complete answer |
| DOC-05 | 32,000 | 7,089 | 64 s | $0.034 | **No** | Gave the five scores, but the problem list was only "1." with no text |
| DOC-14 | 32,000 | 32,000 | 257 s | $0.143 | **No** | The same as the first one: about 0.78 million blank characters, then cut off |

The tests stopped by their own rules. GLM 5.4 was left out, and paid round 2 went on with Mistral 5 Flash only.

## Step 2: another service

The same three documents were sent through OpenRouter, with the strict format still on. All 3 replies were usable. But 2 of them put all their
problems on one line, and 1 ended with stray signs. Our script counted a one-line list as one problem, so we built a new counting script that
counts each problem.

## Step 3: looking for the reason

- In all 3 failed replies, a plain quote mark ended the text too early, just where GLM 5.4 wanted to quote a sentence.
- In JSON, a quote mark inside a text needs a backslash in front of it. In its thinking, GLM 5.4 planned those backslashes. In its 7 answers with
  the strict format on, there was not one.
- So we sent 6 test calls through Mistral with the strict format off. All 6 were usable, and all 6 had correct backslashes.

This makes the strict format the **likely** reason. It is not proven, and the saved files do not show where the backslash is lost.

## Step 4: the full run

| | |
|---|---|
| Replies | 120 of 120 usable, 0 unusable, 0 without an answer, nothing sent twice |
| Problems listed | 521, between 2 and 9 a reply |
| Tokens written | 1,253,726, of them 1,203,998 thinking |
| Longest reply | 26,369 of 32,000 tokens (DOC-22) |
| Cost | $5.82, worked out from the tokens |
| Time | 3 hours 53 minutes |

These numbers come from the saved log. The rules for a usable reply were written down before the run, and no reply was repaired.

## Step 5: the judging and the results

- **Judge:** GLM 5.3 Flash, with the same script, instructions and settings as for Mistral 5 Flash. All 120 answers were usable. Cost: $0.04.
- **Hand check:** 24 replies, one for each document, picked at random. All 96 flaws were marked by hand and the marks were locked before any
  judge answer was opened. The pass rule was written down before the replies were picked.
- **Result of the check: passed narrowly.** Kappa was 0.715, and the rule was at least 0.70. Judge and hand marks agreed on "found or not found"
  for 90 of 96 flaws. In 5 of the 6 disagreements the judge was stricter than the hand marks.

| Result of GLM 5.4, 120 replies | |
|---|---|
| Score out of 20 | Average 18.24, SD 1.10, from 16 to 20 |
| Flaws found, S1 | 119 of 120 (99.2%) |
| Flaws found, S2 | 103 of 120 (85.8%) |
| Flaws found, S3 | 82 of 120 (68.3%) |
| Flaws found, S4 | 120 of 120 (100%) |
| **Flaws found, all (recall)** | **424 of 480 (88.3%)** |
| Problems listed | 521: 442 match a planted flaw, 79 do not |
| Precision | 84.8% |
| F1 | 86.5% |

An unmatched problem is not proven false. It may be a real weakness of the document. Of the 96 flaws, 78 were found in all 5 replies and 7 in none.

## What to remember when reading GLM 5.4 results

- **GLM 5.4 ran with the strict JSON format off. The other models of the paid rounds had it on.** The prompt and the documents were the same.
- We do not know if that setting also changes how many flaws a model finds.
- **The judge check passed only narrowly** (kappa 0.715). It was the only hand check for GLM 5.4.
- **The judge (GLM 5.3 Flash) and GLM 5.4 are from the same model family.** We did not test whether this affects the result.
- The score out of 20 does not depend on the judge. Flaws found, precision and F1 do.

## Where the records are

| What | Where |
|---|---|
| Step 1: plan and settings | `PLAN_paid_round2_2026-12-27.md`, `settings_round2.json` (this folder) |
| Step 1: logs and replies | `test_calls/`, `glm_32k_test/`, script `glm_32k_test.py` (this folder) |
| Step 2: OpenRouter test | [glm54_openrouter_test_2026-12-27](../glm54_openrouter_test_2026-12-27/) |
| Step 2: new counting script | [count_fix_2026-12-27](../count_fix_2026-12-27/) |
| Step 3: the reason, and the test | [glm54_format_check_2026-12-28](../glm54_format_check_2026-12-28/), start with `CHECK_AND_PLAN.md` |
| Step 4: the full run | [glm54_mistral_run_2026-12-28](../glm54_mistral_run_2026-12-28/) |
| Step 5: judging and hand marks | [glm54_judging_2026-12-28](../glm54_judging_2026-12-28/). Its `NOTE.md` was written before the marks were locked and the results opened |
| Step 5: judge against hand marks | [compare_glm24](../glm54_judging_2026-12-28/compare_glm24/out/results.txt) |
| Step 5: results, beside the other paid models | [results_glm54_2026-12-29](../results_glm54_2026-12-29/out/results.txt) |

The plan of step 4 names a script for a full run through OpenRouter (`run_glm54.py`). That run was dropped, and the script was never used. It is
not in this repository.

Do not mix it up with **GLM 5.3** and **GLM 5.3 Flash**. Those are the judges, not study models.
