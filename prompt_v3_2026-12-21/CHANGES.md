# prompt_v3_2026-12-21: CHANGES (append only)

## 2026-12-21 build + offline tests (user OK; NO model calls, no key, no .env, no network; nothing frozen)

Final shape decided by the user: option A1 with five part scores. The reply is ONE JSON object with exactly six keys,
in order: company_and_products, target_market_and_customers, competition, strategy_and_growth_plans,
financial_summary (whole numbers 0 to 4), flaw_description (one string, problems numbered 1., 2., 3., or "None").
The model writes no total; total = sum of the five scores (our code).

Order of work: tests/test_v3.py written FIRST (sha256 2e4a816bef98dc9f0b909097183ad5a501f357e0cfff04f3f0846c8cd03c9d6b);
first run failed because the scripts did not exist yet. Then the files below. First full run: 180/182.
- FAIL 1 "prompt ends exactly like v2": prompt_v2.txt ends with a newline after [document]; the test wrongly
  assumed none, and prompt_v3.txt had none. Fixed both: test expects the final newline, prompt_v3.txt now has it.
- FAIL 2 "a list, not an object": the parser said "text before the JSON" for a reply that is a JSON list. Fixed
  the parser: it now says "the JSON is not an object (it is a list)". The test was not changed.
Second run: 182/182.

Read only, hashes checked before and after by the tests (all unchanged):
prompt_v2.txt c1c9d8cc..., marking_scheme_v2.txt 70eed6ed..., study_config/build_prompt.py 59eb6dc3...,
study_config/README.md 4d0d5b1b..., parse_reply_2026-12-16.py 0f6a2a87..., run_judge_2026-12-18_v7.py ce4dfad2...,
judge_instructions_v1.txt d022b766..., the 24 flawed documents.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | prompt_v3.txt | prompt (LF; scheme byte-identical to marking_scheme_v2.txt) | 71e4e86eeee26a2e6f2e0bf7da7ccb396770e230c80ec9eaa0884e48243ef061 |
| 2026-12-21 | schema_v3.json | JSON schema, six keys, no extra keys | 0864051f998197cf1cedee745bcf21eb38e235fda679a00ddcac4aa08c31f479 |
| 2026-12-21 | settings_v3.json | per-model max_tokens, no temperature (DRAFT) | 8c4b8dd60f5ed5957df9648a66cc5f82fa46cb74ffc4155ddf7fda94e98e2d0e |
| 2026-12-21 | build_prompt_v3.py | builds one prompt; --report | 3cae2f9db7fefab2ff3466d460b10db35080b32231fdf1d2cb5aaaca66a00290 |
| 2026-12-21 | parse_reply_v3.py | parser; problems split as v2 | be0f14c78082300f8b653493dd4dcaa2d106e3eeb20cf4c88247469821f352c4 |
| 2026-12-21 | judge_input_v3.py | judge message (v7 lines copied) + parsed record | 8240ce4649a1f0fccf58a0d229eeb518da796ac516ce919f0d663e7ed25c907e |
| 2026-12-21 | tests/test_v3.py | tests (final, after the one expectation fix) | dcf9690c4688f0a4dfc0b1419f388e3465ce2225393792ce0e345cd06d76d2b6 |
| 2026-12-21 | tests/test_output_2026-12-21.txt | 182/182 passed | 03eae252961354ef160e5cd403252398e1099a3656b7f234b6a985070aaa020d |
| 2026-12-21 | build_report_2026-12-21.txt | 24 prompts built, sha256 of each; scheme identical; nothing copyable | 413bdfa2f11094a8330c42b1b49d0d549570b2ff66de8500f283eb5fc0f211be |

## 2026-12-21 rev1: marking_scheme_v3 + Gemini pinned to Google AI Studio (user OK; NO model calls, no key, no .env, no network; nothing frozen)

User decisions: (1) marking_scheme_v3.txt = marking_scheme_v2.txt with ONLY the sentence "Add the five scores to get a
total out of 20." removed (nothing else in the scheme restates it); prompt_v3 rebuilt with it. (2) Both Gemini models
pinned to Google AI Studio (OpenRouter tag google-ai-studio, the standard endpoint; fallbacks off). Qwen stays Alibaba;
Nano stays direct. (3) Notes-only cases, 3.0 rejected, duplicate keys rejected, BOM rejected, no temperature or
reasoning setting: accepted as built.

Exact difference (diff marking_scheme_v2.txt marking_scheme_v3.txt), line 1 only:
< ... would understand it after reading. Add the five scores to get a total out of 20.
> ... would understand it after reading.

Tests changed FIRST (fefbe61b...; old script failed them: marking_scheme_v3.txt missing). New checks: scheme v3 =
v2 minus that sentence only, no total/20/add left, only line 1 differs; 'total' only once in the prompt and no '20';
both Gemini models pinned to google-ai-studio with fallbacks off; one google-ai-studio endpoint in each saved page
(its max output, 65,536, is the max_tokens). Changed expectation: the scheme in the prompt must equal
marking_scheme_v3.txt (was v2). Result 192/192 (was 182/182). marking_scheme_v2.txt (70eed6ed...), prompt_v2 and all of
corpus_main/study_config unchanged. All 24 built prompts changed hash (build_report_2026-12-21_rev1.txt).

| Date | File | What | old sha256 | new sha256 |
|---|---|---|---|---|
| 2026-12-21 | marking_scheme_v3.txt | NEW | - | da719508b63a783f5fcfda5f8f11754431cf3729b261dca17bc90e767421eb7d |
| 2026-12-21 | prompt_v3.txt | uses scheme v3 | 71e4e86eeee26a2e6f2e0bf7da7ccb396770e230c80ec9eaa0884e48243ef061 | 63e78840e659b2bb0673a3f4d4690ab408eaa0ea749bc9cfd32e9f2601f5d02e |
| 2026-12-21 | settings_v3.json | Gemini pins google-ai-studio | 8c4b8dd60f5ed5957df9648a66cc5f82fa46cb74ffc4155ddf7fda94e98e2d0e | 87f28e9a3c73d78c12ca149ff4dd51f004f3d5ad35447cf2797f3d1992cec695 |
| 2026-12-21 | build_prompt_v3.py | SCHEME = marking_scheme_v3.txt | 3cae2f9db7fefab2ff3466d460b10db35080b32231fdf1d2cb5aaaca66a00290 | c278ab00a5910e2c0241cdd24f186783daf0a9123dc3cc09ed80f19c54875b37 |
| 2026-12-21 | tests/test_v3.py | expectations rev1 | dcf9690c4688f0a4dfc0b1419f388e3465ce2225393792ce0e345cd06d76d2b6 | fefbe61b6367cd3dd53bf936dd60b68c852841bc3253f76bf473a76d615a7914 |
| 2026-12-21 | tests/test_output_2026-12-21_rev1.txt | NEW, 192/192 (old output kept) | - | 3a77d4ac5b97e91a4cea130cfdb5953ecdcf306f94d91663563156775a38105d |
| 2026-12-21 | build_report_2026-12-21_rev1.txt | NEW, 24 prompts rebuilt (old report kept) | - | ad06ff6475e0a834a63a20a7e08b2c3b2f18fba51c64136b7427d3c97a2928e7 |

Unchanged: schema_v3.json 0864051f..., parse_reply_v3.py be0f14c7..., judge_input_v3.py 8240ce46...
