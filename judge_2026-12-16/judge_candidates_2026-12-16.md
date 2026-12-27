# Possible free judge models (16 December 2026)

This is a read-only list built from files already in the project. No model calls, no network, no .env. It does not choose a judge.

## Sources used

- `model_check_2026-12-13/openrouter_models_free.json`: OpenRouter models priced 0/0, fetched 2026-12-13 18:13. **No model list dated 12 December exists in the project.** This 13 December list is the closest.
- `model_check_2026-12-13/openrouter_candidates_detail.json` (fetched 2026-12-13 18:14). It holds provider details for the **paid** versions only, so it says nothing about the free endpoints.
- `model_check_2026-12-13/openrouter_key_info.json`: free-model daily requests 1,000 (`is_free_tier` false).
- `model_check_2026-12-13/google_models.json`: the models the AI Studio key could list on 2026-12-13. It gives token limits only. It does not say which models are free, their rate limits, or whether they support JSON.
- `pilot5_english_free/rate_limits.json`: gemini-3.5-flash-lite free tier is 15/min, 500/day, with no billing attached (entered by the user on 2026-12-14).
- `pilot5_english_free/run_config.json`: OpenRouter 20/min (note), 1,000/day, shared by all OpenRouter free models. Every attempt counts, and a day means any rolling 24 hours.
- `pilot4/gemma_client.py`: Google's pricing page, read 2026-11-21, lists Gemma 4 as "Free of charge" on the free tier.
- `pilot4/call_plan.md`: Google does not publish Gemma 4 free-tier limits.
- `pilot3/STATUS.md`: gemini-3.5-flash hit a 20/day quota (429) on 2026-11-18.
- `model_check_2026-12-13/gemini-3.5-flash_real_raw.json`: asked for gemini-3.5-flash, but the reply reports modelVersion gemini-3.6-flash.

## Candidates

"JSON" means the files list `response_format` (JSON mode) or `structured_outputs` (JSON schema) for that model. For OpenRouter this comes from the free model's entry in the 13 December list. Max output is the model's or the provider's limit as the files give it.

| # | Model id | Developer | Route | Limits in the files | Max output | JSON in the files | Same developer as a study model | Screened the flaws |
|---|---|---|---|---|---|---|---|---|
| 1 | meta/muse-ember-1.1:free | Meta | OpenRouter | 20/min, 1,000/day (shared) | 524,288 (131,072 set for the Meta pin) | JSON mode yes, schema yes | **Yes: it IS a study model** | No |
| 2 | nvidia/nemotron-3-ultra-550b-a55b:free | Nvidia | OpenRouter | 20/min, 1,000/day (shared) | 65,536 | No / no | **Yes: it IS a study model** | No |
| 3 | nvidia/nemotron-3.5-super-vl:free | Nvidia | OpenRouter | 20/min, 1,000/day (shared) | 131,072 | Yes / yes | **Yes (Nvidia)** | No |
| 4 | nvidia/nemotron-3.5-lightning:free | Nvidia | OpenRouter | 20/min, 1,000/day (shared) | 65,536 | No / no | **Yes (Nvidia)** | No |
| 5 | nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free | Nvidia | OpenRouter | 20/min, 1,000/day (shared) | 65,536 | No / no | **Yes (Nvidia)** | No |
| 6 | google/gemma-4-31b-it:free | Google | OpenRouter | 20/min, 1,000/day (shared) | 32,768 | Yes / no | **Yes (Google)** | **Yes: this model** |
| 7 | google/gemma-4-26b-a4b-it:free | Google | OpenRouter | 20/min, 1,000/day (shared) | 32,768 | Yes / no | **Yes (Google)** | Same family as the screener |
| 8 | recursive/flint-v1.1:free | Recursive | OpenRouter | 20/min, 1,000/day (shared) | 235,929 | Yes / no | No | No |
| 9 | ~recursive/flint-latest:free | Recursive | OpenRouter | 20/min, 1,000/day (shared) | 235,929 | Yes / no | No | No |
| 10 | liquid/lfm-3-1.7b:free | Liquid | OpenRouter | 20/min, 1,000/day (shared) | 8,192 | Yes / yes | No | No |
| 11 | scaledown/toolcall:free | ScaleDown | OpenRouter | 20/min, 1,000/day (shared) | 900,000 | No / no | No | No |
| 12 | google/lyria-3-pro-preview, google/lyria-3-clip-preview | Google | OpenRouter | 20/min, 1,000/day (shared) | 65,536 | Yes / no | Yes (Google) | No |
| 13 | openrouter/free | (router, random model) | OpenRouter | 20/min, 1,000/day (shared) | not in the files | Yes / yes | Could be any | Could be any |
| 14 | gemini-3.5-flash-lite | Google | AI Studio | 15/min, 500/day (12 and 450 set with a margin) | 65,536 | not in the files | **Yes: it IS a study model** | No |
| 15 | gemini-3.5-flash | Google | AI Studio | 20/day (quota hit 2026-11-18); per minute not in the files | 65,536 | not in the files | **Yes (Google)** | No |
| 16 | gemma-4-31b-it | Google | AI Studio | not in the files (Google does not publish them) | 32,768 | not in the files | **Yes (Google)** | **Yes: this model** (Gemma screen, pilot 4 judge) |
| 17 | gemma-4-26b-a4b-it | Google | AI Studio | not in the files | 32,768 | not in the files | **Yes (Google)** | Same family as the screener |

The other text models the AI Studio key could list on 13 December are all Google: Gemini 2.5, 3.x, 3.6/3.7/3.8 Flash, Gemini 4 and the "latest" aliases. The project has no billing account, so any call there would be free tier. But **whether each one has a free quota, and what its limits are, is not in the files.** They are not counted as candidates here.

Only two developers outside Google, Nvidia and Meta appear: Recursive (rows 8 and 9) and Liquid (row 10). ScaleDown (row 11) cannot write text.

## Too small or unsuitable (from the files only)

- **Rows 1, 2 and 14 are study models.** Each would judge its own replies.
- **Row 6 and row 16 are the flaw screener** (gemma-4-31b-it), which also judged pilot 4. **Rows 7 and 17** are the same Gemma 4 family from the same developer.
- **Row 9 (flint-latest):** the file says it "always redirects to the latest model in the Flint family". So the version is not fixed, which breaks the rule of one fixed model version.
- **Row 10 (lfm-3-1.7b):** only 1.7B parameters and 8,192 max output, with a mandatory reasoning step that uses part of that output. The file also says "Prompts and outputs may be retained and used". Too small.
- **Row 11 (toolcall):** the file says it "never generates text or content: it only returns the tool" call. It cannot give the JSON reply in the required form.
- **Row 12 (Lyria):** a music-generation model. The file says songs are priced at $0.08 per song and clips at $0.04 per clip, so it is not really free.
- **Row 13 (openrouter/free):** the file says it "selects free models at random". There is no single fixed judge model.
- **Row 15 (gemini-3.5-flash):** on 13 December it answered as gemini-3.6-flash (a silent alias), so its version is not fixed. 20/day is also very slow.
- **Row 8 (flint-v1.1):** the file describes it as a coding-agent model with about 2.5B active parameters out of 39.8B, and reasoning is mandatory. This is a small active size, and the files show no use of it on this kind of task. Its JSON schema support is "no" (JSON mode only).
- **Rows 4 and 5 (Nemotron 3.5 Lightning, Nemotron 3 Nano Omni):** 3B active parameters out of 30B. The Nano Omni file calls it a "perception and context sub-agent". Neither lists JSON mode. Both are small, and both are from a study developer (Nvidia).
- **Row 3 (Nemotron 3.5 Super VL):** 12B active out of 120B, with JSON mode and schema. It is not small by these files' standards, but it is from Nvidia, a study developer.
- Free OpenRouter endpoints: the files have **no per-provider details** (provider, quantization, uptime) for the free versions. They have these only for the paid versions.
- **Temperature 0:** OpenRouter rows 1–10 and 12–13 list `temperature` as a supported setting, and row 11 does not. Models with mandatory reasoning (rows 1, 8, 9 and 10) may not honour it; the files do not say. For AI Studio the files give each model's temperature range, and 0 is not excluded.

## How long the calls would take

Days = calls ÷ daily limit, rounded up. The per-minute limit never decides the length (1,000 calls at 20/min take about 50 minutes). The figures assume no failed attempts and nothing else using the same quota. On OpenRouter, **all free models share the one 1,000/day limit**, every attempt counts, and a day means any rolling 24 hours.

| Route / model | Daily limit in the files | 360 calls | 720 calls | 1,800 calls | 3,600 calls |
|---|---|---|---|---|---|
| Any OpenRouter free model (rows 1–13) | 1,000 (shared) | 1 day | 1 day | 2 days | 4 days |
| gemini-3.5-flash-lite (AI Studio) | 500 (450 with the margin used in the pilot) | 1 day | 2 days | 4 days | 8 days |
| gemini-3.5-flash (AI Studio) | 20 | 18 days | 36 days | 90 days | 180 days |
| gemma-4-31b-it / gemma-4-26b-a4b-it (AI Studio) | not in the files | cannot work out | cannot work out | cannot work out | cannot work out |

The 1-day figure for 720 calls on OpenRouter leaves only 280 attempts for retries in that 24 hours. Speed is a separate issue. In `model_check_2026-12-13/calls_log.jsonl`, one full review call took 175.9 s on Nemotron 3 Ultra and 101.1 s on Muse Ember. A slow model at about 176 s per call, 2 at a time, would need about 18 hours for 720 calls. Judge prompts are a different length from review prompts, and speeds for the other candidates are not in the files.
