# flint_check_2026-12-20 — changes

## 2026-12-20 — built and tested (no model calls, no --run)

2-call test of `recursive/flint-v1.1:free` on DOC-01: one English call, then one Telugu call (Telugu only if English
is "ok"). Same frozen prompt_v2 + marking scheme v2 as the intellect-4 2-call test; both prompt hashes must equal
that test's prompts (EN f490187a…, TE 5d5f8884…) or nothing is sent. Not pilot data.

Request: POST `/chat/completions` with only `model`, `messages`, `max_tokens` 235929 (the provider's output limit) and
`provider {"order": ["recursive"], "allow_fallbacks": false}`. No temperature, response_format or reasoning settings.
Per-call timeout: 1800 s (run_config.json `request_timeout_seconds`, unchanged).
429 rule per language: up to 5 attempts; wait max(20 s, Retry-After); a wait over 300 s stops
(`retry_after_too_long`); after the 5th 429 stop (`rate_limited_after_5`); any other error, an empty reply or the
wrong provider stops at once. Hard cap: 10 model requests. Other requests: 1 public endpoints GET (no key) and
3 spend checks (before, after EN, after TE; numbers only, never the label). Refuses if local ':free' attempts in the
last 24 h + 10 > 1000.

Public endpoints page read on 2026-12-20 (no key): 1 endpoint, provider Recursive (tag recursive/bf16), status 0,
price 0/0, max output 235929, context 262144; lists temperature, response_format and reasoning (none are sent).

### New files

| file | sha256 |
|---|---|
| flint_call.py | ba7888b93f0cd125cf9e5f181fc816b16e3cc1710f2503e646d78671586149e8 |
| parse_flint_check.py | 378bf8cc85732ac5ad7bc45e7ea7dc4d334a7c4b66dd8e12b8678908a288b352 |
| tests/test_flint_call.py | daac2b3a4d7ea2516caeee88642c5362a131819b777e6a8d1ee8d6e457aee2b2 |
| tests/test_flint_call_output_2026-12-20.txt (45/45 passed) | 844d92524deeae6f39c60e743987fe3583842f31e45edd3541d6cefacddf8fc9 |
| tests/test_parse_flint_check.py | e6b9cef1a63fad624280d397d7e777b714b6168a2109c70e330ae1af8f25b91b |
| tests/test_parse_flint_check_output_2026-12-20.txt (12/12 passed) | 5a966a26cc359b858f82bdb8a4cc56f05672499ad00694239adb2cef607d6250 |

### Pinned inputs (read only, checked before use; the four imported files are checked before import)

| file | sha256 |
|---|---|
| pilot5_english_free/run_pilot.py | f4722ac72a1e764167fe136141a17b50cc2f928e74ccef3a662b217f4ef44d43 |
| pilot5_english_free/run_config.json | 07f9e17c83b0b7786748b4a30ec47279e1995d0e353e1f5c006366ca8e7b5534 |
| corpus_main/study_config/prompt_v2.txt | c1c9d8cca6365190c794bb91d85a74701698d6ecddccd750fba99b9308238110 |
| corpus_main/study_config/marking_scheme_v2.txt | 70eed6ed253edf0b4068fdbbbaaff0264183de6d76c891338f295343d75a6ca8 |
| corpus_main/study_config/build_prompt.py | 59eb6dc319bbefa68232c06d99edc8dd3695df9a547689782973b8d585313b80 |
| corpus_main/flaw_build/flawed/DOC-01/document.txt | ca32275e916667595ca2e6f7cbb5aa7bd0202f90f356bd114aaffd354ba67d5c |
| telugu_doc/telugu_doc_1.txt | 0bc7999487fefa5408e0d1ada6d0f939e8b06cea0bd2deb808ae541c98598e7f |
| intellect_check_2026-12-20/intellect_call.py | 1e64d737a8b1c9f1299dc9e2de57aaa32450b6e7cd1713f841f2ee013e1923f2 |
| intellect_check_2026-12-20/intellect_te_retry.py | 13466a56c249b520c3f296150e28b2680223ae119aa72f19be2eed1d8793d104 |
| intellect_check_2026-12-20/intellect_te_patient.py | eb7b5c09293f5b0920a6196d9ff815f47d315d7cd6d4b9016c2cc915ee423ba9 |
| parser_fix_2026-12-16/parse_reply_2026-12-16.py (parse script only) | 0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74 |

### Checks

- Both test files run once each with `python -I -B`; no __pycache__ anywhere in this folder.
- Tests use a fake client and a fake key; urllib is blocked; every test run writes only into temp folders.
- All 8,773 files outside this folder (.env not read, not hashed) have the same sha256 as before the build; none
  added or removed.
- No key, key part or key label in any file of this folder.

### Note on the language label (parse_flint_check.py)

Changed before the first test run, from the plan's wording: the label leaves out the copied sentences AND the fixed
format words (criterion names, "Score", "Problems", "None"), because those are always English and would otherwise
make every Telugu reply count as English.

## 2026-12-20 — the one approved run refused itself; start-up bug fixed (rev1), no model calls

### The refused run (14:24:59 UTC)

`python -I -B flint_call.py --run --i-approve` (approved once) exited 1 before any request of any kind: 0 model
requests, 0 endpoint checks, 0 spend checks; the key was never loaded. Screen output (2 lines):
`[start] 2026-12-20T14:24:59+00:00 argv ['--run', '--i-approve']` and
`REFUSED: run_stdout.txt already exists in flint_check_2026-12-20/; this run is never started twice`.
It left one file, run_stdout.txt, renamed (not deleted) to run_stdout_refused_1.txt; same hash before and after:

| file | sha256 |
|---|---|
| run_stdout_refused_1.txt (was run_stdout.txt) | 59da10f8b32639b7a68a55d4a57877f1332fe4a3519183c42ce0e6cec39ae0e4 |

### The bug

main() opens run_stdout.txt (the screen copy) and only then calls run(); run()'s "never run twice" guard listed
run_stdout.txt, so every real start refused itself. The tests called run() directly, never main(), so they missed it.

### The fix (rev1)

- flint_call.py: the guard (REFUSE_IF) is now calls_log.jsonl, FLINT_ALARM_STOP.json and ALARM_STOP.json
  (run_stdout.txt removed; ALARM_STOP.json kept, by the user's choice). The top note was updated to match.
  No other change.
- Other start-up files, checked: none trips a guard. Left as they are (the user's choice): run_stdout.txt is opened
  "create only", so if it exists a later start stops with a FileExistsError before any request; if a run stops
  after start-up but before any call is logged, prompt_sha256.txt is overwritten and attempts.jsonl /
  spend_checks.jsonl are appended to by the next run.
- tests/test_flint_call.py: the old "refuses when run_stdout.txt exists" check is now "run_stdout.txt does NOT block
  run()"; new test 10 starts the script through main(["--run", "--i-approve"]) in a temp folder (fake client, fake
  key, recorded sleeps, real files never written) and goes EN ok then TE ok. On the unchanged script (ba7888b9) this
  file gave 44/47 (the 3 new checks failed; output kept outside the project, sha256
  c8c3758d71e1d7eea7f56a7375f01128cbe172d1ca883c5f9f6c36d3c655db1d). On the fixed script: 47/47.
- parse_flint_check.py and its test: unchanged (12/12 again; rev1 output byte-identical to the first).

| file | sha256 |
|---|---|
| flint_call.py (rev1; was ba7888b9…) | 3eec2445f2ae729d962d6425608ac877691756a440d0ab149a47379a8c67efdb |
| tests/test_flint_call.py (rev1; was daac2b3a…) | 87e875b4423b0858f320971a191f995b9063a92ec708cddf4f40e6bfe94896c5 |
| tests/test_flint_call_output_2026-12-20_rev1.txt (47/47 passed) | d88490301ef5023bf2f6a283bb7087562d1176a5fb8001fb282355c16eeed346 |
| tests/test_parse_flint_check_output_2026-12-20_rev1.txt (12/12 passed) | 5a966a26cc359b858f82bdb8a4cc56f05672499ad00694239adb2cef607d6250 |

The first test outputs are kept unchanged. All files outside this folder: same sha256 as before the build, none added.
