# Paid English round: plan only (2026-12-21)

Nothing built, no model calls, no key read. Public pages read on 2026-12-21 without a key and saved unchanged in
`public_pages/` (hashes in `hashes_2026-12-21.csv`):

- OpenRouter model list: https://openrouter.ai/api/v1/models
- OpenRouter endpoint pages: https://openrouter.ai/api/v1/models/<id>/endpoints (6 models)
- Mistral models page: https://docs.mistral.ai/getting-started/models/ (embedded model data)
- Mistral 5 Nano page: https://docs.mistral.ai/models/mistral-5-nano
- Mistral pricing page: https://mistral.ai/pricing (saved; Nano prices taken from the docs data)
- Mistral reasoning page: https://docs.mistral.ai/inference/conversations/reasoning (does not mention Mistral 5 Nano)

## Models (prices per million tokens)

| | Gemini 3.8 Flash | Mistral 5 Nano | Qwen4-35B-A3B | Qwen3.8-27B | Gemini 3.5 Flash (re-run) |
|---|---|---|---|---|---|
| ID | google/gemini-3.8-flash | mistral-5-nano (alias mistral-5-0-nano) | qwen/qwen4-35b-a3b | qwen/qwen3.8-27b | google/gemini-3.5-flash |
| Called at | OpenRouter | Mistral (own key) | OpenRouter | OpenRouter | OpenRouter |
| Price in / out | list 0.825 / 4.125; AI Studio endpoint 0.75 / 3.75 | 0.105 / 0.30 (Mistral docs) | 0.02 / 0.15 (Venice fp8, cheapest) ... Alibaba 0.06 / 0.36 | 0.06 / 1.96 (Wafer fp8) ... Alibaba 0.425 / 2.55 | 1.50 / 9.00 |
| Thinking billed | yes, internal_reasoning = output price | not stated on page | not stated (as output on OpenRouter) | not stated (as output on OpenRouter) | yes, = output price |
| Max output / context | 65,536 / 1,048,576 | 256,000 / 1,000,000 | 65,536-943,718 by provider / 500k-1M | 65,536-235,929 by provider / mostly 262,144 | 65,536 / 1,048,576 |
| Providers | Google AI Studio, Google Vertex (std / flex / priority) | Mistral only | 18 endpoints | 24 endpoints | Google AI Studio, Vertex |
| Structured output | yes (all endpoints) | yes (docs feature list) | yes (all endpoints) | yes on most; NOT River, StreamLake, SiliconFlow, Alibaba, Cerebras | yes |
| Thinking | mandatory, default medium (low/medium/high) | mandatory (OpenRouter), default high (low/high/max); direct API not confirmed | optional, default on, high | optional, default on, xhigh | mandatory, default medium |
| Temperature | yes on AI Studio, not on Vertex; default not stated | not offered via OpenRouter; direct API not confirmed | yes; default 1 (top_p 0.95, top_k 20) | yes; default 1 (top_p 0.95, top_k 20) | yes; default not stated |

Mistral 5 Nano is "Public Preview" (released 2026-12-17), 95B MoE / 6.7B active, pretrained with NVIDIA (Nemotron Coalition).
OpenRouter also lists it (mistralai/mistral-5-nano) at 0.042 / 0.12 via an endpoint tagged "contributor"; meaning of that tag not confirmed.

## Token basis (from pilot5_results_2026-12-16/calls.jsonl, 120 ok calls per model)

- Input per call: Gemini 3.5 Flash-Lite mean 1,744 (1,679-1,827); Nemotron 1,748; Muse 1,665. Plan uses 1,750 (high 2,100 = +20% for other tokenizers).
- Visible output: Flash-Lite mean 221 (p90 332, max 404); Nemotron 342 (p90 466, max 648).
- Thinking: Flash-Lite 0 (default effort minimal); Nemotron mean 3,049 (max 7,732); Muse mean 25,906 (max 48,592).
- Scenarios per call (visible + thinking): LOW 1,400; LIKELY 4,400; HIGH 27,000.

## Cost, 120 calls per model

| Model (price used) | LOW | LIKELY | HIGH | 2-call test (HIGH) | worst: all 120 at a 65,536 cap |
|---|---|---|---|---|---|
| Gemini 3.8 Flash (list 0.825/4.125) | $0.87 | $2.35 | $13.57 | $0.23 | $32.65 |
| Mistral 5 Nano (direct 0.105/0.30) | $0.07 | $0.18 | $1.00 | $0.02 | $2.39 |
| Qwen4-35B-A3B (Alibaba 0.06/0.36) | $0.07 | $0.20 | $1.18 | $0.02 | $2.85 |
| Qwen4-35B-A3B (Venice 0.02/0.15) | $0.03 | $0.08 | $0.49 | $0.01 | $1.18 |
| Qwen3.8-27B (Wafer 0.06/1.96) | $0.34 | $1.05 | $6.37 | $0.11 | $15.43 |
| Gemini 3.5 Flash re-run (1.50/9.00) | $1.83 | $5.07 | $29.54 | $0.49 | $71.16 |
| Gemini 3.5 Flash-Lite re-run (0.30/2.50) | $0.48 | $1.38 | $8.18 | $0.14 | $19.74 |

Three models (Gemini 3.8 + Nano + Qwen4 Alibaba): LOW $1.01, LIKELY $2.73, HIGH $15.75.
With Qwen3.8-27B instead: LOW $1.28, LIKELY $3.58, HIGH $20.94.
Flash-Lite at the pilot's real token counts: $0.13.
