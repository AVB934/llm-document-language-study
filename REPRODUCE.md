# How to check and reproduce the numbers

**Status: neither paid round 1 (step 3) nor paid round 2 (step 4) has been recomputed from this copy yet.**

Needed: Python 3.13 (3.13.9 was used). Steps 1 to 3 need no extra packages, no API key and no internet. Commands start from the top
folder of this repository unless a step says otherwise.

## 1. Check that no file has changed

    python -c "import csv,hashlib; r=list(csv.DictReader(open('MANIFEST_sha256.csv',encoding='utf-8'))); bad=[x['file'] for x in r if hashlib.sha256(open(x['file'],'rb').read()).hexdigest()!=x['sha256']]; print(len(r),'files checked, changed:',bad)"

The list of changed files should be empty.

## 2. Run the offline tests

Go to the folder named here, then run one test at a time. `README.md` lists the expected results, with 10 expected
failures. `test_compare_flash10.py`, `test_compare_flash24.py`, `test_results_flash.py`, `test_compare_glm24.py` and
`test_results_glm54.py` use the `--unseal` option inside the test, on made-up judge answers only. The three GLM 5.4 tests at the end of
this table have not been run in this copy yet.

| Folder | Command |
|---|---|
| `paid_round2_2026-12-27/` | `python -I -B -X utf8 tests/test_round2.py A` (then `C`) |
| `paid_round2_2026-12-27/` | `python -I -B -X utf8 tests/test_flash_parse_sheet.py` |
| `paid_round2_2026-12-27/handcheck_flash24/` | `python -I -B -X utf8 tests/test_build_handcheck_flash24.py` |
| `paid_round2_2026-12-27/compare_flash10/` | `python -I -B -X utf8 tests/test_compare_flash10.py` |
| `paid_round2_2026-12-27/compare_flash24/` | `python -I -B -X utf8 tests/test_compare_flash24.py` |
| `paid_round2_2026-12-27/results_flash/` | `python -I -B -X utf8 tests/test_results_flash.py` |
| `paid_round_2026-12-22/` | `python -I -B -X utf8 tests/test_run_round_rev1.py` |
| `paid_round_2026-12-22/` | `python -I -B -X utf8 tests/test_parse_round.py` |
| `paid_round_2026-12-22/handcheck/` | `python -I -B -X utf8 tests/test_build_handcheck_round.py` |
| `paid_round_2026-12-22/handcheck18/` | `python -I -B -X utf8 tests/test_build_handcheck18.py` |
| `paid_round_2026-12-22/handcheck_compare_2026-12-26/` | `python -I -B -X utf8 tests/test_compare_hand24.py` |
| `paid_round_2026-12-22/results_2026-12-26/` | `python -I -B -X utf8 tests/test_results_round.py` |
| `paid_round_2026-12-22/metrics_round_2026-12-27/` | `python -I -B -X utf8 tests/test_metrics_round.py` |
| `metrics_2026-12-21/` | `python -I -B -X utf8 tests/test_metrics.py` |
| `glm54_judging_2026-12-28/` | `python -I -B -X utf8 tests/test_glm54_judging.py` |
| `glm54_judging_2026-12-28/compare_glm24/` | `python -I -B -X utf8 tests/test_compare_glm24.py` |
| `results_glm54_2026-12-29/` | `python -I -B -X utf8 tests/test_results_glm54.py` |

## 3. Recompute paid round 1

The scripts never overwrite results. So:

1. Make a second copy of the whole repository and work only there.
2. In that second copy, delete the `out/` folder of each script just before you run it.
3. Run the scripts in this order. The third one reads the results of the second one.

| Order | Folder | Command | Compare with |
|---|---|---|---|
| 1 | `paid_round_2026-12-22/handcheck_compare_2026-12-26/` | `python -I -B -X utf8 compare_hand24.py --unseal UNSEAL` | `out/results.txt`, `out/summary.csv` |
| 2 | `paid_round_2026-12-22/results_2026-12-26/` | `python -I -B -X utf8 results_round.py --unseal UNSEAL` | `out/results.txt`, `out/totals.csv`, `out/per_flaw.csv` |
| 3 | `paid_round_2026-12-22/metrics_round_2026-12-27/` | `python -I -B -X utf8 metrics_round.py --unseal UNSEAL` | `out/metrics.txt`, `out/per_model.csv` |

The new files should equal the saved ones in this repository. `--unseal UNSEAL` is a safety word: without it, the scripts do not open the
judge's answers. The paid round 1 results were opened on 26 and 27 December 2026.

## 4. The other rounds

- **Free pilot:** the saved results are in `english_analysis_2026-12-19/out/` and `metrics_2026-12-21/out/`. They cannot be recomputed from
  this copy, because the scripts need `handmark_code_key_2026-12-16.csv`, which was left out.
- **Paid round 2:** the results were opened on 27 December 2026 and are no longer sealed. The results scripts exist. They have not been run
  again from this copy yet.

### Paid round 2: results scripts

As in step 3, work only in a second copy and delete the `out/` folder of each script just before you run it. While `out/` exists, these
scripts stop and change nothing.

| Order | Folder | Command | Needs `--unseal`? | Compare with |
|---|---|---|---|---|
| 1 | `paid_round2_2026-12-27/compare_flash10/` | `python -I -B -X utf8 compare_flash10.py --unseal UNSEAL` | **YES** | `out/results.txt`, `out/summary.csv`, `out/disagreements.csv` |
| 2 | `paid_round2_2026-12-27/compare_flash24/` | `python -I -B -X utf8 compare_flash24.py --unseal UNSEAL` | **YES** | `out/results.txt`, `out/summary.csv`, `out/disagreements.csv` |
| 3 | `paid_round2_2026-12-27/results_flash/` | `python -I -B -X utf8 results_flash.py --unseal UNSEAL` | **YES** | `out/results.txt`, `out/found.csv`, `out/per_flaw.csv`, `out/metrics.csv` |

The three scripts do not need each other's output. Without `--unseal UNSEAL`, the same commands only check the input files: they do not
open the judge's answers and show no result.

The judge did not pass either hand check for this model (L2 kappa 0.459 and 0.636; the rule was at least 0.70). See the warning in
`MODELS.md`.

### Paid round 2: earlier steps, already done

None of these commands uses `--unseal`. They are listed as a record. Run them from `paid_round2_2026-12-27/`, unless the table says
otherwise.

| Step | Command | Note |
|---|---|---|
| Test calls | `python -I -B -X utf8 run_round2.py --test-calls --i-approve` | **Paid calls**, needs a key |
| GLM 5.4 test, 32,000 limit | `python -I -B -X utf8 glm_32k_test.py --run --i-approve` | **Paid calls**, needs a key |
| Study replies | `python -I -B -X utf8 run_round2.py --run --model mistral-5-flash --i-approve` | **Paid calls**, needs a key. The first 10 replies need `--max-calls 10` |
| Show progress and spend | `python -I -B -X utf8 run_round2.py --status` | Reads only, no calls |
| Freeze the logs | `python -I -B -X utf8 parse_round2_flash.py --freeze-logs --i-approve` | Offline |
| Parse the replies | `python -I -B -X utf8 parse_round2_flash.py --parse --i-approve` | Offline. Stops if `parsed/` or `judge_inputs/` exists |
| First blank mark sheet, in `handcheck_flash10/` | `python -I -B -X utf8 build_handcheck_flash10.py --pick --i-approve` | Offline. Stops if the sheet exists. The saved sheet now holds the hand marks |
| Second blank mark sheet, in `handcheck_flash24/` | `python -I -B -X utf8 build_handcheck_flash24.py --pick --i-approve` | Offline. Same as above |
| Judge | `python -I -B -X utf8 run_judge_round2.py --run --i-approve --model zai-glm-5-3-flash` | **Paid calls**, needs a key. Does not run in this copy (see "These do not run in this copy" in `README.md`) |

### GLM 5.4: judge check and results

The results were opened on 29 December 2026. These scripts have not been run again from this copy yet. As in step 3, work only in a second copy
and delete the `out/` folder of each script just before you run it. While `out/` exists, these scripts stop and change nothing.

| Order | Folder | Command | Needs `--unseal`? | Compare with |
|---|---|---|---|---|
| 1 | `glm54_judging_2026-12-28/compare_glm24/` | `python -I -B -X utf8 compare_glm24.py --unseal UNSEAL` | **YES** | `out/results.txt`, `out/summary.csv`, `out/disagreements.csv` |
| 2 | `results_glm54_2026-12-29/` | `python -I -B -X utf8 results_glm54.py --unseal UNSEAL` | **YES** | `out/results.txt`, `out/comparison.csv`, `out/per_flaw.csv`, `out/metrics.csv` |

The second script reads the saved results of paid rounds 1 and 2, so keep those `out/` folders.

The judge check passed narrowly (L2 kappa 0.715; the rule was at least 0.70). The judge and GLM 5.4 are from the same model family, and GLM 5.4
ran with the strict JSON format off. See `MODELS.md`.

## 5. New model calls

The run scripts call paid services and need your own API keys in a file named `.env` in the top folder. That file is not included and must
never be added to git. New calls cost money, and the models will not give exactly the same replies again.
