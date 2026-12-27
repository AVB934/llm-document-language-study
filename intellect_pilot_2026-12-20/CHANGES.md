# intellect_pilot_2026-12-20: changes list

120-call English pilot for prime-intellect/intellect-4:free (DOC-01..DOC-24 x 5 replies), frozen prompt_v2 + marking
scheme v2, pinned to PrimeIntellect, allow_fallbacks false, max_tokens 131072, no temperature. Plan approved by the
user 2026-12-20 with these choices: 429 wait = max(Retry-After, runner back-off), stop above 900 s
(retry_after_too_long); cut-off replies counted as failed, never re-sent automatically; daily limit: stop instead of
waiting, judge attempt files counted, OpenRouter free_model_daily_requests logged (numbers only), refuse to start if
local count + 120 > 1,000; run order seed 20261220.

No model calls. No real key used. --check and --run NOT run. Nothing outside this folder was changed.

| Date | File | Change | sha256 |
|---|---|---|---|
| 2026-12-20 | run_intellect_pilot.py | created: driver (imports run_pilot.py read only; model list swapped in memory; reads only OPENROUTER_API_KEY) | 8d37470d6d73bda4d9a62f90de5ec56bbd6fbd5bce68de33dafb886625ba347b |
| 2026-12-20 | parse_intellect_pilot.py | created: offline parse check with the dated parser (first version, superseded) | 15a46f7463ceb583b0c90b555de7f3a2b1bf72ac08e330f80fe01a75fb1f2515 |
| 2026-12-20 | tests/test_run_intellect_pilot.py | created: fake-data test of the driver (no network, fake key) | 3db0b998228c50ec879335adf5f09d67078a8a88b8bed7bd40d7251ef98c8691 |
| 2026-12-20 | tests/test_run_output_2026-12-20.txt | driver test result: 51/51 passed | b05c083de39bee1ef9807bc11a77c800ead18017cb517d4d4b9e2fefa86db918 |
| 2026-12-20 | tests/test_parse_intellect_pilot.py | created: fake-data test of the parse script (unchanged since) | fa8cffce8d9c700669ef49169bd43fee666f9f34b196b2ee9296673ee379a436 |
| 2026-12-20 | tests/test_parse_output_2026-12-20.txt | parse test result: 12/13 (FAIL: no_problems flag counted 2, expected 1; the 0-problem reply already counted as parse_fail was flagged too) | 9d1c8cbc3287299fa1f4cd1b4748e7e01405be043ad85ef9a0da56a392ffb215 |
| 2026-12-20 | parse_intellect_pilot.py | rev1 (user's choice: fix the script, not the test): "no problems listed" flag counted only on replies whose outcome is ok | 0f5e8fe8dd1bef53eb17ab301028ec02679e85b5dc7374447de24f826e91246a |
| 2026-12-20 | tests/test_parse_output_2026-12-20_rev1.txt | parse test result after rev1: 13/13 passed | b86d8222c2a023fd285b6204582c86384601e5ca2e4559f55ae579b673e528fb |
| 2026-12-20 | tests/test_run_output_2026-12-20_rev1.txt | driver test re-run after rev1: 51/51 passed (byte-identical to the first output) | b05c083de39bee1ef9807bc11a77c800ead18017cb517d4d4b9e2fefa86db918 |

Note: in tests/test_parse_intellect_pilot.py the expected number of ok-logged replies was corrected from 116 to 114
(120 - 2 left - 4 non-ok) before the test's first run (a counting slip in the new test, not a change after a failure).

## Pinned input hashes (checked by run_intellect_pilot.py at start; the parser also by parse_intellect_pilot.py)

| File | sha256 |
|---|---|
| pilot5_english_free/run_pilot.py | f4722ac72a1e764167fe136141a17b50cc2f928e74ccef3a662b217f4ef44d43 |
| pilot5_english_free/run_config.json | 07f9e17c83b0b7786748b4a30ec47279e1995d0e353e1f5c006366ca8e7b5534 |
| corpus_main/study_config/prompt_v2.txt | c1c9d8cca6365190c794bb91d85a74701698d6ecddccd750fba99b9308238110 |
| corpus_main/study_config/marking_scheme_v2.txt | 70eed6ed253edf0b4068fdbbbaaff0264183de6d76c891338f295343d75a6ca8 |
| corpus_main/study_config/build_prompt.py | 59eb6dc319bbefa68232c06d99edc8dd3695df9a547689782973b8d585313b80 |
| corpus_main/flaw_build/answer_key_study.json | f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a |
| intellect_check_2026-12-20/intellect_call.py | 1e64d737a8b1c9f1299dc9e2de57aaa32450b6e7cd1713f841f2ee013e1923f2 |
| parser_fix_2026-12-16/parse_reply_2026-12-16.py | 0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74 |

Also read (not hash-pinned): freeze_record_2026-12-15/freeze_hashes.csv (55b3ade441d3fd06f0d3d0f21e63d9a1d7ce50cc77faddfd6f0b00d44131d5a3),
source of the 24 frozen prompt hashes; all 24 built prompts must equal them or the driver refuses to start.

Real calls NOT run. Next steps need the user: --check (no model calls), then --run --i-approve.
