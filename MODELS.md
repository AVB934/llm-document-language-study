# The models, one by one

Every model that was run or tried up to 27 December 2026. **All of it is pilot data, not the main study.** Every number comes from a file
saved in this repository. "Not recorded" means that no saved file says it.

## Overview

| Model | Used as | Round | Asked for | Usable | Outcome |
|---|---|---|---|---|---|
| [Gemini 3.5 Flash-Lite](#gemini-35-flash-lite) | Study model, then baseline | Free pilot; paid round 1 | 120 + 120 | 120 + 120 | Done |
| [Nemotron 3 Ultra](#nemotron-3-ultra) | Study model | Free pilot | 120 | 120 (114 judged) | Done |
| [Muse Ember 1.1](#muse-ember-11) | Study model | Free pilot | 120 | 120 (116 judged) | Results kept for the record only |
| [Gemini 3.8 Flash](#gemini-38-flash) | Study model | Paid round 1 | 120 | 120 | Done |
| [Mistral 5 Nano](#mistral-5-nano) | Study model | Paid round 1 | 120 | 120 | Done |
| [Qwen4-35B-A3B](#qwen4-35b-a3b) | Study model | Paid round 1 | 120 | 120 | Done |
| [Mistral 5 Flash](#mistral-5-flash) | Study model | Paid round 2 | 120 | 120 | Done; **judge NOT PASSED for this model** |
| [GLM 5.4](#glm-54) | Planned study model | Paid round 2 | 120 planned, 0 sent; 4 test calls | 1 of the 4 tests | **Dropped** |
| [Gemma 4 31B](#gemma-4-31b) | Judge, first try | Free pilot | 20 practice replies, 3 runs | 0 | **Dropped as judge** |
| [GLM 5.3](#glm-53) | Judge | Free pilot; tried in paid round 1 | 360; 480 | 350; 0 | Replaced in paid round 1 |
| [GLM 5.3 Flash](#glm-53-flash) | Judge | Paid rounds 1 and 2 | 480 + 120 | 462 + 120 | Done; passed for round 1, **not for round 2** |
| [Intellect-4](#intellect-4) | Tried as third study model | After the free pilot | 120 | 1 | **Dropped** |
| [Flint v1.1](#flint-v11) | Tried as third study model | After the free pilot | 2 test calls | 1 | **Dropped** |
| [Other models](#other-models) | Small tests, document building, look-ups | None | see there | see there | Not study models |

## Words used here

- **Usable reply:** complete, and our script could read the scores and the problem list. For a judge: complete, and in the right form.
- **Recall:** share of the planted flaws that were found. **Precision:** share of the listed problems that match a planted flaw. An
  unmatched problem may still be a real weakness. **F1** combines the two.
- **Score:** the model's own total for a document, out of 20. It does not depend on the judge.
- **Kappa:** agreement between the judge and the hand marks. The rule in the paid rounds was at least 0.70.
- **Output limit:** the largest answer allowed, in tokens. Thinking counts towards it.

**What was sent to the study models**

| | Free pilot | Paid rounds 1 and 2 |
|---|---|---|
| Prompt | [Prompt v2](corpus_main/study_config/prompt_v2.txt) with [marking scheme v2](corpus_main/study_config/marking_scheme_v2.txt) | [Prompt v3](prompt_v3_2026-12-21/prompt_v3.txt) with [marking scheme v3](prompt_v3_2026-12-21/marking_scheme_v3.txt) |
| Answer format | Free text | Strict JSON, fixed by [schema_v3.json](prompt_v3_2026-12-21/schema_v3.json) |
| Thinking, temperature, seed | Not sent, so each model used its own default | Not sent, so each model used its own default |

Each model read the 24 documents 5 times. Results of different rounds should not be compared directly, because the prompt and the judge
were different.

---

# Study models

## Gemini 3.5 Flash-Lite

- **Used for:** study model in the free pilot; baseline in paid round 1.
- **Settings sent:** output limit 65,536; no thinking setting. Google AI Studio directly in the free pilot, through OpenRouter in round 1.
- **Thinking used:** 0 tokens in all 120 paid replies. In the free pilot the service gave no thinking count.

| Round | Asked | Usable | Unusable | Average score | Recall | Precision | F1 | Judge |
|---|---|---|---|---|---|---|---|---|
| Free pilot | 120 | 120 | 0 | 16.32 | 49.8% | 87.6% | 63.5% | GLM 5.3 |
| Paid round 1 | 120 | 120 | 0 | 16.53 | 46.5% | 87.8% | 59.0% | GLM 5.3 Flash; 16 replies marked by hand instead |

**Problems and what we did**
- Free pilot: 7 calls were refused at first (error 503). They were sent again and worked.
- Free pilot: our first script could not read 45 replies, 43 of them because the scores were in square brackets. We corrected the script,
  not the replies, and then all 120 could be read.
- **Paid round 1, found while writing this page and not corrected:** 17 replies put all their problems on one line. Our script counted each
  of these lists as one problem, so 245 listed problems should be 275. The judge's answers for 16 of the 17 were unusable, because they
  used problem numbers that our list did not have. Those 16 replies were marked by hand, so recall includes them. Precision and F1 leave
  them out. The 17th is in the precision figure with too few listed problems.

**Files:** free pilot [script](pilot5_english_free/run_pilot.py), [settings](pilot5_english_free/run_config.json),
[replies and log](pilot5_results_2026-12-16/calls.jsonl), [results](metrics_2026-12-21/out/metrics_join_judge_pilot_run1/per_model.csv),
[parser fix](parser_fix_2026-12-16/). Round 1 [script](paid_round_2026-12-22/run_round_rev1.py),
[settings](prompt_v3_2026-12-21/settings_v3.json), [replies](paid_round_2026-12-22/raw/google_gemini-3.5-flash-lite/),
[log](paid_round_2026-12-22/logs/google_gemini-3.5-flash-lite.jsonl),
[results](paid_round_2026-12-22/metrics_round_2026-12-27/out/metrics.txt).

## Nemotron 3 Ultra

- **Used for:** study model in the free pilot. Also second model when the older pilot documents were built (see [Other models](#other-models)).
- **Settings sent:** output limit 65,536; no thinking setting. OpenRouter, provider fixed to Nvidia.
- **Thinking used:** on average 3,049 tokens a reply.

| Asked | Usable | Unusable | Average score | Recall | Precision | F1 | Judge |
|---|---|---|---|---|---|---|---|
| 120 | 120 | 0 | 17.31 | 67.3% | 74.1% | 70.5% | GLM 5.3, 114 replies judged |

**Problems and what we did**
- The judge gave no answer for 6 replies (too many requests). They are left out of recall, precision and F1.
- In two small Telugu tests it gave an empty reply, twice each time. We stopped the first test there. The cause is not recorded.

**Files:** [script](pilot5_english_free/run_pilot.py), [settings](pilot5_english_free/run_config.json),
[replies and log](pilot5_results_2026-12-16/calls.jsonl), [results](metrics_2026-12-21/out/metrics_join_judge_pilot_run1/per_model.csv),
Telugu tests [1](telugu_check_2026-12-14/) and [2](names_check_2026-12-14/).

## Muse Ember 1.1

- **Used for:** study model in the free pilot.
- **Settings sent:** output limit 131,072; no thinking setting. OpenRouter, provider fixed to Meta.
- **Thinking used:** on average 25,906 tokens a reply, the most of all study models.

| Asked | Usable | Unusable | Average score | Recall | Precision | F1 | Judge |
|---|---|---|---|---|---|---|---|
| 120 | 120 | 0 | 14.95 | 91.4% | 50.8% | 65.3% | GLM 5.3, 116 replies judged |

**Problems and what we did**
- The judge gave no answer for 4 replies (too many requests). They are left out of recall, precision and F1.
- On 17 December, two days after the run, the free version was still listed but no provider offered it. We looked for another free third
  model (see [Intellect-4](#intellect-4) and [Flint v1.1](#flint-v11)).
- On 21 December its results were set to "record only" and kept out of the main tables. The reason for that decision is not recorded.

**Files:** [script](pilot5_english_free/run_pilot.py), [settings](pilot5_english_free/run_config.json),
[replies and log](pilot5_results_2026-12-16/calls.jsonl),
[results](metrics_2026-12-21/out/metrics_join_judge_pilot_run1/RECORD_ONLY_muse_per_model.csv),
[note on the missing provider](judge_2026-12-17/judge_candidates_2026-12-17.md), [decision](metrics_2026-12-21/CHANGES.md).

## Gemini 3.8 Flash

- **Used for:** study model in paid round 1.
- **Settings sent:** output limit 65,536; no thinking setting. OpenRouter, provider fixed to Google AI Studio.
- **Thinking used:** on average 4,547 tokens a reply.

| Asked | Usable | Unusable | Average score | Recall | Precision | F1 | Cost | Judge |
|---|---|---|---|---|---|---|---|---|
| 120 | 120 | 0 | 17.02 | 85.4% | 94.0% | 89.6% | $2.33 | GLM 5.3 Flash; 1 reply marked by hand instead |

**Problems and what we did:** none with its replies. The judge's answer for one reply was unusable, so we marked that reply by hand.

**Files:** [script](paid_round_2026-12-22/run_round_rev1.py), [settings](prompt_v3_2026-12-21/settings_v3.json),
[replies](paid_round_2026-12-22/raw/google_gemini-3.8-flash/), [log](paid_round_2026-12-22/logs/google_gemini-3.8-flash.jsonl),
[results](paid_round_2026-12-22/metrics_round_2026-12-27/out/metrics.txt), [test calls](paid_test_2026-12-21/).

## Mistral 5 Nano

- **Used for:** study model in paid round 1.
- **Settings sent:** output limit 256,000; no thinking setting. Mistral's own service.
- **Thinking used:** on average 9,774 tokens a reply.

| Asked | Usable | Unusable | Average score | Recall | Precision | F1 | Cost | Judge |
|---|---|---|---|---|---|---|---|---|
| 120 | 120 | 0 | 16.69 | 76.9% | 82.3% | 79.5% | $0.39 | GLM 5.3 Flash, all 120 replies |

**Problems and what we did**
- In a first connection check, the service refused our temperature setting (error 400). We left temperature out for all study models.
- The test before the round had 2 calls planned. After the first, only 3 of the 5 sentences it had copied matched the document exactly, so
  the test stopped by its own strict rule. The reply itself was complete, and the round went ahead.

**Files:** [script](paid_round_2026-12-22/run_round_rev1.py), [settings](prompt_v3_2026-12-21/settings_v3.json),
[replies](paid_round_2026-12-22/raw/mistral-5-nano/), [log](paid_round_2026-12-22/logs/mistral-5-nano.jsonl),
[results](paid_round_2026-12-22/metrics_round_2026-12-27/out/metrics.txt), [connection check](mistral_check_2026-12-21/),
[test call](paid_test_2026-12-21/).

## Qwen4-35B-A3B

- **Used for:** study model in paid round 1.
- **Settings sent:** output limit 131,072; no thinking setting. OpenRouter, provider fixed to Alibaba.
- **Thinking used:** on average 4,354 tokens a reply.

| Asked | Usable | Unusable | Average score | Recall | Precision | F1 | Cost | Judge |
|---|---|---|---|---|---|---|---|---|
| 120 | 120 | 0 | 15.32 | 88.3% | 25.7% | 39.8% | $0.24 | GLM 5.3 Flash; 1 reply marked by hand instead |

**Problems and what we did**
- 11 calls were refused on 22 December (error 429, too many requests). We waited a day and sent each once more. All 11 worked.
- It lists many problems: 15.3 a reply, against about 2 to 4 for the other models of this round. That is why its precision is low.
- The judge's answer for one reply was unusable, so we marked that reply by hand.

**Files:** [script](paid_round_2026-12-22/run_round_rev1.py), [settings](prompt_v3_2026-12-21/settings_v3.json),
[replies](paid_round_2026-12-22/raw/qwen_qwen4-35b-a3b/), [log](paid_round_2026-12-22/logs/qwen_qwen4-35b-a3b.jsonl),
[results](paid_round_2026-12-22/metrics_round_2026-12-27/out/metrics.txt), [test calls](paid_test_2026-12-21/).

## Mistral 5 Flash

- **Used for:** study model in paid round 2.
- **Settings sent:** output limit 256,000; no thinking setting. Mistral's own service.
- **Thinking used:** on average 8,727 tokens a reply.

> **Judge warning.** The judge did not pass either hand check for this model: kappa 0.459 on 10 replies and 0.636 on 24 new replies. The rule
> was at least 0.70. Recall, precision and F1 depend on this judge. The score does not.

| Asked | Usable | Unusable | Average score | Recall | Precision | F1 | Cost | Judge |
|---|---|---|---|---|---|---|---|---|
| 120 | 120 | 0 | 16.06 | 86.9% | 62.2% | 72.5% | $0.72 | GLM 5.3 Flash, all 120 replies, **NOT PASSED** |

**Problems and what we did**
- None with its replies. Both test calls before the round also worked.
- The judge failed the first hand check. We marked 24 more replies, with the pass rule fixed beforehand. It failed again. We report both
  checks. In all 10 "found or not found" disagreements, the judge was stricter than the hand marks.

**Files:** [script](paid_round2_2026-12-27/run_round2.py), [settings](paid_round2_2026-12-27/settings_round2.json),
[replies](paid_round2_2026-12-27/raw/mistral-5-flash/), [log](paid_round2_2026-12-27/logs/mistral-5-flash.jsonl),
[results](paid_round2_2026-12-27/results_flash/out/results.txt), hand checks
[1](paid_round2_2026-12-27/compare_flash10/out/results.txt) and [2](paid_round2_2026-12-27/compare_flash24/out/results.txt),
[test calls](paid_round2_2026-12-27/test_calls/).

## GLM 5.4

- **Used for:** planned as the second study model of paid round 2, with 120 replies. **None of the 120 was sent.** Only test calls were made.
- **Settings sent:** output limit 128,000 in the first test and 32,000 in the second; no thinking setting. Mistral's own service. Strict JSON
  answer format, as for the other paid models.
- **Replies:** 4 test calls sent, 1 usable, 3 unusable. Total cost $0.77.
- **Results:** none. The judge never saw a reply of this model.

**The four test replies, in the order they were sent (27 December 2026)**

| # | Document | Output limit | What came back | Usable? | Cost |
|---|---|---|---|---|---|
| 1 | DOC-14 | 128,000 | Five scores and the start of the first problem. Then 3,802,080 blank characters, until the limit cut it off. 128,000 tokens, 9,022 of them thinking | **No** | $0.5656 |
| 2 | DOC-18 | 32,000 | A complete answer: score 17 and four problems. 6,073 tokens, 5,659 of them thinking | Yes | $0.0292 |
| 3 | DOC-05 | 32,000 | Complete, with five scores (total 19), but the problem list held only "1." and no text. 7,089 tokens, 7,035 of them thinking | **No** | $0.0337 |
| 4 | DOC-14 | 32,000 | The same as reply 1: five scores and the start of the first problem. Then 783,582 blank characters, until the limit cut it off. 32,000 tokens, 7,288 of them thinking | **No** | $0.1432 |

Reply 2 put its four problems on one line, so our script counted them as one. This would have needed a correction before any study use.

**What we did**
- After reply 1 the first test stopped by its own rule. Its second call (DOC-08) was not sent.
- We tried again with a lower output limit of 32,000. Five calls were planned. After two unusable replies this test stopped too, by its rule.
- GLM 5.4 was then left out of the round.

**What is not known**
- **The cause is not proven.** The strict answer format is only a **suspected** cause. No call was made without it.
- **Another provider has not been tried yet.** All four calls went to Mistral's service. Other settings were not tried either.
- Four calls are too few to say how often it would fail, or how good it is at finding flaws.

**The full request text was not logged.** The log holds the address, the output limit and a hash of the prompt. These files build the request:

| File | What it adds |
|---|---|
| [glm_32k_test.py](paid_round2_2026-12-27/glm_32k_test.py) | Second test only: the 32,000 limit |
| [run_round2.py](paid_round2_2026-12-27/run_round2.py) and [settings_round2.json](paid_round2_2026-12-27/settings_round2.json) | Model name and the 128,000 limit |
| [run_round_rev1.py](paid_round_2026-12-22/run_round_rev1.py) | Sends the request |
| [paid_test_rev1.py](paid_test_2026-12-21/paid_test_rev1.py) | Puts the request together (`build_body`) |
| [build_prompt_v3.py](prompt_v3_2026-12-21/build_prompt_v3.py), [prompt_v3.txt](prompt_v3_2026-12-21/prompt_v3.txt), [marking_scheme_v3.txt](prompt_v3_2026-12-21/marking_scheme_v3.txt) | The prompt |
| [schema_v3.json](prompt_v3_2026-12-21/schema_v3.json) | The strict answer format |
| [flaw_build/flawed/](corpus_main/flaw_build/flawed/) | The document |

**Files:** first test [log](paid_round2_2026-12-27/test_calls/logs/zai-glm-5-4.jsonl) and
[reply](paid_round2_2026-12-27/test_calls/raw/zai-glm-5-4/); second test [log](paid_round2_2026-12-27/glm_32k_test/logs/zai-glm-5-4.jsonl) and
[replies](paid_round2_2026-12-27/glm_32k_test/raw/zai-glm-5-4/); [the story in more words](paid_round2_2026-12-27/GLM_5.4_STORY.md).

---

# Judges

All judges got the same [instructions](judge_2026-12-16/judge_instructions_v1.txt) and followed the same
[rule for "found"](judge_2026-12-16/scoring_rule_v1_2026-12-16_rev2.md). They saw the four planted flaws and one problem list, but not which
model wrote it.

## Gemma 4 31B

- **Used for:** first try as judge, on 20 practice replies (17 December). Also used when the documents were built (see
  [Other models](#other-models)).
- **Settings sent:** temperature 0, JSON answer, output limit 32,768, no thinking setting. Once through OpenRouter, twice directly at Google.
- **Replies:** 20 practice replies in each of 3 runs; 0 answered. Each run stopped by its rule after 3 failed replies (6 tries).
- **Results:** none.
- **Problems and what we did:** too many requests (error 429) in run 1, service not available (error 503) in runs 2 and 3. We used GLM 5.3
  instead.

**Files:** [settings](judge_2026-12-17/judge_config_2026-12-17_v3.json), logs of runs [1](judge_2026-12-17/practice_run/),
[2](judge_2026-12-17/practice_run_2/) and [3](judge_2026-12-17/practice_run_3/). The script of these runs is not in this repository; the later
version is [here](judge_2026-12-17/run_judge_2026-12-18_v7.py).

## GLM 5.3

- **Used for:** judge of the free pilot. Also tried first in paid round 1.
- **Settings sent:** temperature 0, JSON answer, output limit 65,536, no thinking setting. OpenRouter, free version, provider fixed to Decart.

| Job | Replies to judge | Usable answers | No answer |
|---|---|---|---|
| Practice, 17 December | 20 | 20 | 0 |
| Free pilot, 18 and 19 December | 360 | 350 | 10 |
| Paid round 1, 24 and 25 December | 480 | 0 | 6 tried, 474 never sent |

| Hand check | Flaws | Kappa |
|---|---|---|
| 20 practice replies (weaker check: they were used to write the instructions) | 80 | 0.971 |
| 10 later replies | 40 | 0.867 |

**Problems and what we did**
- Free pilot: too many requests (error 429). Two later tries did not help. The 10 replies without an answer are left out of the results.
- Paid round 1: all 12 tries on 6 replies were refused (error 429). We replaced it with the paid GLM 5.3 Flash. It judged none of the 480, so the
  two judges are not mixed in one round.

**Files:** [freeze note](judge_2026-12-17/judge_freeze_2026-12-18_rev2.md), [script](judge_2026-12-17/run_judge_2026-12-18_v7.py), answers and
logs of the [practice run](judge_2026-12-17/practice_run_4/) and the [free pilot](judge_2026-12-17/judge_pilot_run1/),
hand checks [1](judge_2026-12-17/practice_compare_2026-12-17.csv) and
[2](english_analysis_2026-12-19/out/compare_handmarks_check10_levels_judge_pilot_run1/summary.csv), [refused tries](paid_round_2026-12-22/judge/).

## GLM 5.3 Flash

- **Used for:** judge of paid rounds 1 and 2. The professor suggested it on 26 December.
- **Settings sent:** temperature 0, JSON answer, output limit 65,536, **thinking setting "high"**. Mistral's own service.

| Job | Replies to judge | Usable answers | Unusable |
|---|---|---|---|
| One made-up test | 1 | 1 | 0 |
| 30 replies already marked by hand | 30 | 30 | 0 |
| Paid round 1 | 480 | 462 | 18 |
| Paid round 2 (Mistral 5 Flash) | 120 | 120 | 0 |

Total cost: $0.23.

| Hand check | Flaws | Kappa | Result |
|---|---|---|---|
| 20 practice replies (weaker check) | 80 | 0.971 | Passed |
| 10 later replies of the free pilot | 40 | 0.793 | Passed |
| 23 replies of paid round 1 | 92 | 0.720 | Passed, by a small margin |
| 10 replies of Mistral 5 Flash | 40 | 0.459 | **NOT PASSED** |
| 24 new replies of Mistral 5 Flash | 96 | 0.636 | **NOT PASSED** |

In the round 1 check, 32 of the 92 flaws were marked before any totals were opened. On those alone, kappa was 0.636.

**Problems and what we did**
- 18 answers in round 1 were unusable. We marked those 18 replies by hand and did not ask the judge again.
- In 16 of the 18, the judge used problem numbers higher than our list had. **Found while writing this page:** all 16 are Flash-Lite replies
  whose problems our script had counted as one (see [Gemini 3.5 Flash-Lite](#gemini-35-flash-lite)). So our script is the likely cause, not the
  judge. The other 2 answers had the wrong form.
- It did not pass for Mistral 5 Flash. We report those results with a warning and changed nothing afterwards.

**Files:** [freeze note](paid_round_2026-12-22/judge_v9/judge_freeze_v9_2026-12-26.md),
[script](paid_round_2026-12-22/judge_v9/run_judge_v9.py), [settings](paid_round_2026-12-22/judge_v9/judge_config_v9.json), answers and logs of
[round 1](paid_round_2026-12-22/judge_v9/runs/) and [round 2](paid_round2_2026-12-27/judge_runs/), hand checks of the free pilot replies
[1](english_analysis_2026-12-19/out/compare_v9_practice20/summary.csv) and [2](english_analysis_2026-12-19/out/compare_v9_later10/summary.csv), of
[round 1](paid_round_2026-12-22/handcheck_compare_2026-12-26/out/results.txt), and of round 2
[1](paid_round2_2026-12-27/compare_flash10/out/results.txt) and [2](paid_round2_2026-12-27/compare_flash24/out/results.txt).

---

# Models that were tried and dropped

## Intellect-4

- **Used for:** tried as a free third study model on 20 December. Not used in any result.
- **Settings sent:** output limit 131,072; no thinking setting; prompt v2. OpenRouter, provider fixed to PrimeIntellect.
- **Thinking used:** 11,232 to 32,728 tokens in the three replies that arrived.

| Job | Asked for | Arrived | Not arrived |
|---|---|---|---|
| Test on DOC-01, English | 1 | 1 (score 19) | 0 |
| Test on DOC-01, Telugu | 1 | 1 (score 19), at the third try | 2 refused tries |
| Pilot of 120 replies | 120 | 1 | 119 |

- **Results:** none. The judge never saw a reply of this model.
- **Problems and what we did:** too many requests (error 429). The pilot waited 16 times, about 2 hours in all, and got 1 reply. It then stopped by
  its rule and was not started again.

**Files:** [test](intellect_check_2026-12-20/), [pilot script](intellect_pilot_2026-12-20/run_intellect_pilot.py),
[replies](intellect_pilot_2026-12-20/calls.jsonl), [log](intellect_pilot_2026-12-20/run_stdout_2.txt).

## Flint v1.1

- **Used for:** tried as a free third study model on 20 December. Not used in any result.
- **Settings sent:** output limit 235,929; no thinking setting; prompt v2. OpenRouter, provider fixed to Recursive.
- **Thinking used:** 26,012 tokens in the English reply, 21,819 in the empty Telugu one.
- **Replies:** 2 test calls on DOC-01. English: usable (score 18, 5 problems), after 21 minutes. Telugu: empty, after 30 minutes.
- **Results:** none. The judge never saw a reply of this model.
- **Problems and what we did:** very slow, and one of two replies was empty. The test stopped by its rule. No pilot was run. The cause of the empty
  reply, and a written decision to drop the model, are not recorded.

**Files:** [script](flint_check_2026-12-20/flint_call.py), [reply](flint_check_2026-12-20/EN_reply.txt),
[log](flint_check_2026-12-20/calls_log.jsonl), [what our script read](flint_check_2026-12-20/parse_check.txt).

---

# Other models

None of these gave study replies or judged any.

| Model | What for | Settings | Replies | What happened |
|---|---|---|---|---|
| Gemini 3.5 Flash | [First small test](model_check_2026-12-13/), 13 December | No output limit, no thinking setting | 2 of 2 arrived | Not chosen for the free pilot; reason not recorded. The service named the model that answered as `gemini-3.6-flash` |
| Claude Opus 5.5 | Wrote the 24 clean documents | Not recorded | [79 saved file versions](corpus_main/writer_log.jsonl) | Checked by [code](document_builder.ipynb) and by Gemma reviews. Who drafted the 96 planted flaws is not recorded |
| Gemma 4 31B | [Reviews while building documents](corpus_main/calls/), 16 to 28 November | Temperature 0.7, output limit 4,000 | 440 asked, 404 complete | 35 never arrived (error 503), 1 was cut off |
| Nemotron 3 Ultra | [Second reviewer for 4 older documents](corpus_main/calls/), 16 and 17 November | Temperature 0.7, output limit 4,000 | 50 asked, 41 complete | 9 were cut off at the limit |
| Dots 3 Note (preview) | [Trial](corpus_main/calls/trial_dots-3-note-preview_free/), 17 November | Temperature 0.7, output limit 4,000 | 20 asked, 12 complete | 88 tries, 76 cut off at the limit. Not used further |
| Inkling 2 Small | [Trial](corpus_main/calls/trial_inkling-2-small_free/), 17 November | Temperature 0.7, output limit 4,000 | 20 asked, 0 arrived | All 120 tries refused: not available in our region (error 403) |
| Qwen3.8-27B, Kimi K2.6 | [Looked up](qwen_check_2026-12-19/lookup_2026-12-19.md) as a free third study model, 19 December | Nothing sent | 0 | No free version was offered |

- Before the free pilot, its three models also got a few small test calls each. They are in [model_check_2026-12-13](model_check_2026-12-13/),
  [telugu_check_2026-12-14](telugu_check_2026-12-14/), [names_check_2026-12-14](names_check_2026-12-14/) and
  [pilot5_results_2026-12-16/test](pilot5_results_2026-12-16/test/). They are not study data.
- The notebook names Gemini 3.5 Flash and Flash-Lite as earlier writers of the four older documents (BUS-01 to BUS-04). Their calls are not
  recorded here.
