# Can language models find planted flaws in business documents?

Code, data and results of the English pilot rounds.The main English replies are not strated yet

[MODELS.md](MODELS.md) follows each model one by one:** what it was used for, its settings, replies, results and problems.

## The study in short

1. **Documents.** 24 short business documents, based on real company filings, with company names changed.
2. **Planted flaws.** Each document has 4 planted flaws (96 in all), one in each slot, S1 to S4.
3. **Replies.** Each study model reviews every document 5 times: 120 replies per model. A reply gives 5 section scores and a numbered
   list of problems.
4. **Judge.** One fixed judge model reads each problem list and decides which planted flaws were found. It does not see which model
   wrote the reply.
5. **Hand check.** Some replies are also marked by hand, to test the judge.

| Slot | Flaw in most documents |
|---|---|
| S1 | Two distant sentences contradict each other |
| S2 | Two sentences close together contradict each other |
| S3 | The evidence is reversed, so a conclusion no longer follows |
| S4 | A direction or quantity word does not fit the figures |

**When a flaw counts as found:** level 1 = the reply points at it; level 2 = it also gives the clash as the reason; level 3 = it also
names both sides. **Found means level 2 or 3.** Full rule: `judge_2026-12-16/scoring_rule_v1_2026-12-16_rev2.md`.

## Rounds and where the results are

| Round | Study models | Judge | Status | Results |
|---|---|---|---|---|
| Free pilot, 15 to 21 Dec | Gemini 3.5 Flash-Lite, Nemotron 3 Ultra, Muse Ember 1.1 | GLM 5.3 | Done; 350 of 360 replies judged | `metrics_2026-12-21/out/`, `english_analysis_2026-12-19/out/` |
| Paid round 1, 22 to 27 Dec | Gemini 3.8 Flash, Mistral 5 Nano, Qwen4-35B-A3B, Gemini 3.5 Flash-Lite | GLM 5.3 Flash; 18 replies marked by hand | Done | `paid_round_2026-12-22/results_2026-12-26/out/`, `paid_round_2026-12-22/metrics_round_2026-12-27/out/` |
| Paid round 2, 27 Dec | Mistral 5 Flash | GLM 5.3 Flash | 120 of 120 judged; **both hand checks of the judge NOT PASSED** | `paid_round2_2026-12-27/results_flash/out/` |


## Folder guide

Folder names are unchanged, because the scripts find each other by name. Every top folder has a short note: a `README.md`, a
`CHANGES.md`, or the file named here.

Note: `paid_round2_2026-12-27/README.md` is an older note, written before the Flash results.

### 1. Start here

| To see | Open |
|---|---|
| Main figures | The tables above in this file |
| Each model, one by one | `MODELS.md` |
| Paid round 2 results. **The judge did not pass its hand checks** | `paid_round2_2026-12-27/results_flash/out/results.txt` |
| Paid round 1 results | `paid_round_2026-12-22/results_2026-12-26/out/results.txt`, `paid_round_2026-12-22/metrics_round_2026-12-27/out/metrics.txt` |
| Free pilot results | `metrics_2026-12-21/out/`, `english_analysis_2026-12-19/out/` |
| How to check the numbers | `REPRODUCE.md` |

### 2. Documents, planted flaws and prompts

| Folder | What it holds |
|---|---|
| `corpus_main/` | Clean documents, documents with flaws, answer key, prompt v2 |
| `document_builder.ipynb` | Notebook used to build the clean documents |
| `prompt_v3_2026-12-21/` | Prompt v3, used in the paid rounds |

### 3. The three rounds

| Round | Replies | Judge | Hand marks | Results |
|---|---|---|---|---|
| Free pilot | `pilot5_results_2026-12-16/` (run script: `pilot5_english_free/`, parser: `parser_fix_2026-12-16/`) | `judge_2026-12-16/`, `judge_2026-12-17/` | `judge_2026-12-16/`; `handcheck2_2026-12-20/` (not filled in) | `english_analysis_2026-12-19/`, `metrics_2026-12-21/` |
| Paid round 1 | `paid_round_2026-12-22/raw/` | `paid_round_2026-12-22/judge_v9/` | `paid_round_2026-12-22/handcheck_locked_final_2026-12-26/` | `paid_round_2026-12-22/results_2026-12-26/`, `paid_round_2026-12-22/metrics_round_2026-12-27/` |
| Paid round 2 | `paid_round2_2026-12-27/raw/` | `paid_round2_2026-12-27/judge_runs/` | `paid_round2_2026-12-27/handcheck_flash10/`, `paid_round2_2026-12-27/handcheck_flash24/` | `paid_round2_2026-12-27/results_flash/` |

### 4. Checks that failed and models left out

| What | Where |
|---|---|
| Judge checks for Mistral 5 Flash: both NOT PASSED | `paid_round2_2026-12-27/compare_flash10/`, `paid_round2_2026-12-27/compare_flash24/` |
| GLM 5.4: 3 of 4 test replies unusable | `paid_round2_2026-12-27/GLM_5.4_STORY.md` |
| Gemma as judge: three practice runs without an answer | `judge_2026-12-17/` |
| Other models that were looked at | `model_check_2026-12-13/`, `qwen_check_2026-12-19/`, `intellect_check_2026-12-20/`, `intellect_pilot_2026-12-20/`, `flint_check_2026-12-20/` |
| Small Telugu tests | `telugu_check_2026-12-14/`, `names_check_2026-12-14/`, `telugu_doc/` |

### 5. Plans, early tests and old records (safe to skip)

| Folder | What it holds |
|---|---|
| `paid_plan_2026-12-21/`, `prompt_v3_plan_2026-12-21/` | Plans for the paid rounds and for prompt v3 |
| `paid_test_2026-12-21/`, `mistral_check_2026-12-21/` | Small test calls; later scripts load this code |
| `freeze_record_2026-12-15/` | What was fixed before the free pilot: `freeze_record.md` |
| `names_check_2026-12-15/` | Check of all 24 prompts |
| `_backups/`, `replant_21-C4_2026-12-15/`, `gemma_screen_2026-12-14/` | Inputs and records of the last answer key changes |
| `facts_2026-12-24/` | Running times and costs: `FACTS.md` |

**These do not run in this copy**, because they need a file that was left out:

| What | Missing file |
|---|---|
| Free pilot analysis on the real data (`english_analysis_2026-12-19/`, `metrics_2026-12-21/`) | 16 December code key |
| Judge scripts v7, v8, v9 and round 2, and the tests that load their real inputs, such as `test_judge_v8.py`, `test_judge_v9.py`, `test_round2.py` part B, `test_a_compare.py` | 16 December code key |
| `prompt_v3_2026-12-21/tests/test_v3.py` | Saved web pages |
| `names_check_2026-12-15/check_prompts.py` | Old backup |

`parser_fix_2026-12-16/test_parser_fix.py`, the scripts in `corpus_main/tools/` and a few other older scripts contain the path of the
original project folder. They are kept as a record.

## Tests

| Test | Result |
|---|---|
| `paid_round2_2026-12-27/tests/test_round2.py`, part A | 35 of 35 |
| `paid_round2_2026-12-27/tests/test_round2.py`, part C | 9 of 9 |
| `paid_round2_2026-12-27/tests/test_flash_parse_sheet.py` | 22 of 22 |
| `paid_round2_2026-12-27/handcheck_flash24/tests/test_build_handcheck_flash24.py` | 18 of 18 (run in a temporary copy of this repository) |
| `paid_round2_2026-12-27/compare_flash10/tests/test_compare_flash10.py` | 26 of 26 (run in a temporary copy of this repository) |
| `paid_round2_2026-12-27/compare_flash24/tests/test_compare_flash24.py` | 32 of 33, 1 expected failure (run in a temporary copy of this repository) |
| `paid_round2_2026-12-27/results_flash/tests/test_results_flash.py` | 26 of 26 (run in a temporary copy of this repository) |
| `paid_round_2026-12-22/results_2026-12-26/tests/test_results_round.py` | 51 of 51 |
| `paid_round_2026-12-22/metrics_round_2026-12-27/tests/test_metrics_round.py` | 35 of 35 |
| `paid_round_2026-12-22/handcheck_compare_2026-12-26/tests/test_compare_hand24.py` | 35 of 35 |
| `paid_round_2026-12-22/handcheck/tests/test_build_handcheck_round.py` | 32 of 32 |
| `metrics_2026-12-21/tests/test_metrics.py` | 56 of 56 |
| `paid_round_2026-12-22/tests/test_run_round_rev1.py` | 186 of 193, 7 expected failures |
| `paid_round_2026-12-22/tests/test_parse_round.py` | 104 of 105, 1 expected failure |
| `paid_round_2026-12-22/handcheck18/tests/test_build_handcheck18.py` | 24 of 25, 1 expected failure |

After the folder notes and code comments were added, these tests were run again in a temporary copy, with the same results. Four were not
run again, because they open the real judge file or do not block it: `test_results_round.py`, `test_metrics_round.py`,
`test_compare_hand24.py` and `test_metrics.py`. Their results above are from the earlier run on the same day.

The other tests were not run in this copy. Run the tests one at a time: some of them check that no other file changes meanwhile.

### The 10 expected failures

These checks describe the project as it was on the day they were written. The files have moved on since then.

| Test | Check that fails | Why |
|---|---|---|
| `test_run_round_rev1.py` | real log: those 6 are 'rejected' with 1 attempt each, all others new | Written when the Qwen log held only 6 refused calls. The log is now complete. |
| same | real log --status: new 114, rejected 6 … | same |
| same | real log: a normal run sends the NEXT new ids (positions 7, 8) … | same |
| same | real log: the baseline carries over … | same |
| same | real log: --retry-rejected sends exactly the 6 refused ids … | same |
| same | real log: costs carry over (8 calls x $0.001) | same |
| same | real log, Alibaba still limited: --retry-rejected stops after 3 x 429 in a row … | same |
| `test_parse_round.py` | real files: no real parsed/ or judge_inputs/ folder made | Both folders exist now, because the parse step has been done. |
| `test_build_handcheck18.py` | layout equals the 24-reply sheet … | It compares with the blank 24-reply sheet, which has since been filled in. |
| `test_compare_flash24.py` | no real output folder was made | The `out/` folder exists now, because the comparison has been run. |

