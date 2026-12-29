# GLM 5.4: preparing the judging (PILOT, 28 December 2026)

Offline only. No judge call was made and no judge answer was opened. The paid judge run is **not yet approved**.

- Order: pass rule saved, judge inputs made, 24 replies picked (seed `20261228|handcheck_glm24`, one for each document), judge messages built.
- Judge: the same script, model, instructions and settings as for Mistral 5 Flash. Expected cost about $0.04, cap $1.
- Score of GLM 5.4 itself: `score_glm54_2026-12-28.txt`. It does not depend on the judge.
- GLM 5.4 ran with the strict JSON format off, the other paid models with it on. State this with every result.
- `handcheck_glm24_pick.csv` and `parsed/code_key_round.csv` link codes to replies: do not open them while marking.
- The hash of the sheet is that of the blank sheet. It will change when the marks are saved.

| File | sha256 |
|---|---|
| build_handcheck_glm24.py | 91e9c5c2226cf0b7b33c97b02507596d1bd50ec4be237238b8eefa9b1426c48f |
| handcheck_glm24_pick.csv | 1340103c4a95f4d0c9a4223cd5719ae26cb98e25469cc232a366b93f2f6bed93 |
| handmark_24_easy_layout.xlsx | 69a44090e486b2500a0c891ab88edc9a02cf4e9e8229c1a1fe31da7ecb05949b |
| hashes_handcheck_glm24.csv | 4140818ae886d61bb8bfb32ba4305f0b3e53437e060c384bc0dfa891ee9ff1e0 |
| judge_inputs/judge_inputs_round.jsonl | 620cccf6404ee9dcb008b0048b8789f512fad951b2b49fca52dd49521d5f93f1 |
| judge_inputs/meta.json | 0dfee60e37536fb01d855dd05b8a5c7d271ebb382ee78dfd745a9111e0b44e66 |
| judge_runs/glm54/messages.jsonl | bbf6037e03550a48ad36418ea2aadfdcb064b403ad310c1c3447322d7436fdc3 |
| parse_glm54.py | 0c79f67855a65f7f1a4ee77bf5faa65a8d8ce3a19a2d3fc3b7e40ed2fb729d1e |
| parsed/code_key_round.csv | 8c7b0fad365a559a39ca24708c86975a5d4b0d88d6f1176fbf892bd5b0aaf235 |
| parsed/hashes.csv | df7fe7d53b89d3e93a97c2d93c1cc2b0117b37994e39138644a1a3f2a0f3be4f |
| parsed/left_out.csv | 8894a87c87c7a9050099cdad8b93247766f07539b81806ae1de0f545b3a80043 |
| parsed/parsed_round.jsonl | 4324ad1c5a333af6061f16ac56a923e2b1eec74562ebf13aae53dc14e623d362 |
| parsed/reply_table.csv | f3bfce810d35abdf2507cb8ff9e49bad5b3446d3e1e26454a9002f6dd6ad1ccf |
| parsed/report.txt | 36eaeb37df445583ea9070fd27e6d3124e0e56e0f0c9a694a5abda7522eced2d |
| pass_rule_glm24.md | 7a6982ab64c71e909d960a01159f9e92175dd0c94478bc31c89fac6d33135520 |
| run_judge_glm54.py | 435808374225a18b419739ee2f1061935dc071ea2f0559323411db962c7ff0dd |
| score_glm54.py | d1d21bcc8f11d91b2256bac6854ad2fdf7bc856ed8288db4bdbf8f5310c03399 |
| score_glm54_2026-12-28.txt | f4053bdd17acc6071944ca2b0d5d154b4e1cec790c9338b058dbee805954ba16 |
| tests/test_glm54_judging.py | 9e76797e48f58ef2cac388d9c0affb14f64211f03b0dd889025162bf1c1a133e |
| tests/test_output_2026-12-28.txt | f299f6e4c9c542e7e8ab5da6129c15a2339de98016dc25478590ced46ea098b0 |

## Later on 28 December 2026: judge run, and the comparison script

- Judge run done with the user's OK: 120 of 120 answers usable, $0.0446. The answers in `judge_runs/glm54/calls.jsonl` stay sealed
  (sha256 343f2c89a8ebb1558c3ae4942fe06941118306b424798cc102bc0aef2c1a9a6e, recorded right after the run).
- `compare_glm24/compare_glm24.py` built and tested on made-up data only (37/37). It has not been run on the real sheet or the real answers.

| File | sha256 |
|---|---|
| compare_glm24/compare_glm24.py | 6c08ca8e823aab2bba98d002332f4a482bdc5e25dce62d0a2498cee10150f4b5 |
| compare_glm24/tests/test_compare_glm24.py | be7efdd9477098729b4bf8f8d5b71772d7c3623748f9d2ef2a6717b8f88d8467 |
| compare_glm24/tests/test_output_2026-12-28.txt | 9ad7b5ab6e8ce4e0f08767c8d3fb6544ed3b583104e2dc3c6749acdea1593453 |
