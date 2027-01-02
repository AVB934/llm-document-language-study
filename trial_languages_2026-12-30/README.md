# Language trial, 30 to 31 December 2026: the Telugu part

GLM 5.4 (through Mistral, strict JSON format off) reviewed DOC-01 to DOC-04 in Telugu, one reply per document. This is a **trial, not main
study data**.

| Document | Reply | Score (of 20) | Planted flaws found |
|---|---|---|---|
| DOC-01 | usable | 20 | 3 of 4 |
| DOC-02 | not usable: cut off at 32,000 tokens | - | - |
| DOC-03 | usable | 19 | 4 of 4 |
| DOC-04 | not usable: cut off at 32,000 tokens | - | - |

**Read with these results**
- Only 2 of the 4 replies were usable, so these figures rest on 8 flaws. Cut-off replies are left out, not counted as missed.
- The judge (GLM 5.3 Flash) is from the same model family as GLM 5.4. It saw the planted flaws in English.
- The judge check covered all four trial languages together: kappa 0.745 on 56 hand-marked flaws (rule: at least 0.70). There is no pass or
  fail for Telugu alone.

## Files

| File | What it does |
|---|---|
| `trial_common.py` | List of documents with their hashes, prompt builder, text checks |
| `trial_run.py` | Sends the documents to GLM 5.4 |
| `trial_run_ar04.py` | One extra call, Arabic DOC-04 only |
| `trial_parse.py` | Reads the saved replies and makes the judge inputs |
| `trial_judge.py` | Runs the judge |
| `trial_results_v2.py` | Makes the results (`trial_results.py` is the older version; its reading code is still used) |
| `requests/`, `raw/` | The 4 Telugu requests and replies |
| `out/trial_telugu.csv` | The Telugu results |

The Telugu documents are in `../translations_trial_2026-12-30/telugu/`. DOC-01 and DOC-04 each have one corrected sentence compared with
`../telugu_doc/`.

## The scripts do not run in this copy

They cover Telugu, German, Arabic and Spanish together and check all 16 documents before they start. The other three languages, the run log,
the judge answers and the hand marks are not in this repository.
