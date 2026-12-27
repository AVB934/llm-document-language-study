# paid_test_2026-12-21: CHANGES (append only)

## 2026-12-21 plan (PLAN ONLY, no build)
| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | PLAN_2call_test_2026-12-21.md | Step 4 plan, approved by the user | f44a1ec5aff6cae361b14bc7d5dc4c1a6814579c1a701afb3c13587981735c29 |

## 2026-12-21 build + offline tests (user OK; NO model calls, no real key, no .env, no network; nothing run; nothing frozen)

User decisions: cap $1.25 for the whole test; order Qwen4 > Nano > Gemini 3.8 Flash > Flash-Lite, each alone with its
own OK; rerun only by the check C rule; OpenRouter spend mismatch -> wait 60 s, re-read once, stop only if still
mismatched, both reads logged; no Telugu call now.

Tests written FIRST (tests/test_paid_test.py). Before the script existed they could not run (paid_test.py missing).
Two fixes to my own test file before the script was written: the second cap test used numbers that would have let
call 2 through (earlier spend 1.155 -> 1.20); the fake keys had patterned runs ("0123456789abcdef") that the key
Scrubber would strip from ordinary text (replaced by random-looking fake keys). Then paid_test.py.
First full run: 214/214.

Read only, hash-pinned in the script and checked before/after by the tests (all unchanged): prompt_v3.txt 63e78840...,
marking_scheme_v3.txt da719508..., schema_v3.json 0864051f..., settings_v3.json 87f28e9a..., build_prompt_v3.py
c278ab00..., parse_reply_v3.py be0f14c7..., judge_input_v3.py 8240ce46..., build_report_2026-12-21_rev1.txt ad06ff64...,
DOC-14 83a09790..., DOC-08 4d921c83..., judge_inputs_2026-12-16.jsonl 0e67d3cf..., parse_reply_2026-12-16.py 0f6a2a87...,
mistral_check.py 570339bf..., check_C_log.jsonl fea07b0f... (tests only). Built prompts pinned: DOC-14 651b6eff...,
DOC-08 4bf803e3....

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | paid_test.py | the 2-call test script (--dry-run / --run) | 67f4f5134bafaec85ff497f0127e05f1a4093974c3975e1f76f4e94e62f9edfe |
| 2026-12-21 | tests/test_paid_test.py | offline tests (fake server, fake keys, sockets blocked) | 3832a2443b60bc06f95b6f9328849ef69517ab19572f49258100e0db446be5d2 |
| 2026-12-21 | tests/test_output_2026-12-21.txt | 214/214 passed | a25c3a6baf4ebdeb82ac56c66955698d4b2b7b323e3edb3d7bc36f6817c8b768 |

Commands (each only after the user's separate OK, in this order, from paid_test_2026-12-21/):
  python -I paid_test.py --run --model qwen/qwen4-35b-a3b --i-approve
  python -I paid_test.py --run --model mistral-5-nano --i-approve
  python -I paid_test.py --run --model google/gemini-3.8-flash --i-approve
  python -I paid_test.py --run --model google/gemini-3.5-flash-lite --i-approve

## 2026-12-22 rev1 build + offline tests (user OK; NO model calls, no real key, no .env, no network; nothing run)

Before rev1, the dry run of the OLD script was run for all 4 models (user OK): exit 0 each, no key read, no network,
no file changed (checked with a marker file outside the project).

User decisions: new version under a NEW name, old files kept; balance printed after every read ("limit: none set (our
$1.25 cap is the guard)" when the key has no limit); spend stop ONE-WAY (stop only if the usage rise is MORE than the
summed cost + $0.001 after the 60 s wait and re-read; a smaller rise -> note, no stop); a failed after-read still stops;
new --balance read-only mode.

What rev1 does (paid_test_rev1.py):
- Every OpenRouter balance read (before / after / after the re-read) printed: usage, limit, limit remaining. A key with
  no limit is not stopped for that. A failed read prints "read failed (<scrubbed error>)".
- Spend check: within $0.001 -> match. Any mismatch or failed read -> wait 60 s, re-read once, then: bigger ->
  ALARM_STOP.json; read failed again -> ALARM_STOP.json; smaller -> note (log + screen), no stop, later models allowed.
  spend_check records now carry verdict (match / smaller / bigger / read_failed), stop, and note for a smaller rise.
  A failed FIRST after-read followed by a working re-read is judged on the re-read (the spend can then be checked).
- --balance: ONE GET to OpenRouter /key with OPENROUTER_API_KEY only, 60 s, no retry, no model call. Keeps only usage,
  limit, limit_remaining, is_free_tier (label never kept). 4 lines; on failure 1 scrubbed STOP line. Writes nothing.
  Refuses --model / --i-approve. --run / --dry-run without --model are refused.
- Unchanged: requests, prices, cap $1.25, order, rerun rule, pins, dry run.

Tests written FIRST (tests/test_paid_test_rev1.py = copy of test_paid_test.py + rev1 tests); before the script existed
the run stopped (paid_test_rev1.py missing). Mutation check: the rev1 tests run against the OLD paid_test.py (scratchpad
copy, outside the project) -> 25 FAIL, then the old script's argparse rejects --balance: the new tests do bite.
Changed ON PURPOSE in the copied tests: target script; temp folder tests/_tmp_rev1; FakeServer gains limit / free-tier
/ 401 / timeout options; the old test "still no match after the re-read -> ALARM" used a SMALLER rise (usage unchanged)
and now uses a BIGGER rise (+0.01 vs 0.0024); the smaller rise has its own tests (note, no stop). No other old test
changed.
Results: old tests vs old script 214/214 (output not saved again; test_output_2026-12-21.txt unchanged);
rev1 tests vs rev1 script 289/289.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | paid_test.py | OLD, unchanged | 67f4f5134bafaec85ff497f0127e05f1a4093974c3975e1f76f4e94e62f9edfe |
| 2026-12-22 | tests/test_paid_test.py | OLD, unchanged | 3832a2443b60bc06f95b6f9328849ef69517ab19572f49258100e0db446be5d2 |
| 2026-12-22 | paid_test_rev1.py | NEW: rev1 script | 1eb21bd7e1c76ba10cf4017da689b168256181ea0c8ec65b944bb5d72af68a6d |
| 2026-12-22 | tests/test_paid_test_rev1.py | NEW: rev1 tests | 84db022c22f15f718e7701d30c2ee090351d52c39d285d68a1ad6bfffd4a0b6d |
| 2026-12-22 | tests/test_output_rev1_2026-12-22.txt | NEW: 289/289 passed | 1feb270f9283db492f8d9ed05bdfe2eea614ed178ded1ef819cfaa5174df6d98 |

Commands (each only after the user's separate OK, from paid_test_2026-12-21/; use rev1, not the old script):
  python -I paid_test_rev1.py --balance
  python -I paid_test_rev1.py --run --model qwen/qwen4-35b-a3b --i-approve
  python -I paid_test_rev1.py --run --model mistral-5-nano --i-approve
  python -I paid_test_rev1.py --run --model google/gemini-3.8-flash --i-approve
  python -I paid_test_rev1.py --run --model google/gemini-3.5-flash-lite --i-approve

## 2026-12-22 Qwen real run (user OK; ONE run, paid_test_rev1.py 1eb21bd7...; no retry; no other model run)

Command: python -I paid_test_rev1.py --run --model qwen/qwen4-35b-a3b --i-approve   (09:01:07Z - 09:03:15Z, exit 1)
- Balance read once before (--balance, user OK): usage $0, limit $15, remaining $15, not free-tier; nothing written.
- DOC-14: HTTP 200, Alibaba / qwen/qwen4-35b-a3b, stop, schema accepted, tokens 2212/3422/2271, 34.51 s, $0.00136464;
  parse ok, scores 3/4/2/3/3 (15), 17 problems, copied 17 of 17; fully ok.
- DOC-08: HTTP 200, Alibaba / qwen/qwen4-35b-a3b, stop, schema accepted, tokens 2355/3405/2533, 30.35 s, $0.001308732;
  parse ok, scores 4/4/3/4/3 (18), 13 problems, copied 12 of 13 (problem 12: no " - " split point, so no copied
  sentence to look up; not loose either) -> NOT fully ok -> script STOP (exit 1). Both calls had already been sent.
- Spend: run cost $0.002673372. Usage change after: $0 (smaller) -> 60 s re-read: $0.00136464 (smaller, only call 1
  shown so far) -> NOTE, no stop (one-way rule). No ALARM_STOP.json. /generation lookups: HTTP 404 (not found yet; info only).
- Spent in the whole test: $0.002673 of $1.25. Qwen can not be run again (its calls had replies). Nothing fixed.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/qwen_qwen4-35b-a3b.jsonl | run log (append only) | 5d47f4be2c451420b3658adaa30a0c9b85fab5251ba1f403ac82e97b4078ef07 |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b_DOC-14_try1.json | raw response, byte for byte (not scrubbed) | 8940130858a37a603bf2e247bf13e1523535f17c4f5e84eff9fa456314ebbc61 |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b_DOC-08_try1.json | raw response, byte for byte (not scrubbed) | 28dd8914b71a665ad69152a10e199a56ff5fa06e22058c7a2535607e0ad4d1cb |

## 2026-12-22 Mistral 5 Nano real run (user OK; ONE run, paid_test_rev1.py 1eb21bd7...; no retry; no other model run)

Command: python -I paid_test_rev1.py --run --model mistral-5-nano --i-approve   (09:05:59Z - 09:07:04Z, exit 1)
- DOC-14: HTTP 200, mistral-5-nano, stop, schema accepted, tokens 2115/12617/12277 (thinking inside completion),
  65.29 s, cost computed $0.004007175 (2115 x 0.105/M + 12617 x 0.30/M). Reply = 2 parts: thinking (1 inner text,
  57,614 chars, skipped) + text (1,510 chars, JSON). Parse ok, scores 3/4/3/3/3 (16), 5 problems; every problem line
  has a " - " split point; copied found 3 of 5 (problems 1 and 3 not found, not even loose) -> NOT fully ok -> STOP
  (exit 1). DOC-08 NOT sent.
- Mistral route: no balance read (by design). No ALARM_STOP.json.
- Spent in the whole test: $0.006681 of $1.25. Nano can not be run again (its call had a reply). Nothing fixed.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/mistral-5-nano.jsonl | run log (append only) | 3392aa2187fd77f4789f4699eb7dd9b3639fce93f065d23b444f7b9b2ec9f49c |
| 2026-12-22 | raw/mistral-5-nano_DOC-14_try1.json | raw response, byte for byte (not scrubbed) | e3948f3439cb9cc3812e4096184e0c55ff2bf9606dd00022e66aa7147215e8b9 |

## 2026-12-22 Gemini 3.8 Flash real run (user OK; ONE run, paid_test_rev1.py 1eb21bd7...; no retry; no other model run)

Command: python -I paid_test_rev1.py --run --model google/gemini-3.8-flash --i-approve   (09:09:31Z - 09:11:32Z, exit 0)
- DOC-14: HTTP 200, Google AI Studio / google/gemini-3.8-flash, stop, schema accepted, tokens 1816/2634/2389, 18.44 s,
  $0.0112395 (usage.cost); parse ok, scores 4/4/3/3/3 (17), 3 problems, copied 3 of 3 (each line has " - "); fully ok.
- DOC-08: HTTP 200, Google AI Studio / google/gemini-3.8-flash, stop, schema accepted, tokens 1964/5919/5646, 39.94 s,
  $0.02366925 (usage.cost); parse ok, scores 4/4/3/4/4 (19), 4 problems, copied 4 of 4 (each line has " - "); fully ok.
- Balance before: usage $0.002673372 (= both Qwen calls; earlier lag caught up), limit $15, remaining $14.997326628.
  After: usage unchanged (smaller) -> 60 s re-read: usage $0.013912872 (+$0.0112395 = call 1 only) vs summed cost
  $0.03490875 -> smaller -> NOTE, no stop (one-way rule). No ALARM_STOP.json. /generation lookups: HTTP 404 (info only).
- Spent in the whole test: $0.041589 of $1.25. Gemini 3.8 Flash can not be run again (replies received). Nothing fixed.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/google_gemini-3.8-flash.jsonl | run log (append only) | 419206427670de8d78d517503476726eafba978929515d936c37aea088bdf211 |
| 2026-12-22 | raw/google_gemini-3.8-flash_DOC-14_try1.json | raw response, byte for byte (not scrubbed) | 25c8867d7a96a14c8226d58d2432e29f0a39d9e7590b3f2cd87511d618fd77dd |
| 2026-12-22 | raw/google_gemini-3.8-flash_DOC-08_try1.json | raw response, byte for byte (not scrubbed) | eef3fa590c6bc187aad776799baa0937c350a2dd28599608e17d282427cb2446 |

## 2026-12-22 Gemini 3.5 Flash-Lite real run (user OK; ONE run, paid_test_rev1.py 1eb21bd7...; no retry; no other model run)

Command: python -I paid_test_rev1.py --run --model google/gemini-3.5-flash-lite --i-approve   (09:19:21Z - 09:20:25Z, exit 0)
- DOC-14: HTTP 200, Google AI Studio / google/gemini-3.5-flash-lite, stop, schema accepted, tokens 1816/133/0, 0.68 s,
  $0.0008773 (usage.cost); parse ok, scores 4/4/4/4/3 (19), 1 problem, copied 1 of 1 (line has " - "); fully ok.
- DOC-08: HTTP 200, Google AI Studio / google/gemini-3.5-flash-lite, stop, schema accepted, tokens 1964/191/0, 0.98 s,
  $0.0010667 (usage.cost); parse ok, scores 4/4/3/2/3 (16), 2 problems, copied 2 of 2 (each line has " - "); fully ok.
- Template habit check (no reply text printed): both replies = one JSON string, the 6 schema keys in order, 5 scores
  are JSON integers; no "[n]", "[n]/4", "n/4", "n/20" or "Score:" anywhere in either reply.
- Balance before: usage $0.037582122 (= all earlier OpenRouter spend; lag caught up), limit $15, remaining $14.962417878.
  After: unchanged (smaller) -> 60 s re-read: usage $0.039526122 (+$0.001944) = summed cost $0.001944 -> MATCH.
  No ALARM_STOP.json.
- Spent in the whole test: $0.043533 of $1.25. All four models now run once; none can be run again. Nothing fixed.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/google_gemini-3.5-flash-lite.jsonl | run log (append only) | df6614113caf8506e3322490a29c04aa4d3907b8e324fd1edfc9b59901ab89f6 |
| 2026-12-22 | raw/google_gemini-3.5-flash-lite_DOC-14_try1.json | raw response, byte for byte (not scrubbed) | d702144b84ace409831a6cb80bed4a259d3233eb837d605dddce38e9cdd83706 |
| 2026-12-22 | raw/google_gemini-3.5-flash-lite_DOC-08_try1.json | raw response, byte for byte (not scrubbed) | 22772373a336a46442b68cbc54abe2b1111084257847f55865e97629e9d21010 |
