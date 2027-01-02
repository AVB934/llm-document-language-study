# Language trial, 30 December 2026 to 1 January 2027

GLM 5.4 (through Mistral, strict JSON format off) reviewed DOC-01 to DOC-04 in Telugu, German, Arabic and Spanish, one reply per document:
16 calls. This is a **trial, not main study data**.

| | Telugu | German | Arabic | Spanish |
|---|---|---|---|---|
| Usable replies | 2 of 4 | 4 of 4 | 4 of 4 | 4 of 4 |
| Mean score (of 20) | 19.50 | 18.75 | 19.25 | 18.75 |
| Planted flaws found | 7 of 8 | 13 of 16 | 14 of 16 | 12 of 16 |
| Precision | 100.0% | 86.7% | 83.3% | 76.5% |

All figures, with English beside them: `out/results.txt`.

**Read with these results**
- One reply per document, so one reply can move a language's figures a lot.
- Telugu DOC-02 and DOC-04 were cut off at 32,000 tokens. Cut-off replies are left out, not counted as missed.
- The judge (GLM 5.3 Flash) is from the same model family as GLM 5.4. It saw the planted flaws in English.
- The judge check covered all four languages together: kappa 0.745 on 56 hand-marked flaws (rule: at least 0.70). There is no pass or fail
  for a single language.

## How it is run

Run the commands from this folder, in this order. Steps marked PAID send real calls and need `MISTRAL_API_KEY` in a `.env` file in the main
project folder. All four languages run together; there is no option for one language.

```
# 1. Check first: no key, nothing sent
python -I -B -X utf8 trial_run.py --dry-run

# 2. PAID: send the 16 documents to GLM 5.4
python -I -B -X utf8 trial_run.py --run --i-approve
python -I -B -X utf8 trial_run_ar04.py --run --i-approve      # the last call, Arabic DOC-04

# 3. Show progress and cost
python -I -B -X utf8 trial_run.py --report

# 4. Read the replies and make the judge inputs
python -I -B -X utf8 trial_parse.py --parse --i-approve

# 5. Judge: first a check, then the PAID run
python -I -B -X utf8 trial_judge.py --dry-run
python -I -B -X utf8 trial_judge.py --run --i-approve --model zai-glm-5-3-flash

# 6. Make the blank hand-marking sheet, then mark it and lock it
python -I -B -X utf8 handcheck_trial14/build_handmark_trial14.py --build --i-approve

# 7. Results
python -I -B -X utf8 trial_results_v2.py --unseal UNSEAL
```

These steps are already done and their output is saved here. The scripts never overwrite saved output, so most of them refuse to run again.

**Where the code is:** `trial_run.py` sets the documents, the limits and the log. The sending itself is in
`../glm54_mistral_run_2026-12-28/run_glm54_mistral_rev1.py` and the scripts it loads. The judge code is in
`../paid_round2_2026-12-27/run_judge_round2.py`.

## Files

| File or folder | What it holds |
|---|---|
| `trial_common.py` | List of documents with their hashes, prompt builder, text checks |
| `trial_run.py` | Sends the documents to GLM 5.4 |
| `trial_run_ar04.py` | The last call, Arabic DOC-04, after the run had stopped at 2 cut-off replies |
| `trial_parse.py` | Reads the saved replies and makes the judge inputs |
| `trial_judge.py` | Runs the judge |
| `trial_results_v2.py` | Makes the results (`trial_results.py` is the older version; its reading code is still used) |
| `requests/`, `raw/`, `logs/` | The 16 requests, the 16 replies and the run log |
| `parsed/`, `judge_inputs/`, `judge_runs/` | Replies as read, judge inputs, judge answers |
| `handcheck_trial14/` | Pass rule, the 14 hand-marked replies and the lock file |
| `out/` | The results |
| `tests/` | Offline tests and their saved output |
| `run_screen_*.txt` | What the screen showed during the runs |

## What does not run in this copy

`trial_run.py`, `trial_run_ar04.py`, `trial_parse.py` and `tests/test_trial.py` need all 16 translated documents. Only the Telugu ones are in
this repository (`../translations_trial_2026-12-30/telugu/`). The text of every document can be read inside its file in `requests/`.
