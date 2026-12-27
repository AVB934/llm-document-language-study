# Judge freeze for PILOT round 2 (27 December 2026)

Written before any reply of the two new models exists. The note `paid_round_2026-12-22/judge_v9/judge_freeze_v9_2026-12-26.md` covers
only the first 480 replies. This note uses the same judge, unchanged, for the replies of `mistral-5-flash` and `zai-glm-5-4`.

**Same as v9:** model `zai-glm-5-3-flash` on Mistral's API, temperature 0, `json_object`, `reasoning_effort` high, max_tokens 65,536,
judge instructions, scoring rule, message builder, answer checks, retries and stop rules. The sending code is `run_judge_v9.py` itself.

**Different:** the replies, the run folder (`judge_runs/`), a separate $1 cap, and more leak words (the new model names).
The v9 test call and its check on 30 hand-marked replies are not repeated, because the judge and its settings are the same.

**Hand check:** 10 replies per new model, marked and locked before any judge result is opened. The judge is from the same family as
GLM 5.4, so the two models are compared with the hand marks separately. The pass rule must be set by the user before that comparison.

**Sealing:** the judge's answers stay closed until the user types UNSEAL.

| File | SHA-256 |
|---|---|
| run_judge_round2.py | 5c7d74f182a74b7a034b769a1988cd9dafb7de139228f231d7cc1b45de475d0c |
| paid_round_2026-12-22/judge_v9/run_judge_v9.py | db540868d99ccb6b8c0d6ad29f651c1f15d3acd8b0b9bac504e91cec3749152e |
| paid_round_2026-12-22/judge_v9/judge_config_v9.json | a75d16deb7a10c5cd40ff59bfb9bcca50a94996b58ebcf9d5a113cad45af0dcb |
| judge_2026-12-16/judge_instructions_v1.txt | d022b766b202ea6ddd2900d9ba324fd1519172cd2aee341deb01c1254b216969 |
| judge_2026-12-16/scoring_rule_v1_2026-12-16_rev2.md | a453519b7dd9ff5aae9717f692cd1828ea6c6a1685cb0312284b6e1affb2086f |
| corpus_main/flaw_build/answer_key_study.json | f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a |
