# english_analysis_2026-12-19: changes list

No model calls. Nothing outside this folder was changed. Nothing was unsealed.

| Date | File | Change | sha256 after |
|---|---|---|---|
| 2026-12-19 | common.py | created | f38278e7 |
| 2026-12-19 | seal.py | created | 680da9c2 |
| 2026-12-19 | compare.py | created | 5a5181d0 |
| 2026-12-19 | compare.py | one line added (approved): `sys.path.insert(0, script folder)`, because under `python -I` the script folder is not on the import path and `import common` failed | 9dbd1448ceca389814d2314bb46a1a30fc22fed0adc65c628f77813e116ac687 |
| 2026-12-19 | tests/test_a_compare.py | added a test that runs `python -I compare.py --help` | (see rev2 row) |
| 2026-12-19 | inputs/handmarks_check10_levels.csv | moved here from the folder root with `mv` (approved); not opened by hand, not changed | 2350119e158a59312bca53f7cbc61dcc8e1f80cdb926e719f170198d65aa9ed9 (same before and after) |
| 2026-12-19 | tests/test_a_compare.py | rev2 (approved): the 2 checks that assumed no marks file now check that the 10 hand-check replies are open, that the other 330 replies are sealed, that 2 sealed test replies outside the 10 and a file mixing one hand-check with one sealed reply are refused, and that a hand-check reply alone runs | 594dc9f2b28aa70e04b859090847b38b49a4502edec7cc0e19ec559dc1128232 |
| 2026-12-19 | common.py | added `open_answers()` (for join / repeat) and `fmt_pct()`; existing functions unchanged | f320c07a17df13484c62ab01159af892367e82a78f2113cfb2e27d924f98dff6 |
| 2026-12-19 | join.py | created (job b) | dee4d192947d98cb6b5786b7962d693872ebc531168231d8b101c628c480608c |
| 2026-12-19 | hit_rates.py | created (job c) | 96bacb24db087818c9a5078c870c297d5c078d48422a2293b02081481132bcdf |
| 2026-12-19 | tests/test_b_join.py, tests/test_c_hit_rates.py | created | d32a39b6 / 8786f2b9 |
| 2026-12-19 | tests/test_c_hit_rates.py | rev1 (approved): only the expected flag counts corrected to LOW 3 / HIGH 3 (all 3 models) and LOW 2 / HIGH 2 (Gemini + Nemotron); hit_rates.py unchanged (96bacb24) | 7696dfbcc33b31aab10c9a75f9f0bd561c49e20020ecff7c548e677f26e1b658 |
| 2026-12-19 | baseline.py | created (job e) | 9202e22c9dd10077072da6cdc2a9d67776b04bf8f862aa830f37b099b069e8e1 |
| 2026-12-19 | repeat.py | created (job d) | 1c1feaf521ae469e12286ea3cce084474aebcba90f9d7aca11c8376c89ad6122 |
| 2026-12-19 | tests/test_e_baseline.py | created | cd7ce4de240fa6856c69f670971d1c0ae8320c23de31a8ef70be37231d4c0b66 |
| 2026-12-19 | tests/test_d_repeat.py | created | 57ea38b5823f44b6bcc3ce68f69f59cde259cc0249848ddbf5e47a9380d32854 |
| 2026-12-19 | `__pycache__/` | created by the `--help` test runs, removed | – |

## Judge input changed after the analysis (2026-12-19 17:18 UTC)

Second retry round (user OK, option A): `run_judge_2026-12-18_v7.py --run --retry-failed` (unchanged, ce4dfad2) on judge_pilot_run1, Decart status 0 just before. Sent 3 of the 7 eligible (#331, #334, #335), all HTTP 429, then the 3-in-a-row stop; #341, #342, #343, #355 not sent. Answered 0, invalid_json 0, spend 0.

| File | Before | After |
|---|---|---|
| judge_2026-12-17/judge_pilot_run1/calls.jsonl | a41537ee (363 lines) | 02fe9cdfc0fdee394f27e639b42a0186102b678f07a770db59593e42e0ef374e (366 lines) |
| judge_2026-12-17/judge_pilot_run1/attempts.jsonl | 401 lines | d56b713efd9cdf07d042ec1dfa6d1f2e84c3f9c03abf72453a83a458c9e2c2ba (404 lines) |

The outputs below were made from a41537ee and were NOT re-run (user instruction). The latest status of every reply is unchanged (same 10 failed), so the answered set is the same.

## Test runs

| Output file | Result |
|---|---|
| tests/test_a_output_2026-12-19.txt | 40/40 (before the -I fix) |
| tests/test_a_output_2026-12-19_rev1.txt | 39/41 (2 checks out of date once the marks file was present) |
| tests/test_a_output_2026-12-19_rev2.txt | 44/44 |
| tests/test_a_output_2026-12-19_rev3.txt | 44/44 (rerun against common.py with open_answers) |
| tests/test_b_output_2026-12-19.txt | 21/21 |
| tests/test_c_output_2026-12-19.txt | 18/19: FAIL "flag counts" (the test's expected numbers were wrong; kept) |
| tests/test_c_output_2026-12-19_rev1.txt | 19/19 (2ff60aee) |
| tests/test_e_output_2026-12-19.txt | 17/17 (5f7353e3) |
| tests/test_d_output_2026-12-19.txt | 17/17 (afe0a35b) |
| tests/test_f_output_2026-12-19.txt | 11/11, problem_counts.py on fake data only, no --unseal (a878922a3dca7e407ec09577d41d44ff9bfc1c786cc3f99fcf063ac799340fe1) |

Test script tests/test_f_problem_counts.py created 2026-12-19: 490da6e2d7433ec984036a292a12583cbe50e62f55e0fd4e55b0f28cd7875bbd. problem_counts.py unchanged (904b745f).

## Real-data outputs

| Folder | What |
|---|---|
| out/compare_handmarks_check10_levels_judge_pilot_run1/ | job (a) on the 10 hand-check replies |
| out/join_judge_pilot_run1/ | job (b), UNSEALED 2026-12-19 (user typed UNSEAL): 350 replies, 1400 rows, 10 failed left out |
| out/hit_rates_join_judge_pilot_run1/ | job (c), UNSEALED 2026-12-19 |
| out/baseline_join_judge_pilot_run1/ | job (e), UNSEALED 2026-12-19 |

### UNSEAL run 2026-12-19 (user typed UNSEAL; `--unseal UNSEAL` on join, hit_rates, baseline; input calls.jsonl a41537ee)

| File | sha256 |
|---|---|
| out/join_judge_pilot_run1/join_flaw_rows.csv | b89dd725b9f027b46ae3bbf2800c135971d4b3da4e0597a9ee9185a13bf7372d |
| out/join_judge_pilot_run1/left_out.csv | 3a69007864a23502feea0403248c7fe08b3de58db41927e83226589033109033 |
| out/join_judge_pilot_run1/hashes.csv | 2b25262540de49d6737135ecb8a75e58341d2a695ba8786855450ca64ea51ce7 |
| out/hit_rates_join_judge_pilot_run1/hit_rates.csv | 39a008a30327143016d8ceca5125eb97b80f2d33fbfb47b706cdbcf04005ed85 |
| out/hit_rates_join_judge_pilot_run1/hashes.csv | e12d897e61efe6af82c710d3bc55734fba81366ceced1b90b1f5f7fd9d3fa96f |
| out/baseline_join_judge_pilot_run1/baseline_by_model.csv | 64310426dec60b0a7c52d31e198ac1e655850fbbddd66e4634be91488bf6cb53 |
| out/baseline_join_judge_pilot_run1/baseline_by_model_slot.csv | 16e714aacfb79a4ee3c0816365475abb113b075f5297b4b4a87defeb47f9a6ce |
| out/baseline_join_judge_pilot_run1/hashes.csv | ce6d983df9197dc82615118042425ae48a05302c617cb81837f19fb0c8535cac |
| problem_counts.py (created 2026-12-19, user request: problems per reply / not matched to a planted flaw) | 904b745fff662967cfa2dd968f4b29eb4cce506d25778077b75a6132516840b9 |
| out/problem_counts_join_judge_pilot_run1/problem_counts.csv (run with --unseal UNSEAL on the 350-reply join) | 7993c368f0dda7f29970bbde2fd38fcc580aad4a9faca17a25e971f94c593a0d |
| out/problem_counts_join_judge_pilot_run1/hashes.csv | c6ceca5ee633795a8244de344b17f80f164167807a750bed5cb3e1ff985d2381 |
| out/compare_handmarks_check10_levels_judge_pilot_run1/summary.csv (earlier) | 2f74d05755d86d00fa60b47fceb2b369034a674ef89466da010e8c7fd217e7da |
| out/compare_handmarks_check10_levels_judge_pilot_run1/disagreements.csv (earlier) | a70da829e1f6fb76362cd5b4844c748ac564f55225d9702470d1eddbdd73f332 |

## 2026-12-20: jobs 1-4 (seen not understood, score vs found, list length, replica consistency)

No model calls. No reply text read. No existing file changed (this section is appended). Scripts built and tested on fake data only; NOT yet run on the real join (needs --unseal UNSEAL; asked the user first).

| Date | File | Change | sha256 |
|---|---|---|---|
| 2026-12-20 | seen_not_understood.py | created (job 1) | 6de0fcbf961d84a56f8b0f1e0fad217d609261ea46cda8707d6e848a2ff66e36 |
| 2026-12-20 | score_vs_found.py | created (job 2) | fdd4d24631f083dce794977241228b851a190c66784e3364596061ac654d06df |
| 2026-12-20 | list_length.py | created (job 3) | acf094fd9a8c9d4f547581fbbf041501d8c8a37dc3dfb98fca8ac055700f2c6c |
| 2026-12-20 | replica_consistency.py | created (job 4) | d66c73c87a7b90f86692d57b8714af414bc0a2e7228c2ec65c8b493e57981074 |
| 2026-12-20 | tests/fake_world_g.py | created (shared fake data for test_g1-g4) | 60e1668aba5dac0b1cc6c690ce67b3c85b06cf1106e84544e1c1b2ab38d58e23 |
| 2026-12-20 | tests/test_g1_seen_not_understood.py | created | 473e671ad8ad89ddb418e543f87fdc3c085c415b6ac7aa713a29b7de5929fd43 |
| 2026-12-20 | tests/test_g2_score_vs_found.py | created | f9433de2dce663f12011de46d974a976f17f7f276f147882908f47c4f5d61837 |
| 2026-12-20 | tests/test_g3_list_length.py | created | b0f5cc6ce841a8eb3505112abe968c215e703270299695ef035ef08e74b59eae |
| 2026-12-20 | tests/test_g4_replica_consistency.py | created | 7b53dba23b897dcc1f84aba100754b4de4cf0b8fe52d4c2572e22435e44c274a |
| 2026-12-20 | `__pycache__/` | created by the `--help` test runs, removed | – |

Existing scripts checked unchanged: common f320c07a, seal 680da9c2, hit_rates 96bacb24, join dee4d192, problem_counts 904b745f, compare 9dbd1448, baseline 9202e22c, repeat 1c1feaf5.

| Test output | Result | sha256 |
|---|---|---|
| tests/test_g1_output_2026-12-20.txt | 20/20 passed | f7ece2075992896aa55488d459b380c87f5442d316b6c98ef566d64f283b9cee |
| tests/test_g2_output_2026-12-20.txt | 12/12 passed | 111cbc2e011706ff4a4d90095e279ee3e2c4e76ba810272c0e1511d2dd549815 |
| tests/test_g3_output_2026-12-20.txt | 13/13 passed | fc0051bdb76b88eda79eb6857246718f3fa10d3ee0e3c0564a586e41954ddadf |
| tests/test_g4_output_2026-12-20.txt | 15/15 passed | 2290428e6164618fdf4d29e4db2151bf4f057410bb4ce1f5fdf09edc4725e4fd |

### UNSEAL run 2026-12-20 (user typed UNSEAL for these four runs only; `--unseal UNSEAL` on out/join_judge_pilot_run1/join_flaw_rows.csv b89dd725; all exit 0)

| File | sha256 |
|---|---|
| out/seen_not_understood_join_judge_pilot_run1/hashes.csv | 612e5cf07cc9ba4e82cd21ca388d85ab13a717c7999b0738390ac4f603af870d |
| out/seen_not_understood_join_judge_pilot_run1/low_flaws_L1.csv | e46e972dba216e75a766631f38526afbab1811e893ef506e77e53537baaa7a60 |
| out/seen_not_understood_join_judge_pilot_run1/seen_not_understood_by_slot.csv | a5bfb5ec5d497e5b04317b12144a0bfb0db334a03d66bc0438b0c858a97b492e |
| out/score_vs_found_join_judge_pilot_run1/hashes.csv | 1f8601de6e2721082871703b99e3f12628c9511feff7633e94c49db368708bae |
| out/score_vs_found_join_judge_pilot_run1/score_vs_found.csv | 6e0c11f988d6ebaef36387496d38a0b9ed957b774274a2f2a661fc9b0827053c |
| out/list_length_join_judge_pilot_run1/hashes.csv | c4b7a465e71e794b26e19fac4678fad2669df4053e21d3187b959dd939f28e21 |
| out/list_length_join_judge_pilot_run1/list_length_bins.csv | 50349097327a3badec9ee4fa0b9924830d62e0b781679d9f4cc98100bb8252ea |
| out/list_length_join_judge_pilot_run1/list_length_short.csv | 545dcf999cbefb796823cbce173097ce323b87889c60e9af8fc826741e672329 |
| out/replica_consistency_join_judge_pilot_run1/cells.csv | 08513f87e38448094367cd1d82f8d84c594ae4c33e788f4af333e438f06e4962 |
| out/replica_consistency_join_judge_pilot_run1/consistency_counts.csv | 8da039972e41a695e2a02346842bc8bd792fd8f562a06dad4765e58c1e77e4cb |
| out/replica_consistency_join_judge_pilot_run1/hashes.csv | a045177e49c23a2a99ca05bc28691a02164886278aeb2fdb08be7eea769e53e9 |
| out/replica_consistency_join_judge_pilot_run1/within_cell_sd.csv | 4602008585df756d5c331e22b775283c446094e0c3755a86190bc6f4ed464fa9 |
| `__pycache__/` | created by these runs, removed | – |
