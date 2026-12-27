# Judge freeze for the paid English round (PILOT), 26 December 2026

This file records the change of judge for the 480 replies of `paid_round_2026-12-22`. It was written before any of the 480 was sent to
the new judge. From here on the judge, its settings and its instructions do not change for these 480 replies.

## 1. The change

| | Before | Now |
|---|---|---|
| Model | GLM-5.3 (`z-ai/glm-5.3:free`) | GLM 5.3 Flash (`zai-glm-5-3-flash`) |
| Served by | Decart fp4, through OpenRouter, free | Mistral's own API, paid |
| Script | `judge/run_judge_v8.py` | `judge_v9/run_judge_v9.py` |

**Why:**
- The free judge refused every call for this round. On 24 and 25 December, 12 attempts on 6 of the 480 replies gave no answer. Ten of
  the 12 are recorded as HTTP 429 (too many requests); the codes of the last two retries were not shown on the screen.
- The professor suggested this judge on 26 December 2026.

GLM-5.3 judged none of the 480, so the two judges are not mixed in this round. For this round this note replaces the model, provider,
request settings, script and failure rules in `judge_2026-12-17/judge_freeze_2026-12-18.md`. The Pilot 5 results judged by GLM-5.3 stay as they are.

## 2. Settings (every call the same)

- Address: `https://api.mistral.ai/v1/chat/completions`. Only `zai-glm-5-3-flash` is allowed; the script stops for good if another model answers.
- Temperature 0; `response_format` = `json_object`; `reasoning_effort` = `high`; `max_tokens` = 65,536. No seed.
- One call at a time, at most 18 a minute, timeout 1,800 seconds.
- Price: $0.15 per million input tokens, $0.50 per million output tokens. Hard cap $2 for all sets together.
- `reasoning_effort` is new: no thinking setting was sent to GLM-5.3.

**Failures:** a technical failure is retried once, after 20 seconds or more. Replies that still fail through a 429, 5xx, timeout, dropped
connection or crash may be sent again in one later round, only with the user's OK. Three failed replies in a row stop the run. An
invalid, empty or cut-off answer is never sent again.

**Sealing:** the answers to the 480 stay closed until the user types UNSEAL.

## 3. What stays the same

The judge instructions, scoring rule, clash sentences, message builder, output checker, blind codes and leak check. The 480 messages are
the same file, byte for byte, as the one prepared for GLM-5.3.

## 4. Hashes (SHA-256)

| What | File | SHA-256 |
|---|---|---|
| Script | `paid_round_2026-12-22/judge_v9/run_judge_v9.py` | `db540868d99ccb6b8c0d6ad29f651c1f15d3acd8b0b9bac504e91cec3749152e` |
| Settings | `paid_round_2026-12-22/judge_v9/judge_config_v9.json` | `a75d16deb7a10c5cd40ff59bfb9bcca50a94996b58ebcf9d5a113cad45af0dcb` |
| Offline tests (100/100) | `paid_round_2026-12-22/judge_v9/tests/test_judge_v9.py` | `d796c1c5a4e21293ac9ea586e0ce641eb92a7aaeccb8e7ac43a876651adc73d1` |
| Script v8, read by v9 | `paid_round_2026-12-22/judge/run_judge_v8.py` | `534be11395b052cac0adcd982a01d94ea3b4440c944542535a6afff3054ff348` |
| Settings v8, read by v9 | `paid_round_2026-12-22/judge/judge_config_v8.json` | `da57ecc90a5bce0522630f9d33c465b6e86c4fb88d1640ec446e5e9ea0912fd4` |
| Judge instructions | `judge_2026-12-16/judge_instructions_v1.txt` | `d022b766b202ea6ddd2900d9ba324fd1519172cd2aee341deb01c1254b216969` |
| Scoring rule | `judge_2026-12-16/scoring_rule_v1_2026-12-16_rev2.md` | `a453519b7dd9ff5aae9717f692cd1828ea6c6a1685cb0312284b6e1affb2086f` |
| Clash sentences | `judge_2026-12-16/clash_sentences_v1_APPROVED.json` | `f80117f41ba974d5bc4113bcb8fced3f837ea63af40dd463484f03a4f32c23f8` |
| Flaws shown to the judge | `judge_2026-12-16/judge_inputs_2026-12-16.jsonl` | `0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c` |
| Answer key | `corpus_main/flaw_build/answer_key_study.json` | `f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a` |
| Message builder | `prompt_v3_2026-12-21/judge_input_v3.py` | `8240ce4649a1f0fccf58a0d229eeb518da796ac516ce919f0d663e7ed25c907e` |
| Output checker | `judge_2026-12-16/validate_judge_output.py` | `5773aca974820088854f6a3c58ad0dfd656bee8d195d41a33d0d235f15973cf6` |
| The 480 blind replies | `paid_round_2026-12-22/judge_inputs/judge_inputs_round.jsonl` | `e7f232a015397e136232d5127b127872f4e6eaa1d1792d0cc8f57284c0924160` |
| The 480 messages | `paid_round_2026-12-22/judge_v9/runs/round480/messages.jsonl` | `863a8b2d41b7de8f6e59affa421bcde8ede054905537db7971fc9a545999475f` |
| The 30 check messages | `paid_round_2026-12-22/judge_v9/runs/check30/messages.jsonl` | `c03a818758d1485116a9ac88fcd3efb3642cdeb407a87716afbd944c03893a50` |
| The 30 check answers | `paid_round_2026-12-22/judge_v9/runs/check30/calls.jsonl` | `f708af989913a4b861af84c2c0cfe4aaee6c9fad9a5439bf4131656374a38a1f` |
| The made-up test call | `paid_round_2026-12-22/judge_v9/runs/probe/calls.jsonl` | `b079c980a7c6ab371898cd18aab2ce1326628195672feb61947a2bf6e79a1170` |
| Hand marks, practice 20 | `judge_2026-12-17/handmarks_practice_levels.csv` | `03305c96f4677ef40ee7244a7c80e3051e9d55cd4a796f9900ca5e2494ba5972` |
| Hand marks, later 10 | `english_analysis_2026-12-19/inputs/handmarks_check10_levels.csv` | `2350119e158a59312bca53f7cbc61dcc8e1f80cdb926e719f170198d65aa9ed9` |
| Comparison script | `english_analysis_2026-12-19/compare.py` | `9dbd1448ceca389814d2314bb46a1a30fc22fed0adc65c628f77813e116ac687` |
| Sealing script | `english_analysis_2026-12-19/seal.py` | `680da9c290d2b318c3470f7b1dd218b2b958918715a26d6907c6a38c1bba2e22` |
| Shared code | `english_analysis_2026-12-19/common.py` | `f320c07a17df13484c62ab01159af892367e82a78f2113cfb2e27d924f98dff6` |
| Result, practice 20 | `english_analysis_2026-12-19/out/compare_v9_practice20/summary.csv` | `2235503b1b6808c23e9327d58e60b788a89b0fa841c3397ab89a3aab2b0e4268` |
| Disagreements, practice 20 | `english_analysis_2026-12-19/out/compare_v9_practice20/disagreements.csv` | `9598db1adf749e3a60a324baa1ad25ea037ae71fda1055e8549cca96148fe246` |
| Result, later 10 | `english_analysis_2026-12-19/out/compare_v9_later10/summary.csv` | `c264b82025e8505315c7aceee1eeb471f45ef5fae4f615b26d230993f8eeb307` |
| Disagreements, later 10 | `english_analysis_2026-12-19/out/compare_v9_later10/disagreements.csv` | `ba3febabc7139f2fca50d9f2c7749b95a0920775c99ba0ed530e2408cf4dd7f2` |
| Earlier judge freeze | `judge_2026-12-17/judge_freeze_2026-12-18.md` | `379cf46ff852f2c347ce749422533d3376250aa0a4a75ed6e1b844c6f9ae5179` |

Paths start at the project folder.

## 5. Check against the hand marks

**Pass rule**, set by the user before any call to this judge: Cohen's kappa on L2 of at least 0.70 in EACH of the two sets.

L1 = the reply points at the flaw; L2 = it understands the flaw; L3 = it explains the flaw fully. Marks run from 0 (missed) to 3 (L3).

| Set | Flaws | L1 agreement | L2 agreement | L3 agreement | L2 kappa | Result | GLM-5.3's L2 kappa |
|---|---|---|---|---|---|---|---|
| Practice 20 (weaker check) | 80 | 80/80 = 100% | 79/80 = 98.8% | 79/80 = 98.8% | **0.971** | PASS | 0.971 |
| Later 10 | 40 | 40/40 = 100% | 37/40 = 92.5% | 39/40 = 97.5% | **0.793** | PASS | 0.867 |

All 30 answers were usable, with no failures and no retries.

**All four disagreements:**

| Set | Reply | Flaw | Hand | Judge | What the reply's problem says |
|---|---|---|---|---|---|
| Practice 20 | R-9HW3 | F3 (18-C1) | 3 | 1 | Digital coupons are about 20% of those distributed but 1.7% of those redeemed; the low share is not reconciled with the expected shift to digital |
| Later 10 | R-9XHW | F1 (27-D1) | 1 | 2 | Ending all distribution partner relationships conflicts with having 90 distribution partners |
| Later 10 | R-J3VJ | F3 (23-C1) | 1 | 2 | "Easing pressure" on grid operators is probably an error; it should be increasing |
| Later 10 | R-VXFA | F2 (28-L1) | 3 | 1 | The same competitor group is named twice, so the text is redundant |

On L2 the judge was stricter than the hand marks twice and more generous twice.

## 6. Limits

- **The later set is small:** 10 replies, 40 flaws, so its kappa is uncertain.
- **The practice set is the weaker check:** it was used to write the judge instructions.
- **Both sets are Pilot 5 replies**, not replies of this round. Of the three models in them, only Gemini 3.5 Flash-Lite is also in this round.
- **Temperature 0 was accepted, but this does not prove it was applied.** Repeated calls might give different answers; this was not tested.
