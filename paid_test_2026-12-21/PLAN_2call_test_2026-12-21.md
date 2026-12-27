# Step 4: 2-call test per paid model with prompt_v3. PLAN ONLY (2026-12-21)

Nothing built, no model calls, no key or .env read. Test replies are NOT study data and are never used in results.

## Pinned inputs (read only)
| File | sha256 |
|---|---|
| prompt_v3_2026-12-21/prompt_v3.txt | 63e78840e659b2bb0673a3f4d4690ab408eaa0ea749bc9cfd32e9f2601f5d02e |
| prompt_v3_2026-12-21/marking_scheme_v3.txt | da719508b63a783f5fcfda5f8f11754431cf3729b261dca17bc90e767421eb7d |
| prompt_v3_2026-12-21/schema_v3.json | 0864051f998197cf1cedee745bcf21eb38e235fda679a00ddcac4aa08c31f479 |
| prompt_v3_2026-12-21/settings_v3.json | 87f28e9a3c73d78c12ca149ff4dd51f004f3d5ad35447cf2797f3d1992cec695 |
| prompt_v3_2026-12-21/build_prompt_v3.py | c278ab00a5910e2c0241cdd24f186783daf0a9123dc3cc09ed80f19c54875b37 |
| prompt_v3_2026-12-21/parse_reply_v3.py | be0f14c78082300f8b653493dd4dcaa2d106e3eeb20cf4c88247469821f352c4 |
| prompt_v3_2026-12-21/judge_input_v3.py | 8240ce4649a1f0fccf58a0d229eeb518da796ac516ce919f0d663e7ed25c907e |
| prompt_v3_2026-12-21/build_report_2026-12-21_rev1.txt (the 24 built-prompt hashes) | ad06ff6475e0a834a63a20a7e08b2c3b2f18fba51c64136b7427d3c97a2928e7 |
| corpus_main/flaw_build/flawed/DOC-14/document.txt | 83a09790c6e459bc3524e9ef2b7829a70085dc9f0dc7b4fd7c29a072f6d68795 |
| corpus_main/flaw_build/flawed/DOC-08/document.txt | 4d921c83ff48aa2c84562d3ec7646ab9f4ae396dbdb8dd371b794cba9785a586 |
| built prompt DOC-14 (8,010 chars) | 651b6eff008cb1adff59894cb02198c4246e357b84d09d16d9004ab48d5cea25 |
| built prompt DOC-08 (8,593 chars) | 4bf803e31af2196e1393179c79ee575d5ed60f5c2b4872ecd796f4e7d3188b33 |
| parser_fix_2026-12-16/parse_reply_2026-12-16.py (v2 path check) | 0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74 |
| mistral_check_2026-12-21/mistral_check.py (key loader, KeyScrub, allowlist rules) | 570339bf293b0a5aa60e9b96984709168f002a3e32437db03c9c4276d7d2972f |

## 1. The 2 calls
- Call 1: DOC-14 (shortest built prompt, 8,010 chars). Call 2: DOC-08 (longest, 8,593 chars). Same 2 for every model.
- Note: all 24 prompts are 8,010-8,593 chars, so "short vs long" is only a 7% difference. The test mainly checks format,
  schema, thinking length and cost, not length effects.
- Call 2 is sent only if call 1 came back ok (HTTP 200, finish_reason normal, parse ok).
- Telugu: NOT one of the 2. Reasons: the paid round is English only; there is no Telugu version of the 24 study
  documents (only telugu_doc/telugu_doc_1.txt, no answer key); the earlier Telugu breaks were free providers (empty reply,
  502), not these paid routes. Option: one extra Telugu call per model later, with its own OK, only after both English
  calls pass (needs a small Telugu prompt builder for prompt_v3, not built).
- Flash-Lite re-run: yes, same test, as a 4th model with its own OK. It copied the v2 template brackets in 43/120
  replies, so it is the model most likely to break the new format; worst case only $0.33 for 2 calls.

## 2. Request shape (no temperature, no reasoning setting, no seed, no top_p)
OpenRouter (Gemini 3.8 Flash, Flash-Lite, Qwen4): POST https://openrouter.ai/api/v1/chat/completions
```
model: <id from settings_v3.json>
messages: [ one user message = the built prompt, byte-identical to its pinned hash ]
max_tokens: 65536 (Gemini, Flash-Lite) / 131072 (Qwen)
response_format: type json_schema, json_schema = name review_v3, strict true, schema = schema_v3.json as saved
provider: order [google-ai-studio] or [alibaba], allow_fallbacks false, require_parameters true
usage: include true            (asks OpenRouter to return the cost)
```
Mistral (Nano): POST https://api.mistral.ai/v1/chat/completions
```
model: mistral-5-nano (allowlist ("mistral-5-nano",), name must contain "nano", --model must be in it; as check C)
messages: [ the built prompt ]
max_tokens: 256000
response_format: type json_schema, json_schema = name review_v3, strict true, schema = schema_v3.json
```
Reading the reply text:
- OpenRouter: choices[0].message.content (a string). Any reasoning field is saved in the raw file, never parsed.
- Mistral: message.content may be a string or a list of parts. Keep ONLY parts with type "text", join their text in
  order with nothing between. Thinking parts are saved in the raw file, never parsed. No text part, an empty text part
  or an unknown part type -> "needs a look", nothing guessed.
- Served model and provider must equal the pin (OpenRouter: provider + model; Mistral: model). If not: recorded,
  that model stops.

## 3. Spend guard
- You set one total cap for the whole test (suggestion $1.00 for 3 models, $1.25 with Flash-Lite; the worst case at the
  max_tokens caps is $0.74 / $1.07).
- Before each call: worst case = input estimate (prompt chars / 2, a high guess) x input price + max_tokens x output
  price. If spent so far + worst case > cap: stop, nothing sent.
- After each call: real cost added to the running total.
  - OpenRouter: usage.cost in the response (with usage include). Cross-check: GET /api/v1/generation?id=<id> (GET
    only, no prompt) for the billed cost and the provider name.
  - Mistral: no cost in the response (check C). Cost = prompt_tokens x $0.105/M + completion_tokens x $0.30/M
    (completion_tokens already includes the thinking tokens: check C 42 = 4 + 38).
- OpenRouter balance: GET /api/v1/key before and after each model run. Only usage, limit and limit_remaining are
  shown; the label field (it holds a cut key) and the key are never printed or saved. KeyScrub on everything.
  After the run: usage after - usage before must match the summed usage.cost within $0.001 (re-read once after 60 s
  if not); otherwise ALARM stop.
- Mistral balance: no balance API used. You check the Mistral console by hand before and after; I report the computed
  cost.

## 4. Safety
- Timeout 1,800 s per call. No retries of any kind. HTTP 429 or any error: recorded, that model stops.
- One append-only log per model; a "started" record written before sending. Each (model, document) is sent once.
  Rerun only by the check C rule (every earlier try rejected before the model answered: HTTP >= 400, no tokens, no
  reply) - your choice; otherwise never.
- Key loaded the same way as mistral_check (same loader, KeyScrub = pilot5 Scrubber + 6-char pieces + Bearer).
  Only the one key that model needs is loaded. Key, key parts and key length never shown.
- All inputs above hash-checked before any call; any mismatch: stop, nothing sent.
- Each model runs alone and needs your separate OK. Suggested order:
  1. Qwen4 (Alibaba): cheapest OpenRouter route; proves the OpenRouter path, the pin and the strict schema.
  2. Mistral 5 Nano: cheap; key and route already proven by check C; new parts are the schema and the reply-parts reading.
  3. Gemini 3.8 Flash: most expensive, so last, after the code is proven on cheap calls.
  4. Flash-Lite re-run (if you want it).

## 5. Recorded per call
HTTP status; served model and provider; finish_reason; schema accepted (HTTP 200 with response_format sent, or the
refusal text); tokens prompt / completion / thinking; seconds; cost (reported and/or computed); generation id
(OpenRouter); the raw response saved byte for byte; the reply text; the parse_reply_v3 result; the checks in 6.

## 6. Checks afterwards (no judge call)
- The reply text parses cleanly with parse_reply_v3 (status ok): one JSON object, six keys, nothing around it.
- Scores are whole numbers 0 to 4; total = sum.
- flaw_description is non-empty text; problems numbered 1..n, or "None".
- Copied sentences: for each problem, the text before the first " - " (outer quotes removed) must be found word for
  word in the document, both NFC-normalised (document CRLF -> LF). If not found, the other " - " split points are tried
  (a sentence may itself contain " - "). Reported per problem: found / not found. A looser match (spaces collapsed,
  curly quotes = straight) is shown as information only.
- finish_reason is normal (stop / STOP), not length; completion tokens below max_tokens.
- The judge input can be built (judge_input_v3.user_message with the document's 4 flaws from the pinned judge inputs).
- Same bytes as the v2-style path: a v2-style reply is made from the same problems, parsed with the v2 parser, and its
  judge message must be byte-identical. Only "identical: yes/no" is printed; flaw text is never printed.

## 7. Stop conditions and what they mean
- Provider refuses the strict schema (HTTP 400/404, or "no endpoints" with require_parameters): that model cannot be
  run as planned. Fallbacks (NOT built): (a) looser JSON mode, response_format json_object, the parser does all checks;
  (b) option C, plain-text reply without brackets or a model total. Your choice.
- Reply cut off (finish_reason length, or JSON not closed): max_tokens or the model's own limit was hit. Look at the
  thinking tokens; the plan for that model needs changing (fallback: a lower reasoning setting would break "model
  defaults", so your decision).
- Copied sentences changed: the model paraphrases despite the prompt. Not a technical stop, but you should see it
  before the paid round (it affects how the judge can match flaws).
- Empty text part (Mistral) or empty content: the model gave only thinking; stop for that model.
- Served provider or model differs from the pin: stop for that model.
- Cost difference (OpenRouter usage vs reported) or cap would be passed: stop everything.
- Any check failing: stop and tell you; nothing fixed unprompted.

## 8. Cost (2 calls per model; input 1,900 tokens LIKELY / 2,300 HIGH; output incl. thinking 4,400 / 27,000)
| Model (price in / out per M) | LIKELY | HIGH | worst (max_tokens cap) |
|---|---|---|---|
| Gemini 3.8 Flash, AI Studio (0.75 / 3.75) | $0.036 | $0.206 | $0.495 |
| Mistral 5 Nano, direct (0.105 / 0.30) | $0.003 | $0.017 | $0.154 |
| Qwen4-35B-A3B, Alibaba (0.06 / 0.36) | $0.003 | $0.020 | $0.095 |
| 3 models | $0.042 | $0.243 | $0.744 |
| + Flash-Lite, AI Studio (0.30 / 2.50) | +$0.023 (pilot-like: $0.003) | +$0.136 | +$0.329 |
| 4 models | $0.065 | $0.379 | $1.073 |
OpenRouter balance: usage, limit, limit_remaining read before and after each model run (shown in the report).

## 9. Not confirmed (no network)
- Whether Google AI Studio and Alibaba accept schema_v3.json under strict mode as saved ("$schema", "title",
  "description", "minimum"/"maximum", "minLength", "additionalProperties").
- Whether provider order [google-ai-studio] can be served by its flex or priority variant (checked after the call
  through the generation record).
- Mistral direct: json_schema support for mistral-5-nano, max_tokens 256,000 accepted, default reasoning effort,
  whether thinking is billed at the output price.
- Whether OpenRouter's /key usage updates at once after a call (hence the one re-read after 60 s).
- Token counts for prompt_v3 (estimate from the pilot: v2 prompts were about 1,750 tokens).
