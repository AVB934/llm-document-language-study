# Plan, revision 1: full GLM 5.4 run through Mistral (PILOT, 28 December 2026)

Written before any call of this run. The paid run itself is **not yet approved**.
Replaces `PLAN_glm54_mistral_2026-12-28.md`. The only change: how a call without an answer counts. Script: `run_glm54_mistral_rev1.py`; the first version, `run_glm54_mistral.py`, is kept but must not be used.

This replaces the planned OpenRouter run. `glm54_full_run_2026-12-28/run_glm54.py` is dropped and must not be used.

## What is sent
- 24 English documents x 5 replies = 120 calls, one at a time, in a fixed mixed order (seed 20261228).
- The same request as the passed 6-call test: one user message with the study prompt, model `zai-glm-5-4`, strict JSON format off. Only the output limit changes, from 16,000 to 32,000.
- No thinking setting, temperature, seed or top_p.
- The 13 earlier GLM 5.4 test replies are not study data.

## Difference from the other models, to be reported with every GLM 5.4 result
The other paid study models had the strict JSON format on. GLM 5.4 has it off, because with it on GLM lost its backslashes: 3 of 4 replies through Mistral were unusable. The prompt, documents and counting rules are the same.

## When a reply is usable
It finished normally below the limit. It is one valid JSON object with nothing around it. It has all five scores (whole numbers, 0 to 4). It has a numbered problem list with real text, or "None". Nothing is repaired.

## How an unusable reply counts (fixed before the run)

| Result | Unusable replies |
|---|---|
| Score | left out |
| Precision | left out |
| F1 | left out |
| Flaws found | reported both ways: **(1)** left out; **(2)** counted as nothing found |
| Number of unusable replies | always stated, with the reason for each |

- Each document has 4 planted flaws, so 120 replies have 480 chances to find one. With U unusable replies, way (1) divides by 4 x (120 - U) and way (2) by 480.
- F1 uses flaws found from way (1), so that it rests on the same replies as precision.
- The same rule applies to every study model. The other five models had no unusable replies in 600, so their figures do not change.
- An unusable *judge* answer is a different case and keeps its existing rule.

## Calls without an answer (decided 28 December 2026)
They are treated like unusable replies in the results. Their number is stated separately, with timeouts on their own line.

| What happens | Counts towards the cap | Sent again? |
|---|---|---|
| No reply within our waiting time (1 hour), connection lost, or killed | full worst case, about $0.15 | never |
| Timeout reported by the server (HTTP 408, 504) | full worst case | never |
| Other server error (HTTP 500 and above) | full worst case, for every attempt | once, only with the separate command |
| HTTP 200 with an error or unreadable body, or a redirect | full worst case | never |
| Too many requests (HTTP 429) | $0 | up to 3 times, only with the separate command |
| Other refusal in the 400s | $0 | once, only with the separate command |

A refused call that never gets an answer is also treated like an unusable reply and stated separately.

## When it stops
- **Money:** before each call, spent + worst case must fit in $8.
- **Same limits as the other models:** 2 cut-off replies in total; 3 empty in a row; 5 in a row that are not JSON; no answer 3 times in a row or 10 in total; 20 times "too many requests".
- **At once:** another model, missing token counts, request or key refused. After another model or missing token counts, every later run is refused until the user decides.

## Restart
The same command carries on. An answered call is never sent again, usable or not. Which calls without an answer may be sent again is in the table above.

## Cost and time (from the 6 test replies)
- Likely about $4.75; $3.90 to $7.70 from the cheapest and dearest reply. Worst case $17.59, so the $8 cap could stop the run early.
- Likely about 3 hours.
- Mistral reports neither cost nor balance. The cost is worked out from the tokens at $1.40 in / $4.40 out per million, the prices on its public page on 28 December 2026. The script cannot notice a price change.

## After the run
Counts, unusable replies and warnings are reported, without scores. No judge call is part of this step.
