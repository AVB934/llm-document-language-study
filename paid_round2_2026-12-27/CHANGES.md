# Changes: paid_round2_2026-12-27 (PILOT round 2)

## 2026-12-27: built and tested offline (user OK for building and offline tests only)
- No model call, no test call, no key read, no --unseal. No older file changed.
- Test run 1: 63/63. Then two changes: test calls refused before an answer can be sent again with --retry-rejected, and the
  tests were split into parts A, B and C that run at the same time.
- Test run 2 (final code): A 35/35, B 32/32, C 9/9. The 6 safety checks run in every part, so 64 different checks.
- The run 1 output belongs to the earlier version of run_round2.py and parse_round2.py.
- Next step, waiting for the user's OK: the 4 test calls.

| File | sha256 |
|---|---|
| parse_round2.py | 31747389c8f3d3e83b906e44eb9a79d3866ad5e10eb77e232f6969ef85d07ba7 |
| run_judge_round2.py | 5c7d74f182a74b7a034b769a1988cd9dafb7de139228f231d7cc1b45de475d0c |
| run_round2.py | 923b9a3028a86de157af199e51b6c18a36dd713ef37fa8736efd0d52a92ef0f7 |
| round2_config.json | 4e51826c62373543acd23fa62dec3018940d95352a0d8dfdb5bf94f83bd77047 |
| run_order.json | d0172f053fc4b2322e33be12916a37fba882c6e5a1a1891f5df86402eff96501 |
| settings_round2.json | 524d37e304a6a7c3bbeef2d49b13ad50ab9815784f0ae997aeebb846a6d3bd23 |
| PLAN_paid_round2_2026-12-27.md | de98f31aabd617872b726dd7d1014fb6ebcda171f90531601365e10823f3d64c |
| README.md | 20617878c5a7635826b948fb29a201eaedeb03492c278f0fb5e39749620da4e4 |
| judge_freeze_round2_2026-12-27.md | 589ff5f0dfaae679930d7cbf961feb94dd36eba40c6236056aa8bf1fa5138756 |
| test_calls/round2_config.json | 4cabffe11bb4d8f17de65a0f5d964b0f751e7ef8b060d414756eaeb9a133c9e4 |
| test_calls/run_order.json | de15698d57eb1a729293a3897eec952b7b487fd1d99acd1e38afaddc8b8ed6b6 |
| tests/test_output_2026-12-27_run1.txt | d07cebedc3eb9145cd1cdd8ab02639c30cee80b185ab9e27ebea24936d956c18 |
| tests/test_output_2026-12-27_run2_A.txt | d6963c9374874031c405e8a8c0d0d873897006e6702edb101c19f1ddd33b331b |
| tests/test_output_2026-12-27_run2_B.txt | d6c979d0959488df2ecf4762234e07f890233a5ff455f2afd7a45cbc290d9263 |
| tests/test_output_2026-12-27_run2_C.txt | fb8b2a5a1d0b811cc521b8eb2c35fb32de86703b566e2a8c11c1398d41154f7f |
| tests/test_round2.py | 236eeaaa75e9dea3526243b5ea831b136078b3b9ab2771ddc3ada690b8fda48d |

## 2026-12-27, later: calls made, Flash-only parser, blank hand-mark sheet (each step with the user's OK)
- Test calls: 2 Mistral 5 Flash (usable), 1 GLM 5.4 (failed); then the GLM 5.4 test with a 32,000-token limit (glm_32k_test.py, 3 sent,
  1 usable, stopped after 2 failures). GLM 5.4 is left out of this round.
- Study replies of Mistral 5 Flash: 120 of 120 answered, $0.717118. Logs frozen (final_hashes.json), then parsed: 120 of 120 ok.
- New: parse_round2_flash.py (parse_round2.py unchanged, one model expected instead of two) and handcheck_flash10/ (blank sheet, 10
  replies, blind). handcheck_flash10_pick.csv links the sheet to the reply codes: do not open it before the marks are locked.
- Offline tests of both: 22/22 (run 2). Run 1 printed 21 PASS and then stopped with an error in the test's own clean-up (a zip file left
  open); only the test file was corrected.
- Judge not run. The raw reply files are not listed here.

| File | sha256 |
|---|---|
| parse_round2_flash.py | 96afca72a79fd60bcb3e87db6a49db4b740bb3734d2948da9aceff2bbe16c0e8 |
| glm_32k_test.py | 7b0a36960dd24d2345234497cdb12630427bcd01355653445b008b1366f8eb5c |
| final_hashes.json | 1ca2da0662061487aaec56b339479dbd4cf970012a66af77c20018b540f47077 |
| handcheck_flash10/build_handcheck_flash10.py | 589a90375d1a492f2564f15bb539a9fda9198a196f2c051b192d5dc85d243055 |
| handcheck_flash10/handcheck_flash10_pick.csv | f3a936f052d6262b95b59e1cd576cafa8c2c79384aaf83ed478a21b7842a3a99 |
| handcheck_flash10/handmark_flash_10_easy_layout.xlsx | c9c391a9b90db4cc63ff6251608a9dfa1972bbdc3dfad37c8ae90a7003e9770b |
| handcheck_flash10/hashes_handcheck_flash10.csv | f96df750ab6bdecbf170d1570192ccf85dd1ea3f7a938a79e4f8f0f88128cfea |
| judge_inputs/judge_inputs_round.jsonl | 7b5c1a0bb6063a0021b10fe5801a70ad129d0ba2f26eda38084cdb04da8ed1d3 |
| judge_inputs/meta.json | 1b57d705a2b73c8cc1ee81789e61687537936fa61a869393ccafbb08e36f80c6 |
| parsed/code_key_round.csv | f2a3b795a96e61444f4730978b17fb27a4ddd6d0a6c749c73a3995748591fb77 |
| parsed/hashes.csv | 4a57ca23c9d9da56c67639e1b6e70b5ab86ea1fdcc89a0efbebd720aa075dd7f |
| parsed/left_out.csv | 8894a87c87c7a9050099cdad8b93247766f07539b81806ae1de0f545b3a80043 |
| parsed/parsed_round.jsonl | 1d618088c643856e157e844ebb95b5ee5d6bfd126e7278ee2b9484fe91bb714d |
| parsed/reply_table.csv | 11866881966ab835857af5e4fc2e22236d1e750ebb83172812831b7984cf7c5c |
| parsed/report.txt | 5b2c10dd43fd11685f33152da47d377dc14b44b467f5eedc973847de3e915158 |
| logs/mistral-5-flash.jsonl | 58073c414791da7e60b99945d46428309709457b909e81a7d8da05c29b693b6b |
| test_calls/logs/mistral-5-flash.jsonl | faa72c296510c2053b3ea6a7f232ec430168dc068048dfbb6cd4b122e15b80f4 |
| test_calls/logs/zai-glm-5-4.jsonl | 2b39a67ac976aebd20b95ad60c20841e443323b2188ee09fb68f275a6a041b99 |
| glm_32k_test/docs.json | f495a296ef03a049966d7d002f58a1d57c5dd5d58fb45b60c541897bb234178d |
| glm_32k_test/round2_config.json | f08fb140c4deb57d0d1420a50590b56936b57a421e0955cfe898e8cb78047170 |
| glm_32k_test/run_order.json | 4ae3edc9411db5af65f62c4d18ad2634523bf276cce1a201ab506f181682aa2e |
| glm_32k_test/logs/zai-glm-5-4.jsonl | 4fe663be846c669a3eac91ac32986782aced2027dbdfe28021dd62a90c0b16bf |
| tests/test_flash_parse_sheet.py | 3e9db73b84f59b20a2dd2d61b2730c139282f15cc14702f69d1e53e2b7ba5b39 |
| tests/test_glm_32k.py | 0f78bbf8b571a7081501a11bbc97477315076bc98eeaabb8111d5a7f7959cc64 |
| tests/test_output_flash_parse_sheet_2026-12-27_run1.txt | 8e8822b7362590042b893d948c7d051232f35798d5142c251afc69aae3706f4f |
| tests/test_output_flash_parse_sheet_2026-12-27_run2.txt | e406bcdbd322de4c875ec6d5f3dca267d35d04df9e2606ffeaead577c1b10778 |
| tests/test_output_glm_32k_2026-12-27.txt | d78b9c8babd0a5e6c626afb6b9df93c78e4f078598080a2eb77b022f78af5e1b |

## 2026-12-27, later: hand marks locked, pass rule set, Flash replies judged (each step with the user's OK)
- Hand marks: all 40 boxes hold 0 to 3. The marks were saved in the sheet itself, so the hash of the blank sheet in the table above no
  longer matches. That is expected; the row below replaces it.
- Order in time: marks locked 14:04:12 UTC, pass rule recorded 14:05:13, first judge answer 14:05:19.
- Pass rule: L2 kappa of 0.70 or more on the 40 marks.
- Judge run: 120 of 120 usable, 0 failed, $0.044062 of the $1 cap. SEALED: no answer, total or comparison was opened. No --unseal.

| File | sha256 |
|---|---|
| handcheck_flash10/handmark_flash_10_easy_layout.xlsx | 3bc487db077fcd7f0ee79cac9eea3e6e636d1596e68ace02062ef4f8b3d996ef |
| handcheck_flash10/hashes_locked_flash10.csv | 4e55ab06674afbb151947e3e40be659a4db3519803e65d6c88ba691086b6bb60 |
| handcheck_flash10/pass_rule_flash10.md | 6c22b071cb7b456994a0745022d84c566fd82a8c05231f72156c0a7ef9bf1ab5 |
| judge_runs/round2/calls.jsonl | 4f2adab2c30d45ce39f2c88b770260464d84c987344c76a392428aabce2781b7 |
| judge_runs/round2/messages.jsonl | ab66dee40a2ff95d8a73f0d0b465ee6cc9d61dfd00f722185103ceca08561ad4 |
| judge_runs/spend_log.jsonl | bff18fe328a0abba1a55cd9460c24bd473ff996e44528151920dd287f6519a98 |

## 2026-12-27, later: first comparison, 10 replies (user OK for this one job)
- compare_flash10.py built and tested offline (26/26), then run once with --unseal. Result against the pass rule: NOT PASSED.
- The numbers are in compare_flash10/out/results.txt and are not repeated here.

| File | sha256 |
|---|---|
| compare_flash10/compare_flash10.py | e708eaa9ca2d2801bffa1bcf57cec36581de62a95f103758f4ad5c7011a13279 |
| compare_flash10/out/disagreements.csv | 155d741fd965d18599d8a4185a004540a78f047597c27bbe95a7c81dfa3fb8c1 |
| compare_flash10/out/hashes.csv | 0049591fe7f28d3579bcb07992acd8da99e84eedc0ceade261a37760af6bfdfb |
| compare_flash10/out/results.txt | deb97a6bc08a8ed6788dd00f1345bcb03df28ef30ebae6632368a7b3a5b15377 |
| compare_flash10/out/summary.csv | 301df1bf3061feb741dae6cb0c7ed68f803cbfbfa60f31fc0b3a21f6c1b06f72 |
| compare_flash10/tests/test_compare_flash10.py | 425879d4cb5890fd57d3deb8ea90ed025b3380fb2b654aad0e9976b6fad82bf8 |
| compare_flash10/tests/test_output_compare_flash10_2026-12-27_run1.txt | 199f215ec40ce7fcf7cb6812199fc8b9f41468b0532c6d7a6c3db2cb2086a9a6 |

## 2026-12-27, later: second hand check prepared, 24 new replies (user OK for building and offline tests only)
- Pass rule recorded 15:09:06 UTC, before the replies were picked and before any result of this check was opened: L2 kappa of 0.70 or
  more on the 96 marks. Percent agreement is extra information only. This is the only further check. Both checks will be reported, and
  the first stays NOT PASSED.
- Blank sheet: 24 replies, one for each of the 24 documents, drawn at random (fixed seed) from the replies that list at least one problem,
  without the 10 already marked. 96 empty boxes, same layout. The judge had already answered these replies; its answers stay sealed.
- The hash of the sheet below is that of the blank sheet. It will change when the marks are saved.
- compare_flash24.py: built, NOT run on the real sheet. It stops until the marks are locked in hashes_locked_flash24.csv.
- Offline tests with made-up data: sheet 18/18, comparison 33/33.

| File | sha256 |
|---|---|
| handcheck_flash24/pass_rule_flash24.md | b72f245aeb4b746817b7daa1703780ad1d591bab679c80069b4643818eb59124 |
| handcheck_flash24/build_handcheck_flash24.py | e0d8ad52add330a2bfb8b0fd45e6bf8775e994bd9c75d80a3a1bbeb251370d38 |
| handcheck_flash24/handmark_flash_24_easy_layout.xlsx | 0021e31db0503c40a2b109dacdf462fc3f4fc3ae2e982783c90ac7008153ac63 |
| handcheck_flash24/handcheck_flash24_pick.csv | e1e88a414e3ef2ad74aaecf398b9fed80bb4d8775d4aef67dba51bca5b2c3cc3 |
| handcheck_flash24/hashes_handcheck_flash24.csv | 6e86c923da231d82b720c4760f4a432bc234d50d253c0d3dfc85ebac7b9c41dd |
| handcheck_flash24/tests/test_build_handcheck_flash24.py | 7151a1e7983ff11e94b56e7983a33191d9454ee4472a0e989c1cc7457384b0c3 |
| handcheck_flash24/tests/test_output_build_flash24_2026-12-27_run1.txt | 8912b99ca8e459e5ec4ba04f95f7a4e1daedec9a26a1316a53be3ec9ecb074fe |
| compare_flash24/compare_flash24.py | 94d39f4f2e7b3e8e8db55953cb6b27bec3903c53d463e1ba70098d6e0bdd03f4 |
| compare_flash24/tests/test_compare_flash24.py | 47f37db2cd224bb6b84f3b401ef0bb29192a3c2b27481c90b715afabd090cfc7 |
| compare_flash24/tests/test_output_compare_flash24_2026-12-27_run1.txt | 9fcd4ea566607b14b03e8c5637a6510d22e40730007030d5aa1a06079ed41bb7 |

## 2026-12-27, later: second marks locked, second comparison and Flash results (each step with the user's OK)
- Hand marks: all 96 boxes hold 0 to 3, locked 15:31:07 UTC. The marks were saved in the sheet itself, so the row below replaces the hash of
  the blank sheet in the table above.
- compare_flash24.py run once with --unseal: L2 kappa 0.636, NOT PASSED (rule: 0.70 or more). First check: L2 kappa 0.459, NOT PASSED.
- results_flash.py (offline tests 26/26) then run once with --unseal, on all 120 replies. Its flaw figures depend on the judge, which did not
  pass either hand check, so they are reported with that warning.
- Today's Flash files, with the two pick lists, copied to github_repo/. README and hash list there updated. No git, no upload.

| File | sha256 |
|---|---|
| handcheck_flash24/handmark_flash_24_easy_layout.xlsx | 35d405997967d3dfd045fafeaba349903ee556ac71bd4eb7a83be3aa39d976d7 |
| handcheck_flash24/hashes_locked_flash24.csv | ec6d86a057071f6e88482ecb968017510363a6941b37c05c7270d5a08ba6f1ad |
| compare_flash24/out/disagreements.csv | 892dcbd865a2fd61d29c3aa64b8452846ebc7e4b23e71aeed1563092b4c9cc6c |
| compare_flash24/out/hashes.csv | ebbdb2b881cd32093c373424a72fc63317be97408073b14cc1ca36767e84d68f |
| compare_flash24/out/results.txt | 936ac9b8013797fcdd2eb11fb70f4af5f55a985134de15e2e04cee7f54e18ded |
| compare_flash24/out/summary.csv | 926d0926bdfbb8d6ebf969f84822e9b65c5bbeb584a89b7230a169f9aa6296e8 |
| results_flash/out/found.csv | d6d2c42beb54e308544d2a806df6f23eebb0cf12214bf390fa5cc09d2873d322 |
| results_flash/out/hashes.csv | 7874245227d55411cfff22ee00e6a0d0d0206b7ede5a1d3814aa1bee72af62b2 |
| results_flash/out/metrics.csv | d13c50436b53d64f5ff112cfd32eba4198609acbcb958fe8f3a36bea61e9f20b |
| results_flash/out/per_flaw.csv | 1f4f8b5a814071cd539a058c3db98921c7f0cfb16d3b0670f9496e679c2d9025 |
| results_flash/out/results.txt | beac14ebbc9740c40560c2eadbfc3bfaa3ecb4fd1a10dd4cb843e651768a1cdb |
| results_flash/results_flash.py | ea32d2d61109581b791b8955beceae3be2928e8ab37f32a4c9b4d06d1813d27e |
| results_flash/tests/test_output_results_flash_2026-12-27_run1.txt | 5930549fcc86c4214ab3530d1a8ac598cc3b59f27da2908fc1ac630a35dd1c72 |
| results_flash/tests/test_results_flash.py | 3fb9eadcd78d10f7ba92f5dbb50fde7c8c715a0915bd2cb195b5c24d9efc43a2 |
