# intellect_check_2026-12-20: changes list

No model calls. No real key used. Nothing outside this folder was changed (run_pilot.py, run_config.json,
study_config/, telugu_doc/ and the pilot folders are read only; their hashes are pinned in intellect_call.py).

| Date | File | Change | sha256 |
|---|---|---|---|
| 2026-12-20 | intellect_call.py | created: 2-call test of prime-intellect/intellect-4:free (EN DOC-01, then TE DOC-01), pinned to PrimeIntellect, no fallbacks, one attempt per call, wall-clock start/end/seconds per call in calls_log.jsonl | 1e64d737a8b1c9f1299dc9e2de57aaa32450b6e7cd1713f841f2ee013e1923f2 |
| 2026-12-20 | tests/test_intellect_call.py | created: fake-client test, no network (runner's http() replaced in-process, urlopen blocked), fake key | 80ae8f94f15a941efb14b992106a7791cd199cda1d0ed6897589e35c2196735b |
| 2026-12-20 | tests/test_output_2026-12-20.txt | fake-client test result: 36/36 passed | 312fb340cd126587cbd8838e940f8eeb04b0f35e5cf9b4fc0eeca89f8eb215f1 |

Real calls NOT run. They need the user's --run --i-approve.

## Real run 2026-12-20 (user typed --run --i-approve)

2 requests sent: EN ok (122.6 s), TE HTTP 429 (upstream rate limit at PrimeIntellect), not retried. Spend 0 before and after. Exit 1.

| File | sha256 |
|---|---|
| parse_check.py | fd4c652261b1cb7402beb3aeefea433868a01423b2bb4278a101867b9f6a51a9 |
| run_stdout.txt | 5871fe8aada28a367d10f8cdb641cba6cbc379007923b01ff0be4b8c7186a845 |
| calls_log.jsonl | af1a91a1b4dfa26734a0a801fbb97d119d5ec866197765913f440ed0fde32ae1 |
| attempts.jsonl | 32db7caae5b77b08d436bd6306a02b93304e89b98d48f8028d69d16f14bbd6bf |
| spend_checks.jsonl | e5e58a94e5d0a97d9718920fadfbc2aea421d1ab21650502240eb91ba02c36c1 |
| prompt_sha256.txt | 38fa583a8336fa46c1bd59032f0ac939795be1f5dbd746f8d53ddcf28bfe04bc |
| EN_raw.json | 88e4f875e85bb54e65ddecef8162fea37743fc4eb37981c25a2ac65b4a5647e7 |
| EN_reply.txt | 4cbfd4168832fd349b50ca00d2c724036cb231cbf1f005aca254cc11560e9ba4 |
| TE_failed_raw.json | 5aba6b6573d88c1a2b3d6301e4deff063d201bf6a9c71bcc22d8b18fe817b20b |
| parse_check.txt | a58d90052b63d130824c2b06341720655392ea963684df126d5f580e99ac34cd |
| parse_check.json | 18c861efd0be86a44b07a376960670c25ed86c5c89e0505ee5ea361592d15fd9 |

parse_check.py: created 2026-12-20 (parse check, no network; prints counts only).

## Telugu-only retry (built 2026-12-20; real call NOT run, needs --run --i-approve)

| Date | File | Change | sha256 |
|---|---|---|---|
| 2026-12-20 | intellect_te_retry.py | created: one Telugu DOC-01 call, same prompt (5d5f8884) and settings as intellect_call.py; own te_retry_* / TE_retry_* files; logs full error body, time, Retry-After and rate-limit headers; no retry | 13466a56c249b520c3f296150e28b2680223ae119aa72f19be2eed1d8793d104 |
| 2026-12-20 | tests/test_intellect_te_retry.py | created: fake-client test, no network, fake key | d065e4f46d94f409ad89110118bff16752f99244993c2cac2daafd2414c4c297 |
| 2026-12-20 | tests/test_te_retry_output_2026-12-20.txt | test result: 36/36 passed | 6edfd8bfcfc72b75ea25104a7b8db154407a23d93b64ef1854e0175c36a62b88 |

### Real Telugu retry 2026-12-20 09:04 UTC (user typed --run --i-approve)

1 request sent: HTTP 429 after 0.2 s (upstream_provider_shared_pool at PrimeIntellect, Retry-After 1), not retried. Spend 0 before and after. Exit 1. No reply, so no parse check.

| File | sha256 |
|---|---|
| te_retry_run_stdout.txt | 6023dcadb23e0954643de97e74ecce86de407a80f25ec84b9b6b0a96be1113d0 |
| te_retry_calls_log.jsonl | 8a75db0541fca62ad2d2053060b88170ef67a4bec59c5ebffc58265aa5abaae0 |
| te_retry_attempts.jsonl | 87bccb764e8d2a8167d5165ee1c2a5910e20419c0524604377265b5eb3669e2e |
| te_retry_spend_checks.jsonl | d826fa703279a91264c32e1ccdf28e8bbc4a3632935b2a22c057c5fbc418abf6 |
| te_retry_prompt_sha256.txt | e08d75df05dae3964717af836bba68a80d973b9aa9348e2fbefc8771ce793f5c |
| TE_retry_failed_raw.json | 5aba6b6573d88c1a2b3d6301e4deff063d201bf6a9c71bcc22d8b18fe817b20b |

## Patient Telugu retry (built 2026-12-20; real call NOT run, needs --run --i-approve)

intellect_te_patient.py: same request, pin, prompt (5d5f8884), endpoint check and spend check as intellect_te_retry.py (imported read only, pinned 13466a56). Up to 5 attempts, one at a time; after a real 429 waits max(20 s, Retry-After); stops at the first success, on any non-429 error, after 5 attempts, or if the wait would exceed 300 s (logs retry_after_too_long with the value, exit 1). Spend checked before the first and after the last attempt. Own te_patient_* / TE_patient_* files; refuses without exactly --run --i-approve or if its own log or an alarm file exists.

| Date | File | Change | sha256 |
|---|---|---|---|
| 2026-12-20 | intellect_te_patient.py | first build (superseded) | 6e4ee03946a8c886871e22b6ef70f3de2e076b6afc71d6ddb486bc251b48e629 |
| 2026-12-20 | tests/test_te_patient_output_2026-12-20.txt | first test result: 35/36 (FAIL: success log line had no retry_after_header) | 36ae44b35a7d58ecda1e5c6bd88e26a070882e493733b6a0ad8020fdb0918d6c |
| 2026-12-20 | intellect_te_patient.py | rev1 (user's fix choice): "retry_after_header": None on the success line; 300 s cap (MAX_WAIT), stop + retry_after_too_long | eb7b5c09293f5b0920a6196d9ff815f47d315d7cd6d4b9016c2cc915ee423ba9 |
| 2026-12-20 | tests/test_intellect_te_patient.py | fake-client test, no network, fake key; test strict as before + one cap test (3g, Retry-After 301) | 4f135a7e4633f7b465ed664ab8a9f4d974b245228624c6805500fa8f29cda5fe |
| 2026-12-20 | tests/test_te_patient_output_2026-12-20_rev1.txt | test result: 37/37 passed | 40195870fa814e22ca838c950623af9bae85ba39d30fb016cf488655ef76c669 |

Real call NOT run. Run: python -I -B intellect_te_patient.py --run --i-approve (worst case about 5 x request time + 4 x 300 s).

### Real patient Telugu run 2026-12-20 09:44-09:47 UTC (user approved one run)

Worked on attempt 1, exit 0, 194.4 s, spend 0 before and after, local daily count 4 of 1,000.

| File | sha256 |
|---|---|
| te_patient_run_stdout.txt | 877ab87fba9ed42ec84fceff521f9793e46ba2ef6489185c0c08894d29d887b4 |
| te_patient_calls_log.jsonl | 880442dcb81ffd5771355c71e507d398a2a5fd68a5acaca04f85d8b23a0a9a51 |
| te_patient_attempts.jsonl | 62d01f4d94e668756e37ae2b2e9e63ad8e6d86f53123dca6e139793de0c09286 |
| te_patient_spend_checks.jsonl | ca188d9ed059038f46220b98dd9f0032483f49b684e466e912da0d19ac275460 |
| te_patient_prompt_sha256.txt | 1121bc4e0808ef3b93ada02b11d1769212f63eb6227bac578388916d17e4a455 |
| TE_patient_raw.json | 19ab8b3da222743425bfc26c382fcb66f39744b3a5c304f449c70fd547a73209 |
| TE_patient_reply.txt | 6d88cd2f34114900109a99c343e957532874da06f8a8d5aaa25bc5cc89a897c0 |
