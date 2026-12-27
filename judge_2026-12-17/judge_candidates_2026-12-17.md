# Free judge candidates (17 December 2026) - list only, no model calls

Sources: OpenRouter public model list and per-model endpoint lists, fetched 2026-12-17 without a key
(saved here as openrouter_models_2026-12-17.json and openrouter_endpoints_2026-12-17.json);
OpenRouter docs (limits, provider-routing, structured-outputs, faq); Google AI Studio docs
(rate-limits, pricing, models, structured-output; ai.google.dev now redirects to aistudio.google.com).
Project files for numbers the docs do not give: model_check_2026-12-13/openrouter_key_info.json (your key: 1,000 free requests/day),
pilot5_english_free/rate_limits.json (flash-lite 15/min, 500/day), pilot3/STATUS.md (gemini-3.5-flash 20/day).

OpenRouter free limits (docs): 20/min; 50/day if under 10 credits bought, 1,000/day if 10 or more. Your key shows 1,000/day.
Docs do not say outright that the pool is shared by all free models (one account counter suggests so) or whether failed tries count.
"Free" = model and endpoint price 0/0 in the list. Docs give no written promise that a :free call can never bill.

| Model | Developer / route | Free (price 0/0) | Context / max output | Free limits | Temp 0 | JSON | Pin provider | Bias risk |
|---|---|---|---|---|---|---|---|---|
| z-ai/glm-5.3:free | Z.ai / OpenRouter | yes | 1,048,576 / 943,718 | 20/min, 1,000/day shared | yes (param listed) | json_object + json_schema | yes: one provider, Decart (fp4); status -2, uptime 60% | none known |
| ~z-ai/glm-latest:free | Z.ai / OpenRouter | yes | same | same | yes | both | alias | none, but version not fixed: unsuitable |
| recursive/flint-v1.1:free | Recursive / OpenRouter | yes | 262,144 / 235,929 | same | yes | json_object only | yes: one provider, Recursive (bf16), uptime 100% | none; small (2.5B active), coding model |
| liquid/lfm-3-1.7b:free | Liquid / OpenRouter | yes | 262,144 / 8,192 | same | yes | both | yes: Liquid | none; 1.7B, too small; may keep prompts |
| nvidia/nemotron-3.5-super-vl:free | Nvidia / OpenRouter | yes | 1,000,000 / 131,072 | same | yes | both | yes: Nvidia | YES: same developer as study model Nemotron 3 Ultra |
| nvidia/nemotron-3.5-lightning, -3-nano-omni :free | Nvidia / OpenRouter | yes | 1M or 256k / 65,536 | same | yes | none | yes: Nvidia | YES: Nvidia; small |
| nvidia/nemotron-3-ultra-550b-a55b:free | Nvidia / OpenRouter | yes | 1,000,000 / 65,536 | same | yes | none | yes: Nvidia | YES: IS a study model |
| google/gemma-4-31b-it:free | Google / OpenRouter | yes | 262,144 / 32,768 | same | yes | json_object only | yes: Google AI Studio | YES: IS the flaw screener; Google |
| google/gemma-4-26b-a4b-it:free | Google / OpenRouter | yes | 262,144 / 32,768 | same | yes | json_object only | yes: Google AI Studio | YES: screener family; Google |
| gemini-3.5-flash-lite | Google / AI Studio | yes ("Free of charge") | 1,048,576 / 65,536 | 15/min, 500/day (project file) | not stated in docs | yes | n/a (direct) | YES: IS a study model |
| gemini-3.6-flash, gemini-3.8-flash | Google / AI Studio | yes ("Free of charge") | 1,048,576 / 65,536 | not on public page; 3.5-flash had 20/day | not stated | yes | n/a | YES: Google (study developer) |
| openrouter/free, lyria, scaledown toolcall | - | - | - | - | - | - | - | unsuitable (random model / music / no text) |

Google free tier: "Used to improve our products: Yes". Google's public rate-limit page lists no free text-model limits.

Changed since 13 Dec list: z-ai/glm-5.3:free is new. meta/muse-ember-1.1:free (a STUDY model) is still listed
but has ZERO endpoints today; only the paid meta/muse-ember-1.1 has a provider.

Recommend to test: 1) z-ai/glm-5.3:free  2) recursive/flint-v1.1:free (fallback if both fail: nvidia/nemotron-3.5-super-vl:free, with the Nvidia bias noted).
Days at 1,000/day shared: 360=1, 720=1 (280 spare), 1,800=2, 3,600=4 - only if no other free OpenRouter calls run that day.
