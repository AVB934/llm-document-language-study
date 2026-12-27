# judge_2026-12-17: the judge in the free pilot

| Run | Judge | Result |
|---|---|---|
| `practice_run/`, `practice_run_2/`, `practice_run_3/` | Gemma | **Failed:** no answers. Each run stopped after 3 failed calls in a row |
| `practice_run_4/` | GLM 5.3 | 20 of 20 practice replies judged. L2 agreement with the hand marks: 79 of 80, kappa 0.971 |
| `judge_pilot_run1/` | GLM 5.3 | 350 of 360 replies judged. The other 10 failed and stay failed |

The practice result is from 20 replies only. It does not prove that the judge is right on other replies or other study models. In paid
round 2, a different judge (GLM 5.3 Flash) did not pass its two hand checks.

- `judge_freeze_2026-12-18_rev2.md`: everything that was fixed before the main run.
- `run_judge_2026-12-18_v7.py`: the run script. `v7_offline_test_2026-12-18/` holds its test.
- `dryrun/`: the 20 practice messages.
- `practice_compare_2026-12-17.csv`: the hand marks and the judge side by side.
- `note_*.md`: two notes about small things that happened on 17 December.

This folder holds judge answers. The main analysis is in `english_analysis_2026-12-19/`.
