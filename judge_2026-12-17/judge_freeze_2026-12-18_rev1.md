# Judge freeze (18 December 2026)

The judge for the study is decided. This file records everything about it. Nothing listed here changes after today.

Revision 1, 18 December 2026: adds section 8 (the main-run script v5, its 360 messages and the sealing rules). Sections 1-7 are unchanged from `judge_freeze_2026-12-18.md`, which is kept.

## 1. Judge model

- Model: `z-ai/glm-5.3:free` (OpenRouter, free).
- Provider: Decart, quantisation fp4 (endpoint tag `decart/fp4`). Pinned: `provider.order = ["decart"]`, `allow_fallbacks = false`, `require_parameters = true`. No other provider and no other model is ever used.
- Decart must show status 0 in the public endpoints list when a run starts, or the run does not start.
- The serving provider and model are checked on every reply. A reply from anything other than Decart / GLM-5.3 stops the run.

## 2. Request settings (every call the same)

- Temperature 0.
- JSON output: `response_format = {"type": "json_object"}`.
- Max output tokens: 65,536 (Decart's limit is 943,718).
- No seed. Nothing else set (no top_p, no reasoning setting).
- Request timeout 1,800 seconds.

## 3. What the judge is sent

- **System message:** `judge_2026-12-16/judge_instructions_v1.txt`, exactly as saved, unchanged.
  SHA-256 `d022b766b202ea6ddd2900d9ba324fd1519172cd2aee341deb01c1254b216969`.
- **The one added line.** The user message starts with this heading line:
  `PLANTED FLAWS (use these ids in your JSON: F1, F2, F3, F4)`
  The words "use these ids in your JSON: F1, F2, F3, F4" are not in the instructions. They were added because the instructions say only "<flaw id>" and the judge is shown F1 to F4, not study ids.
  Note: `note_added_id_line_2026-12-17.md`, SHA-256 `965108600d73dbc80c62fa443061ae1f758401eba93a20aa0480122da4ee7ab0`.
- **Clash sentences:** `judge_2026-12-16/clash_sentences_v1_APPROVED.json`, SHA-256 `f80117f41ba974d5bc4113bcb8fced3f837ea63af40dd463484f03a4f32c23f8`.
- Then, per flaw F1 to F4: changed sentence, other sentence (or "same sentence"), clash sentence; then the reply's numbered problem list ("(no problems listed)" if it has none).
- Never in a message: study flaw ids, slot names, model names, language, replica, reply codes, call ids, hand marks. A leak check runs on every message before any call.

## 4. Code

| What | File | SHA-256 |
|---|---|---|
| Script (v3) | `run_judge_2026-12-17_v3.py` | `3726f168eb62da87198e2392505cde9c65d6ee826a03ea0ad739cb53e52f3c9b` |
| Settings (v3) | `judge_config_2026-12-17_v3.json` | `25641f5827a7a67dd65a85d8eefc8be9ac7671dffd97b21a1376c8ea976507c4` |
| Messages builder | `build_jobs()` in the v3 script, lines 100-140 exactly (CRLF, 2,598 bytes) | `b085e873a0038a2dd088d6fe5b18a4f5fcc23f30fa117277ba6f4cf969e9e805` |
| Builder output, 20 practice messages | `dryrun/messages.jsonl` | `8d45ec2733dfbd4d217a08e747058332093b8049026f53bde0a1a535e202ec5c` |
| Output checker | `judge_2026-12-16/validate_judge_output.py` | `5773aca974820088854f6a3c58ad0dfd656bee8d195d41a33d0d235f15973cf6` |
| Scoring rule | `judge_2026-12-16/scoring_rule_v1_2026-12-16_rev2.md` | see `hashes_2026-12-17.csv` |

## 5. Limits

- OpenRouter free models: 18 requests a minute, 1,000 a day, shared by all free models. Every attempt counts (rolling 24 hours, counted from the attempts files).
- One call at a time.

## 6. Failure rules

- A technical failure (HTTP error, timeout, 429, empty reply) is retried **once** only. After a 429 the retry waits for Retry-After (or 60 seconds); otherwise 20 seconds.
- A reply is never retried because its content is bad. Invalid JSON is recorded as `invalid_json` and not re-sent.
- 3 failed calls in a row stop the judge. The model is never swapped.
- Spend is read before the run, after every 10 answered calls and at the end. It must be 0 and not rising, or everything stops for good (`ALARM_STOP.json`).
- No change to the instructions, ever. Keys are never printed or saved.

## 7. Practice-set result (GLM-5.3, 17 December 2026, `practice_run_4/`)

- 20 of 20 replies judged, all valid. 21 attempts (one 429, retried once, then OK). Spend 0.
- L1: 80 of 80 agree (100.0%).
- **L2: 79 of 80 agree (98.8%), Cohen's kappa 0.971**; agreement on TRUE cases 0.991.
- L3: 79 of 80 agree (98.8%).
- One disagreement: reply R-PWKU, flaw F2 (28-L1), hand mark 1, judge level 3 (judge used problem 4).
- Files: `practice_run_4/practice_compare_2026-12-17.csv` (`4992bb08...`), `practice_run_4/practice_disagreements_2026-12-17.csv` (`4d804e2b...`).

## 8. Main run on the 360 pilot replies (added in revision 1)

| What | File | SHA-256 |
|---|---|---|
| Main-run script (v5) | `run_judge_2026-12-18_v5.py` | `55f20fe27a2bb19de25e997c8f76a8ef3412dbb769921498a639b75bc217041d` |
| Differences v3 to v5 | `diff_v3_v5_2026-12-18.txt` | `30e09a98e3b2e84e2a2d627446de025cb6b0ff82336eece85e2dc2a23f593cdc` |
| The 360 judge messages (dry run) | `judge_pilot_run1/dryrun/messages.jsonl` | `d862eedfb7ecb812ca3a2b35fc2cc9556d8e06bcd7dd29a7576488224de0a963` |

- v5 reads `judge_config_2026-12-17_v3.json` unchanged and builds each message with the same lines as v3's builder. The 20 practice messages rebuilt by v5 are byte-identical to `dryrun/messages.jsonl` (`8d45ec27...`).
- `--run` refuses unless the messages it builds equal `judge_pilot_run1/dryrun/messages.jsonl` exactly, the model is `z-ai/glm-5.3:free` and the folder is `judge_pilot_run<N>`.
- Run folder: `judge_pilot_run1/`.

### Sealing rules

- The screen shows only: input hash checks, the Decart endpoint status, spend checks, call counts (progress lines), each technical failure by position number (for example "reply #37/360: http_error 429; retrying ONCE"), and the reason if the run stops.
- The screen never shows TRUE/FALSE, problem numbers, hit rates, checker error text or any per-reply result.
- Results go only to `judge_pilot_run1/calls.jsonl` (attempt times to `attempts.jsonl`, spend checks to `spend_checks.jsonl`).
- No report is written.
- `--compare` is refused in v5.
