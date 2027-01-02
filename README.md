# Can language models find planted flaws in business documents?

Code, data and results of the English pilot rounds. The main study runs have not started yet.

[MODELS.md](MODELS.md) follows each model one by one: what it was used for, its settings, replies, results and problems.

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
| GLM 5.4 run, 28 to 29 Dec | GLM 5.4 (strict JSON format off) | GLM 5.3 Flash | 120 of 120 judged; **hand check of the judge passed narrowly (kappa 0.715)** | `results_glm54_2026-12-29/out/` |

## GLM 5.4 in short

GLM 5.4 first failed most of its test calls. The strict JSON format setting was the likely reason, so it was switched off for this model.

| Step | Service | Strict JSON format | Usable replies |
|---|---|---|---|
| First tests, 27 Dec | Mistral | On | 1 of 4 |
| Second test, 27 Dec | OpenRouter (run by Z.ai) | On | 3 of 3 |
| Third test, 28 Dec | Mistral | **Off** | 6 of 6 |
| **Full run, 28 Dec** | Mistral | **Off** | **120 of 120** |

- **The full run is finished:** 24 documents, 5 replies each. It lists 521 problems, took 3 hours 53 minutes and cost $5.82 (worked out from
  the tokens).
- **Results, 29 December:** average score 18.24 out of 20. It found 424 of the 480 planted flaws (recall 88.3%), with precision 84.8% and
  F1 86.5%.
- **The judge check passed narrowly:** kappa 0.715 on 24 replies (96 flaws) marked by hand. The rule was at least 0.70.
- **Same model family:** the judge (GLM 5.3 Flash) and GLM 5.4 are from the same family. We did not test whether this affects the result.
- **One difference from the other models:** GLM 5.4 ran with the strict JSON format off. The other models of the paid rounds had it on.

The last three points must be stated with every GLM 5.4 result. Judging and hand check: `glm54_judging_2026-12-28/`. Results, beside the
other five paid models: `results_glm54_2026-12-29/out/results.txt`.

The whole story: `paid_round2_2026-12-27/GLM_5.4_STORY.md`. Settings and files: [MODELS.md](MODELS.md#glm-54).


## Folder guide

Folder names are unchanged, because the scripts find each other by name. Every top folder has a short note: a `README.md`, a
`CHANGES.md`, or the file named here.

Note: `paid_round2_2026-12-27/README.md` is an older note, written before the Flash results.

### 1. Start here

| To see | Open |
|---|---|
| Main figures | The results table of each model in `MODELS.md` |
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

**GLM 5.4 (27 to 29 December), in the order it was done**

| Folder | What it holds |
|---|---|
| `glm54_openrouter_test_2026-12-27/` | 3 test calls through OpenRouter: plan, script, requests, replies, log, report |
| `count_fix_2026-12-27/` | New counting script: also counts problems that are written on one line. The GLM 5.4 replies were read with this script; the earlier reported results did not use it |
| `glm54_format_check_2026-12-28/` | Why the first tests failed (`CHECK_AND_PLAN.md`), and 6 test calls with the strict format off |
| `glm54_mistral_run_2026-12-28/` | The full run: plans, scripts, 120 requests and replies, log. `run_glm54_mistral_rev1.py` made the run; `run_glm54_mistral.py` is an older version that was never used |
| `glm54_judging_2026-12-28/` | Judge inputs and answers, the 24 hand-marked replies, and the judge check (`compare_glm24/`). Note: `NOTE.md`, written before the results were opened |
| `results_glm54_2026-12-29/` | Results of GLM 5.4, with a table beside the other five paid models: `out/results.txt` |

### 4. Checks that failed and models left out

| What | Where |
|---|---|
| Judge checks for Mistral 5 Flash: both NOT PASSED | `paid_round2_2026-12-27/compare_flash10/`, `paid_round2_2026-12-27/compare_flash24/` |
| GLM 5.4, first tests: 3 of 4 replies unusable (solved later) | `paid_round2_2026-12-27/GLM_5.4_STORY.md` |
| Gemma as judge: three practice runs without an answer | `judge_2026-12-17/` |
| Other models that were looked at | `model_check_2026-12-13/`, `qwen_check_2026-12-19/`, `intellect_check_2026-12-20/`, `intellect_pilot_2026-12-20/`, `flint_check_2026-12-20/` |
| Small Telugu tests | `telugu_check_2026-12-14/`, `names_check_2026-12-14/`, `telugu_doc/` |
| Language trial: GLM 5.4 on 4 documents in Telugu, German, Arabic and Spanish, one reply each. Trial, not main data | `trial_languages_2026-12-30/` (start with its `README.md`), `translations_trial_2026-12-30/telugu/` |

### 5. Plans, early tests and old records (safe to skip)

| Folder | What it holds |
|---|---|
| `paid_plan_2026-12-21/`, `prompt_v3_plan_2026-12-21/` | Plans for the paid rounds and for prompt v3 |
| `paid_test_2026-12-21/`, `mistral_check_2026-12-21/` | Small test calls; later scripts load this code |
| `freeze_record_2026-12-15/` | What was fixed before the free pilot: `freeze_record.md` |
| `names_check_2026-12-15/` | Check of all 24 prompts |
| `_backups/`, `replant_21-C4_2026-12-15/`, `gemma_screen_2026-12-14/` | Inputs and records of the last answer key changes |
| `facts_2026-12-24/` | Running times and costs: `FACTS.md` |

## These do not run in this copy

Each one needs a file that was left out. **All reported study results are still here.** "Reason" is what the project records say; where
they say nothing, the table says so.

| Missing file | What it is | Reason it was left out | What cannot run | Are the results still here? |
|---|---|---|---|---|
| `judge_2026-12-16/handmark_code_key_2026-12-16.csv` ("16 December code key") | List that links the codes on the hand-marking sheets (80 replies) to the replies, and so to the models | Recorded: some of those marks are not finished. 50 of the 60 replies on the test sheet are still unmarked. (Our explanation: the key would show the marker which model wrote them) | The free pilot analysis on the real data (`english_analysis_2026-12-19/`, `metrics_2026-12-21/`). The judge scripts v7, v8, v9 and round 2. Tests that load their real inputs: `test_judge_v8.py`, `test_judge_v9.py`, `test_round2.py` part B, `test_a_compare.py`. Also `pick_handcheck_2026-12-19.py` | **Yes.** Results in both `out/` folders. Judge answers in `judge_2026-12-17/judge_pilot_run1/`, `paid_round_2026-12-22/judge_v9/runs/` and `paid_round2_2026-12-27/judge_runs/` |
| `paid_plan_2026-12-21/public_pages/` | Saved web pages of OpenRouter and Mistral with the limits and prices of the models | **Not recorded.** The records only list them as left out | `prompt_v3_2026-12-21/tests/test_v3.py` | **Yes.** Test output (192 of 192) in `prompt_v3_2026-12-21/tests/`, page hashes in `paid_plan_2026-12-21/hashes_2026-12-21.csv` |
| `_backups/study_config_2026-12-14_before_name_change/` | The prompt before the names of the marking criteria were changed | Recorded only as a group: "old versions and duplicates" | `check_prompts.py` in `names_check_2026-12-14/` and in `names_check_2026-12-15/` | **Yes.** `check_prompts_stdout.txt` in both folders |
| `pilot5_english_free/calls.jsonl` | The 360 replies of the free pilot (44 MB) | Recorded only as a group: "old versions and duplicates". The same file is in `pilot5_results_2026-12-16/` | `count_fix_2026-12-27/check_saved_replies.py`. It runs if you copy the file from `pilot5_results_2026-12-16/` | **Yes.** Output in `count_fix_2026-12-27/tests/` |
| `corpus_main/tools/candidate_flaws_batch1_BUS-05_to_BUS-10_v4.csv` | Old list of possible flaws | Recorded: it was retired and replaced by v5 | `corpus_main/flaw_build/check_candidates.py` | **Partly.** The first report is here, the later one (v4) is not. Both are checks from the planning of the flaws, not study results |
| `judge_2026-12-16/clash_sentences_v1_DRAFT.json` | Draft of the sentences that say what does not fit | Recorded only as a group: "old versions and duplicates". The approved version is here | `judge_2026-12-16/build_judge_prep.py` | **Yes.** All its outputs except the code key |
| `corpus_main/tools/pick_sim.py` | Helper script for choosing company filings | **Not recorded** | `corpus_main/tools/replace_doc.py` | **Yes.** The final documents are in `corpus_main/` |
| `.env` | The API keys | Recorded: it must never be added to git | Every script that sends new model calls | **Yes.** All replies used in the results are saved |
| `translations_trial_2026-12-30/`: `german/`, `arabic/`, `spanish/` | The translated documents of the language trial | Not added yet | `trial_run.py`, `trial_run_ar04.py`, `trial_parse.py` and `tests/test_trial.py` in `trial_languages_2026-12-30/` | **Yes**, in `trial_languages_2026-12-30/out/`. The document texts are inside `trial_languages_2026-12-30/requests/` |

- The reasons marked "recorded" come from an earlier version of this README (27 December 2026, still in the git history), from `REPRODUCE.md`
  and from a note inside `check_candidates.py`.
- Two more keys were left out: `handcheck2_code_key_2026-12-20.csv` and `spot_check_key.csv`. Those sheets are not filled in. No script needs
  the two keys as input.
- `parser_fix_2026-12-16/test_parser_fix.py`, `replant_21-C4_2026-12-15/`, the scripts in `corpus_main/tools/` and a few other older scripts
  contain the path of the original project folder. They are kept as a record.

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
| `glm54_judging_2026-12-28/tests/test_glm54_judging.py` | not run in this copy (34 of 34 in the original project folder) |
| `glm54_judging_2026-12-28/compare_glm24/tests/test_compare_glm24.py` | not run in this copy (37 of 37 in the original project folder) |
| `results_glm54_2026-12-29/tests/test_results_glm54.py` | not run in this copy (21 of 21 in the original project folder) |
| `glm54_openrouter_test_2026-12-27/tests/test_glm54.py` | 78 of 79, 1 expected failure |
| `count_fix_2026-12-27/tests/test_parse_reply_v3b.py` | 56 of 56 |
| `glm54_format_check_2026-12-28/tests/test_mistral_noformat.py` | 62 of 63, 1 expected failure |
| `glm54_mistral_run_2026-12-28/tests/test_run_glm54_mistral_rev1.py` | 280 of 281, 1 expected failure |
| `glm54_mistral_run_2026-12-28/tests/test_run_glm54_mistral.py` (older version) | 93 of 94, 1 expected failure |

The last five were run on 28 December 2026 in a temporary copy of this repository. Their expected failures are one and the same check: "no
run/ made" or "no logs/ made". It fails because the real runs have been done since. Without those run folders, all checks passed.

After the folder notes and code comments were added, these tests were run again in a temporary copy, with the same results. Four were not
run again, because they open the real judge file or do not block it: `test_results_round.py`, `test_metrics_round.py`,
`test_compare_hand24.py` and `test_metrics.py`. Their results above are from the earlier run on the same day.

The other tests were not run in this copy. Run the tests one at a time: some of them check that no other file changes meanwhile.

### The 10 expected failures of the older tests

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

