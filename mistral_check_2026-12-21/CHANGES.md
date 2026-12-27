# mistral_check_2026-12-21: changes log

Checks that MISTRAL_API_KEY works. Three checks, each run only after its own OK from the user:

- A: offline. Key found yes/no, format fine / format problem. No network.
- B: one GET to https://api.mistral.ai/v1/models (no model call, no cost). Prints only HTTP status, the number of
  models, and the model names that contain "nano". After a successful run (HTTP 200 and a readable list) a rerun
  is refused; after any failure (401, timeout, ...) a rerun is allowed. Every run is logged.
- C: one call to a nano model only, max_tokens 20, "Reply with the word ready". Strictly one run: refused when
  check_C_log.jsonl has any record, and refused when the hard-coded allowlist is empty (it starts empty). No retry.

Key handling: load_mistral_key() is a copy of load_openrouter_key() in ../flint_check_2026-12-20/flint_call.py
(3eec2445...) with only the name changed. Scrubber = Scrubber in ../pilot5_english_free/run_pilot.py
(f4722ac72a1e764167fe136141a17b50cc2f928e74ccef3a662b217f4ef44d43), imported read-only and hash-checked before the
import, plus one extra layer: any piece of the key 6 or more characters long, and anything after "Bearer ", is removed.
The key, any part of it and its length are never printed or saved.

## Files

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | tests/test_mistral_check.py | created FIRST (expected answers before the script) | 2165bdccbb2b416fc389635a57ffef988d2eb9b4130f6c8058d0adf24a065206 |
| 2026-12-21 | mistral_check.py | created | 268a2670dc90b41d8ead0c97f5527e261422bb2c577565c85bfaa80ab1398494 |
| 2026-12-21 | tests/test_output_2026-12-21.txt | 86/87 passed; FAIL = source check | e004de3b86a4e07af72f87c11f8e52a08ec0ed38f2d7f88939b2bc0f7e5bb3c9 |

STOPPED 2026-12-21: 1 test fails: "source: only one print(), .env named once". The text ".env" with quotes appears 3 times (line 23 key path; line 140 name test for files like .env.txt; line 183 source label). Only line 23 points to the key file. Not fixed (rule: stop and tell). No network, no real key read, checks A/B/C not run.

### 2026-12-21 test change (user OK): source rule now "the key file path is named exactly once"

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | tests/test_mistral_check.py | rev1: one check changed: count of `ROOT / ".env"` must be 1 (was: count of `".env"`) | 89b2f02783dd91f3bd782a38cf558a0244fce3464969ce72a16990eeccdb2812 |
| 2026-12-21 | tests/test_output_2026-12-21_rev1.txt | 87/87 passed (old output file kept) | 39a75d91836f3cc49bfd04d55b40bb249579f3dc55960142f53fcf52af29a9db |
| 2026-12-21 | mistral_check.py | NOT changed, still 268a2670... | 268a2670dc90b41d8ead0c97f5527e261422bb2c577565c85bfaa80ab1398494 |

Checks A/B/C not run. Next: check A only after the user's OK.

### 2026-12-21 CHECK A run (user OK; offline, no network, no model call; exit 0)

Screen: .env file present; other .env-like files none; MISTRAL_API_KEY found yes (source .env); format looks fine.

| File | What | sha256 |
|---|---|---|
| check_A_log.jsonl | 1 record(s), append only | b8bd454ad5f4f5c4f79a538c0769b1eeb81a3ccec1effa53a8fc220a1723f8df |

mistral_check.py unchanged (268a2670...). Checks B and C not run.

### 2026-12-21 CHECK B run (user OK; one GET to /v1/models, no model call, no cost; exit 0)

Screen: HTTP 200; models in list 51; names containing "nano": none. STOPPED (user rule: no nano model found). Logged outcome is "ok" (HTTP 200 + readable list), so the script will refuse a rerun of B by design. Full list not saved (only count and nano names). Allowlist unchanged (empty); check C not run.

| File | What | sha256 |
|---|---|---|
| check_B_log.jsonl | 1 record(s), append only | 68d103544d56bf443662276406e2116b28e542e073872b1e7948c90bc2390fe3 |

### 2026-12-21 check B2 added (user OK: build and test only; no network, no real key read)

B2 = one GET to /v1/models; prints only HTTP status, model count and ALL model names (the "id" field of each entry,
i.e. the name used to call a model), sorted, one per line. Names made one-line-safe (control characters -> "?",
non-ASCII -> backslash escapes, cut to 120). Log check_B2_log.jsonl: count + names only, append only. Refused after a
success; allowed after a failure. Never touches the allowlist; no model call.

mistral_check.py changes (old 268a2670... -> new 914f462d...); check A/B/C code not changed:
- line 5: one usage line added to the docstring (--check B2)
- line 37: added `LOG_B2 = "check_B2_log.jsonl"`
- lines 252-311: added (blank lines + new section: safe_name(), run_b2())
- line 381: `choices=["A", "B", "C"]` -> `choices=["A", "B", "B2", "C"]`
- lines 393-394: added (`if a.check == "B2": return run_b2(...)`)

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | tests/test_b2.py | created FIRST (expected answers before the B2 code) | 54be044dad4ce733d7ff26fe79bd59bf4a0465a891b21aa1c67cf7c08a9b441f |
| 2026-12-21 | mistral_check.py | B2 added (lines above) | 914f462d3424524578c0170a233cde4eb44b597d8dca70d7676f563cdceae17e |
| 2026-12-21 | tests/test_b2_output_2026-12-21.txt | 27/27 passed | 3fa61da10393325655a0a207327a80c495ae6191da4bc7d5dc95c3c7eea50a9b |
| 2026-12-21 | tests/test_output_2026-12-21_rev2.txt | original suite re-run on the new script: 87/87 (byte-identical to rev1) | 39a75d91836f3cc49bfd04d55b40bb249579f3dc55960142f53fcf52af29a9db |

Real logs unchanged: check_A_log.jsonl b8bd454a..., check_B_log.jsonl 68d10354.... Allowlist still empty. B2 and C not run.

### 2026-12-21 CHECK B2 run (user OK; one GET to /v1/models, no model call, no cost; exit 0)

HTTP 200; 55 names (check B earlier the same day counted 51). No name contains "nano". Allowlist unchanged (empty); check C not run.

| File | What | sha256 |
|---|---|---|
| check_B2_log.jsonl | 1 record(s), append only | 8eac5d8cf23101c40aa96accb8b8bf482fefdbbe6140e342217607bd917ba49d |

### 2026-12-21 check B3 added (user OK: build and test only; no network, no real key read)

B3 = one GET to /v1/models; prints only HTTP status, model count, names containing "nano" (sorted, one per line), the
count of names not in the latest successful B2 record, and those new names (sorted). No successful B2 record -> says
so, no comparison. Same safe-name handling and scrubbing as B2. Own log check_B3_log.jsonl (append only); refused after
a success, allowed after a failure. Reads the B2 log only; B2 guard unchanged; allowlist untouched; no model call.

mistral_check.py changes (914f462d... -> 5895b0a2...); check A/B/B2/C code not changed:
- line 6: one usage line added to the docstring (--check B3)
- line 39: added `LOG_B3 = "check_B3_log.jsonl"`
- lines 313-375: added (2 blank lines + new section: run_b3(), starting at line 316)
- line 446: `choices=["A", "B", "B2", "C"]` -> `choices=["A", "B", "B2", "B3", "C"]`
- lines 460-461: added (`if a.check == "B3": return run_b3(...)`)

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | tests/test_b3.py | created FIRST (expected answers before the B3 code) | fca92a0ff875deb8a2cb05804b8791680c00f71dcfa6d0589493e4e2bf0c6937 |
| 2026-12-21 | mistral_check.py | B3 added (lines above) | 5895b0a28c556b14e5e5a7449718e4514f4218630d9401dea49784e34b82fe28 |
| 2026-12-21 | tests/test_b3_output_2026-12-21.txt | 32/32 passed | 2749a4ddf98da6a045b8af207de9344d58bb9ec8aff6e260037db929efe169dd |
| 2026-12-21 | tests/test_b2_output_2026-12-21_rev1.txt | B2 suite on the new script: 27/27 (byte-identical to earlier output) | 3fa61da10393325655a0a207327a80c495ae6191da4bc7d5dc95c3c7eea50a9b |
| 2026-12-21 | tests/test_output_2026-12-21_rev3.txt | original suite on the new script: 87/87 (byte-identical to rev2) | 39a75d91836f3cc49bfd04d55b40bb249579f3dc55960142f53fcf52af29a9db |

Real logs unchanged: check_A_log b8bd454a..., check_B_log 68d10354..., check_B2_log 8eac5d8c.... Allowlist empty. B3 and C not run.

### 2026-12-21 CHECK B3 run (user OK; one GET to /v1/models, no model call, no cost; exit 0)

HTTP 200; 71 names; nano names: mistral-5-0-nano, mistral-5-nano; 16 names not in the B2 log. Allowlist unchanged (empty); check C not run.

| File | What | sha256 |
|---|---|---|
| check_B3_log.jsonl | 1 record(s), append only | e14c966ca83450a52dd5ad4e947a7d28654a79febff1c45aae1aac3630808cbc |

### 2026-12-21 allowlist + check C change (user OK; no network, no real key, no model call; C not run)

1. NANO_ALLOWLIST = ("mistral-5-nano",): exactly one name. mistral-5-0-nano, mistral-large-4, any other name and any
   name without "nano" are still refused (tested).
2. Check C: max_tokens 20 -> 500 (reasoning model; thinking could use up 20). Logs finish_reason and the reasoning
   token count (usage.reasoning_tokens, else usage.completion_tokens_details.reasoning_tokens, else "not in response");
   prints "[C] finish_reason: ..." after "model returned".

Test expectations were changed FIRST; against the old script they failed as expected (main 78/97, B2 26/27, B3 31/32).
B2/B3 tests: only their "allowlist still empty" check changed to "allowlist unchanged (exactly mistral-5-nano)".

mistral_check.py changes (5895b0a2... -> fb4ca5f1...):
- line 7: docstring "max_tokens 20" -> "max_tokens 500"
- line 34: MAX_TOKENS = 20 -> 500
- line 36: NANO_ALLOWLIST = () -> ("mistral-5-nano",) (comment changed)
- line 397: on-screen request line "max_tokens 20" -> "max_tokens 500"
- line 426: added (read finish_reason from the reply)
- lines 433-437: added (finish_reason text; reasoning token count)
- line 441: added (print finish_reason)
- line 447: two fields added to the result log record (finish_reason, reasoning_tokens)

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | tests/test_mistral_check.py | C expectations updated first (+10 checks) | 922fefe8f17a4ee7ec07469a128bd087ee8c8b9e1338c3aab9720169f9c614f3 |
| 2026-12-21 | tests/test_b2.py | allowlist expectation only | 0a5aec44f9a51c19331d7968eb750766908c5677e27c40f92b1358aa47481411 |
| 2026-12-21 | tests/test_b3.py | allowlist expectation only | 833699ae49027ddd931c695f4f55ff9948270ac99cb275335db23b580cc37f3a |
| 2026-12-21 | mistral_check.py | changes above | fb4ca5f136d16f7dc126886a0a42c9558e1c4c20a16bb0283e9f841160fc11e9 |
| 2026-12-21 | tests/test_output_2026-12-21_rev4.txt | A/B/C suite 97/97 | 2b0ec60171e1da9882830dbc362be1f9410bf5a73814a7d0c25cf2a9450cda40 |
| 2026-12-21 | tests/test_b2_output_2026-12-21_rev2.txt | B2 suite 27/27 | 695d49b9e9c7775a5275d970ce19bee1463787fc1b394f24f5cbbaf2b0312d45 |
| 2026-12-21 | tests/test_b3_output_2026-12-21_rev1.txt | B3 suite 32/32 | 191c4008b0cd4d400c5cfb5a0c30a819509b995d16d8d163da03b0235d7755da |

Real logs unchanged (A b8bd454a, B 68d10354, B2 8eac5d8c, B3 e14c966c). No check_C_log.jsonl exists. Check C not run.
Command for check C (only after the user's OK): python -I mistral_check.py --check C --model mistral-5-nano

### 2026-12-21 CHECK C run (user OK; one call to mistral-5-nano; exit 1)

HTTP 400, error (scrubbed): "temperature is controlled by reasoning_effort for this model; omit it or use 1.0." (type invalid_request_invalid_args, code 3051). The request sent temperature 0. STOPPED: no retry, nothing changed. The log now has a record, so the script refuses any further check C run by design.

| File | What | sha256 |
|---|---|---|
| check_C_log.jsonl | 2 record(s) (started + result), append only | 18a3f892f31ac27c58da1a1ae0d2e0205a99e8c87d83d7433a7beaf44d700144 |

### 2026-12-21 check C: no temperature + new rerun rule (user OK; no network, no real key, no model call; C not run)

1. The check C request body no longer has a temperature field (and never had reasoning_effort): the model's defaults.
2. Rerun rule for check C only: a rerun is allowed only if EVERY earlier run in check_C_log.jsonl was rejected before
   the model answered (result = http_error, HTTP status 400 or above, no usage / token counts / reasoning tokens /
   model_returned / reply, and every 'started' has a result). Anything else (an ok run, a reply, token counts, a timeout
   with no status, a 200 with an unreadable reply, a 'started' without a result, an unknown record) -> refused as before.
   When a rerun is allowed, the screen says so and the log gets a 'rerun_allowed' record with a plain note.

Test expectations changed FIRST (the old script failed them). Rule changed on purpose in these older tests:
- "C after 429: second run REFUSED" and "C after 500: second run REFUSED" -> now ALLOWED (no tokens, no reply).
- Wording only: the refusal text (C_TWICE) and the STOP text ("check C failed; no retry") in the expected lines.
- "C ok: body ..." now also checks there is no temperature and no reasoning_effort key.
New: 17 checks (12 hand-made log cases, refused after timeout / unreadable 200 / a later reply, and a READ-ONLY check
that the real check_C_log.jsonl would allow one rerun; its hash 18a3f892... is unchanged).

mistral_check.py changes (fb4ca5f1... -> 570339bf...):
- lines 16-19: docstring for check C rewritten (was lines 16-17)
- lines 381-404: added (ANSWER_KEYS, c_rerun_allowed(), blank lines)
- lines 410-412: the "any record -> refuse" guard replaced by c_rerun_allowed() and a new refusal text
- lines 423-427: added (rerun note on screen + 'rerun_allowed' log record)
- line 430: `"temperature": 0` removed from the request body
- lines 446, 451, 461: STOP text "it will not be run again" -> "no retry"

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | tests/test_mistral_check.py | C expectations updated first | 7a1d60fba94b1a5ac635ff6080c37076e11abc035b0b7fd83758fa1ff5d87a77 |
| 2026-12-21 | mistral_check.py | changes above | 570339bf293b0a5aa60e9b96984709168f002a3e32437db03c9c4276d7d2972f |
| 2026-12-21 | tests/test_output_2026-12-21_rev5.txt | A/B/C suite 114/114 | 87e22c0f0e6eee83cb58ffbf34c4188dd26a38d57bdadfd22e7544ec29bf4ec7 |
| 2026-12-21 | tests/test_b2_output_2026-12-21_rev3.txt | B2 suite 27/27 (byte-identical to rev2) | 695d49b9e9c7775a5275d970ce19bee1463787fc1b394f24f5cbbaf2b0312d45 |
| 2026-12-21 | tests/test_b3_output_2026-12-21_rev2.txt | B3 suite 32/32 (byte-identical to rev1) | 191c4008b0cd4d400c5cfb5a0c30a819509b995d16d8d163da03b0235d7755da |

Real logs unchanged: A b8bd454a, B 68d10354, B2 8eac5d8c, B3 e14c966c, C 18a3f892. Check C not run.
Command for the check C rerun (only after the user's OK): python -I mistral_check.py --check C --model mistral-5-nano

### 2026-12-21 check C rerun (user OK; one real call to mistral-5-nano; no retry)

Command: python -I mistral_check.py --check C --model mistral-5-nano (exit 0)
Result: HTTP 200, model returned mistral-5-nano, finish_reason stop, tokens prompt 20 / completion 42 (of which reasoning 38) / total 62,
0.54 s, final text "ready", cost not in response. Log events now: started, result (400), rerun_allowed, started, result (ok).

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | check_C_log.jsonl | after check C rerun (was 18a3f892...) | fea07b0fb515728d26d1eaee55b5c3e976627bbe91fef99db4cbf01e13b7b395 |
