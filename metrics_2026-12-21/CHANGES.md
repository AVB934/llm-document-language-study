# metrics_2026-12-21: changes log

Step 1 of the coding steps: precision, recall, F1 and false positives on the existing English pilot judge data.
No model calls, no network, no keys, .env never read. No original file is changed.

## Decisions (user, 2026-12-21)

- Matching level (a): a problem is **matched** if the judge linked it (problem_no) to a flaw with L1 TRUE
  (scoring rule rev2 section 4). L2-matched is an extra column.
- Recall = flaws found at L2 or higher / 4.
- Spot-check: 10 Gemini + 10 Nemotron unmatched problems, blind; model names only in a separate key file; no Muse.
- **Spot-check seed: 20261221**, written here on 2026-12-21 before any script or draw exists.
- Muse: record only, kept out of the main tables.
- Share matched is shown beside a 90% reference (comparison only, not a target).
- Unseal: only for the real run, only when the user types UNSEAL, and only for this one job.

## Inputs for the real run (sha256)

| File | sha256 |
|---|---|
| ../english_analysis_2026-12-19/out/join_judge_pilot_run1/join_flaw_rows.csv | b89dd725b9f027b46ae3bbf2800c135971d4b3da4e0597a9ee9185a13bf7372d |
| ../english_analysis_2026-12-19/out/join_judge_pilot_run1/left_out.csv | 3a69007864a23502feea0403248c7fe08b3de58db41927e83226589033109033 |
| ../judge_2026-12-17/judge_pilot_run1/calls.jsonl | 02fe9cdfc0fdee394f27e639b42a0186102b678f07a770db59593e42e0ef374e |
| ../pilot5_results_2026-12-16/parsed_pilot_2026-12-16.jsonl | 561ca541f5a3424c78cace5f35ff0fb49029f2669fcfb4eb02eb0b57d764d50f |
| ../corpus_main/flaw_build/answer_key_study.json | f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a |
| ../judge_2026-12-16/judge_inputs_2026-12-16.jsonl | 0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c |
| ../english_analysis_2026-12-19/common.py (imported, read-only) | f320c07a17df13484c62ab01159af892367e82a78f2113cfb2e27d924f98dff6 |
| ../english_analysis_2026-12-19/seal.py (imported, read-only) | 680da9c290d2b318c3470f7b1dd218b2b958918715a26d6907c6a38c1bba2e22 |
| ../english_analysis_2026-12-19/hit_rates.py (imported, read-only) | 96bacb24db087818c9a5078c870c297d5c078d48422a2293b02081481132bcdf |

The other inputs of common.real_inputs() (code key, validator, sample_ids) are checked against the judge config v3 hashes.

Note: join_flaw_rows.csv was built when calls.jsonl was a41537ee. The 2026-12-19 17:18 retry appended 3 more
failed records (now 02fe9cdf); all 10 replies stayed failed. So the script does not compare the join with the old
calls hash. It checks instead that the replies whose LATEST status is ok are exactly the 350 replies in the join,
and that the not-ok ones are exactly the 10 in left_out.csv (statuses are not sealed).

## Files

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-21 | tests/test_metrics.py | created FIRST: hand-worked expected answers (fake replies A-F, M) written before metrics.py | 86f58031f9352f8415811710696065ba6d3fc138e631b0a10805234a50cca3ca |
| 2026-12-21 | metrics.py | created | 5aa5841840f33608584427b4bb6cacb14c04261af4a763ad106fa165e1883bc1 |
| 2026-12-21 | tests/test_output_2026-12-21.txt | 56/56 passed, first run, fake data only, network blocked in the main run | 828edc1d04e24803ee7b97e0d7ee5e37422d237c5fd50834d5f772c4c3c2c2ec |
| 2026-12-21 | out/ | created empty | - |

Checked after the tests: no __pycache__ in metrics_2026-12-21 or english_analysis_2026-12-19; common/seal/hit_rates,
the join file and calls.jsonl hashes unchanged. Nothing unsealed; no real-data run.

Real run (only after the user types UNSEAL; covers this one job), from metrics_2026-12-21/:

    python -I metrics.py --join ../english_analysis_2026-12-19/out/join_judge_pilot_run1/join_flaw_rows.csv --unseal UNSEAL

### REAL RUN 2026-12-21 (user typed UNSEAL for this one run only; command as above; exit 0)

Reference check: all 10 numbers match the docs (share matched 87.6 vs ~88, 74.1 vs ~74). 350 replies in totals (G 120, N 114, Muse 116); 10 judge-failed left out (N 6, Muse 4).

| File | sha256 |
|---|---|
| out/metrics_join_judge_pilot_run1/RECORD_ONLY_muse_found_missed_unmatched.csv | 6d44bfb11920995093a2f9a39e61e22a03e202fb86ef04d747b94d963e2ad02e |
| out/metrics_join_judge_pilot_run1/RECORD_ONLY_muse_per_model.csv | db741d7c92cfb208c8ec3c97a86930dbcf419a4ca453835143c7871b165a0a8d |
| out/metrics_join_judge_pilot_run1/RECORD_ONLY_muse_per_reply.csv | 0af7ab28450c3fc444eb9ef4e9436402573e494c2f2b2504457f287f87b435a0 |
| out/metrics_join_judge_pilot_run1/RECORD_ONLY_muse_per_type.csv | cf385abe91edda02936f7d78f21ea490d6a16c059bc31c6f4f762fd2728330af |
| out/metrics_join_judge_pilot_run1/found_missed_unmatched.csv | 6351ab8e55dcea47c9ce2a8d887c6dd89f952b5f6af6c8108e28eba0c0064e09 |
| out/metrics_join_judge_pilot_run1/hashes.csv | d6ff1e343fe62ebc65410ee1bd5208a95fab254bb60df1e0278d4ffa835d37ba |
| out/metrics_join_judge_pilot_run1/per_model.csv | b7a717bf1306402d6e25d5fb8e909ecef157640193f2d4e3e2268a8f528f6563 |
| out/metrics_join_judge_pilot_run1/per_reply.csv | 30f54be6437c59d5bcc61d9305e10b78afe3fd2e7efe20bf816e43e5cde3d6b7 |
| out/metrics_join_judge_pilot_run1/per_type.csv | 3d6baf444849644b1b09f772cd9a3e0174c109958a8a9904d30704d6e2723944 |
| out/metrics_join_judge_pilot_run1/reference_check.csv | 7fd940c353dff6460dba3cbbf79b615cce43e76dda58c1d17ba4cf65e91854d2 |
| out/metrics_join_judge_pilot_run1/replies_included.csv | a0bd006c69287ff3eb3e776918b0ae7ed59ab6acc2acfcf132ef1bf937a00566 |
| out/metrics_join_judge_pilot_run1/share_matched.csv | 1781043c610dbfb2570b7a13adabc496f260e5b2a827f5a9ed2709e33cb56d33 |
| out/metrics_join_judge_pilot_run1/spot_check_blind.csv | 0346af9af7faaef0083316af00258b239b33459ff532bee29699c14ad44e0b1a |
| out/metrics_join_judge_pilot_run1/spot_check_key.csv | 21235a3b2f7f2e0cf5c46c99ee908fad84bebb6cb1f68785f2878a1b2f66592b |
