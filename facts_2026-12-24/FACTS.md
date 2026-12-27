# FACTS, 2026-12-24

All numbers come from saved files in this project. All times are UTC. "Refused" = an attempt that got an error code
instead of a reply. Judge answers were not opened: only times, statuses and error codes were read.

## 1. Free English pilot, 15 Dec
Times: `pilot5_english_free/run_times_2026-12-15.txt`. Attempts: `pilot5_english_free/attempts.jsonl`.
Seconds and error codes: `pilot5_english_free/calls.jsonl`.
- Start 18:43:22, end 20:12:10. Total **1 h 28 min 48 s**.
- The three models ran at the same time.

| Model | Attempts | Retried | Mean seconds | Longest |
|---|---|---|---|---|
| Gemini 3.5 Flash-Lite | 127 (120 + 7) | 7 (all 503, no 429) | 3.8 | 17.8 |
| Nemotron 3 Ultra | 120 | 0 | 85.4 | 203.0 |
| Muse Ember 1.1 | 120 | 0 | 131.3 | 258.3 |

- All 360 replies arrived. Seconds are for the attempt that gave the reply.

## 2. Free judge runs, 17 to 19 Dec
Source: `attempts.jsonl`, `calls.jsonl` and `spend_checks.jsonl` in each folder under `judge_2026-12-17/`.
- 16 Dec: no run folder and no judge calls in the files (only preparation in `judge_2026-12-16/`).

| Folder | Judge | Start | End | Attempts | Answered | Refused |
|---|---|---|---|---|---|---|
| practice_run | Gemma (OpenRouter) | 17 Dec 08:46:13 | 08:49:15 | 6 | 0 | 6 x 429 |
| practice_run_2 | Gemma (Google) | 17 Dec 08:57:18 | 09:01:58 | 6 | 0 | 6 x 503 |
| practice_run_3 | Gemma (Google) | 17 Dec 12:00:12 | 12:02:23 | 6 | 0 | 6 x 503 |
| practice_run_4 | GLM-5.3 | 17 Dec 12:16:27 | 12:26:20 | 21 | 20 | 1 x 429 |
| judge_pilot_run1 | GLM-5.3 | 18 Dec 13:13:15 | 19 Dec 17:19:27 | 404 | 350 | 54 x 429 |
| **Total** | | | | **443** | **370** | **61 x 429, 12 x 503, other 0** |

- judge_pilot_run1 had four sessions:
  - 18 Dec 13:13:15 to 16:47:09: 334 answered, 45 refused
  - 18 Dec 18:05:29 to 18:13:23: 16 answered, 3 refused
  - 19 Dec 15:30:38 to 15:30:40: 0 answered, 3 refused (retry)
  - 19 Dec 17:19:25 to 17:19:27: 0 answered, 3 refused (retry)
- 10 of its 360 replies never got an answer.

Hours lost:
- **Certain, inside the runs: 848 s = about 0.24 h.** This is run time minus the time of answered calls. It includes a few
  seconds of spend checks. (182 + 280 + 131 + 7 + 229 + 15 + 2 + 2 s; same files)
- **Possible, between runs: three gaps, 8 h 37 min 44 s together.** The files do not say how much of each gap was the
  provider and how much was a person's choice.
  - 17 Dec 08:46:13 to 12:16:27 = 3 h 30 min 14 s. GLM's provider showed status -2 ("NOT STARTED") at the start
    (`run_stdout_gemma_2026-12-17.txt`).
  - 18 Dec 09:24:05 to 13:13:15 = 3 h 49 min 10 s. Status -2 at the dry run
    (`judge_pilot_run1/dryrun/dry_run_stdout_2026-12-18.txt`, time from `dryrun/spend_checks.jsonl`).
  - 18 Dec 16:47:09 to 18:05:29 = 1 h 18 min 20 s. The run had stopped after three failed replies in a row.
- **Both together: at most about 8.7 h** (8 h 37 min 44 s + 255 s; the first 593 s of the 848 s lie inside the first gap).
- Not counted: the gaps before the two retries on 19 Dec (21 h 17 min 15 s and 1 h 48 min 45 s). Why they were that long:
  not in the files.

## 3. Third-model tests, 20 Dec
| Test | Start | End | Time | Waits | Source |
|---|---|---|---|---|---|
| intellect-4 check, English + Telugu | 08:37:46 | 08:39:49 | 2 min 03 s | 0 | `intellect_check_2026-12-20/calls_log.jsonl` |
| intellect-4 Telugu retry | 09:04:17 | 09:04:18 | 1 s | 0 | `intellect_check_2026-12-20/te_retry_calls_log.jsonl` |
| intellect-4 Telugu, patient run | 09:44:01 | 09:47:15 | 3 min 14 s | 0 | `intellect_check_2026-12-20/te_patient_calls_log.jsonl` |
| intellect-4 pilot | 10:14:21 | 12:16:45 | 2 h 02 min 24 s | 16 | `intellect_pilot_2026-12-20/run_stdout_2.txt` |
| flint | 17:19:29 | 18:10:20 | 50 min 51 s | 0 | `flint_check_2026-12-20/run_stdout.txt` |

- intellect-4 total: 7,662 s = **2 h 07 min 42 s**. flint total: **50 min 51 s**. Both: 10,713 s = **2 h 58 min 33 s**.
- The 16 waits: 30, 60, 120, 240, 480, 900, 900, 900 s, then the same eight again. Sum 2 x 3,630 = 7,260 s = **2 h 01 min**.
- After those 2 hours the intellect-4 pilot had 1 of 120 replies.
- flint had no waits, but its two calls were slow: 1,247.6 s (answered) and 1,802.3 s (empty reply)
  (`flint_check_2026-12-20/calls_log.jsonl`).
- A flint start at 14:24:59 refused itself (`flint_check_2026-12-20/run_stdout_refused_1.txt`). Not counted.

## 4. Paid English round, 22 and 23 Dec
Source: `paid_round_2026-12-22/logs/<model>.jsonl` (one file per model). 120 answered calls each.

| | Qwen4 | Mistral 5 Nano | Gemini 3.8 Flash | Gemini 3.5 Flash-Lite |
|---|---|---|---|---|
| Time running (all sessions) | 1 h 48 min 23 s (6 sessions) | 1 h 14 min 15 s (2) | 1 h 10 min 01 s (2) | 3 min 32 s (1) |
| First start to last end | 28 h 09 min 51 s | 1 h 19 min 24 s | 1 h 26 min 16 s | 3 min 32 s |
| Mean seconds per call | 51.64 | 36.93 | 33.73 | 1.04 |
| Longest call, seconds | 136.73 | 87.32 | 75.97 | 3.18 |
| Mean thinking tokens | 4,354.2 | 9,774.1 | 4,547.4 | 0 |
| 429 refusals | 11 | 0 | 0 | 0 |
| Cost, $ | 0.241605 | 0.390197 | 2.332492 | 0.125945 |

- Seconds and tokens are for the answered calls only.
- Cost check: 0.241605 + 0.390197 + 2.332492 + 0.125945 = 3.090239. Unrounded sum: **$3.090240. Matches the stated $3.09**
  (`paid_round_2026-12-22/CHANGES.md`).
- Nano's cost is worked out from tokens. The other three are the costs OpenRouter reported.

## 5. More languages: 3 main-study models, 120 calls each
Main-study models: Qwen4, Mistral 5 Nano, Gemini 3.8 Flash (role "study" in `paid_round_2026-12-22/round_config_rev1.json`).
Tokens and seconds: the logs of question 4. Prices: `paid_round_2026-12-22/CHANGES.md`.

Cost of one language (M = 1 million tokens):
- Gemini: 225,675 in x $0.75/M + 576,863 out x $3.75/M = 0.169256 + 2.163236 = **$2.332492**
- Nano: 261,400 in x $0.105/M + 1,209,168 out x $0.30/M = 0.027447 + 0.362750 = **$0.390197**
- Qwen: 82,803 new in x $0.06/M + 186,624 cached in x $0.003/M + 655,770 out x $0.36/M
  = 0.004968 + 0.000560 + 0.236077 = **$0.241605**
- One language: 2.332492 + 0.390197 + 0.241605 = **$2.96**
- Four languages: 2.964294 x 4 = 11.857176 = **$11.86**

Time (one model after another; the paid runner refuses a second run at the same time, `paid_round_2026-12-22/CHANGES.md`):
- Calls only (120 x mean seconds): Qwen 6,196.9 + Nano 4,431.6 + Gemini 4,047.2 = 14,675.7 s = **4 h 04 min 36 s**
- With checks and restarts, as in the round: 6,503 + 4,455 + 4,201 = 15,159 s = **4 h 12 min 39 s**
- Four languages: 14,675.7 x 4 = 58,702.8 s = **16 h 18 min 23 s**; with checks and restarts 15,159 x 4 = 60,636 s =
  **16 h 50 min 36 s**
- Not included: days lost to 429 refusals. Qwen's 120 replies were spread over 28 hours.

Warning: this uses English token counts, as asked. Paid-model token counts for other languages: not in the files. A language
that needs more tokens costs more and takes longer.

## 6. Mistral 5 Nano, all runs
Price: $0.105/M in, $0.30/M out (`paid_test_2026-12-21/paid_test_rev1.py`). No balance was looked at.

| Run | Tokens in | Tokens out | Cost, $ | Source |
|---|---|---|---|---|
| Check C, 21 Dec | 20 | 42 | 0.000015 | `mistral_check_2026-12-21/check_C_log.jsonl` |
| Paid test, 22 Dec | 2,115 | 12,617 | 0.004007 | `paid_test_2026-12-21/logs/mistral-5-nano.jsonl` |
| Paid round, 22 Dec | 261,400 | 1,209,168 | 0.390197 | `paid_round_2026-12-22/logs/mistral-5-nano.jsonl` |
| **Total** | **263,535** | **1,221,827** | **0.394219** | |

- All tokens: 263,535 + 1,221,827 = **1,485,362**. Thinking tokens are part of "out".
- Money: 263,535 x 0.105/M + 1,221,827 x 0.30/M = 0.027671 + 0.366548 = **$0.394219, about $0.39**
- One more call (check C, first try) got a 400 error. Its token use: not in the files.
- 30,720 of the paid-round input tokens were cached. They are counted at full price here, so the real bill may be slightly lower.

## 7. First free-pilot call to last judge retry
- First call: 15 Dec 18:43:23 (`pilot5_english_free/attempts.jsonl`)
- Last retry: 19 Dec 17:19:26 (`judge_2026-12-17/judge_pilot_run1/attempts.jsonl`)
- **3 days 22 h 36 min 03 s = 3.94 days**, touching 5 calendar dates (15 to 19 Dec).
