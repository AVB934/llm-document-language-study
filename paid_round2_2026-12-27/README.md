# paid_round2_2026-12-27: PILOT round 2

Mistral 5 Flash and GLM 5.4, 24 documents x 5 replies, prompt_v3. **Pilot, not main-study data.** See PLAN_paid_round2_2026-12-27.md.

| File | What it does |
|---|---|
| settings_round2.json | models, prices, output limits, timeout |
| round2_config.json, run_order.json | caps, stop rules, fixed order of the 240 replies |
| test_calls/ | the same for the 4 test calls, kept apart from the study replies |
| run_round2.py | test calls and study replies |
| parse_round2.py | checks the logs, makes the blind files for the judge |
| run_judge_round2.py | the frozen judge v9, for these replies |
| judge_freeze_round2_2026-12-27.md | what is fixed for the judge |
| tests/test_round2.py | offline tests, parts A, B and C |

The three scripts load the scripts of the first round by hash and change only the models, caps and folders in memory.
No older file was changed.

Commands, from this folder. Every `--i-approve` command needs the user's OK first:

    python -I -B -X utf8 run_round2.py --test-calls --i-approve
    python -I -B -X utf8 run_round2.py --test-report
    python -I -B -X utf8 run_round2.py --run --model mistral-5-flash --i-approve --max-calls 10
    python -I -B -X utf8 run_round2.py --run --model zai-glm-5-4 --i-approve --max-calls 10
    python -I -B -X utf8 run_round2.py --status
    python -I -B -X utf8 parse_round2.py --freeze-logs --i-approve
    python -I -B -X utf8 parse_round2.py --parse --i-approve
    python -I -B -X utf8 run_judge_round2.py --dry-run
    python -I -B -X utf8 run_judge_round2.py --run --i-approve --model zai-glm-5-3-flash
