# Plan: PILOT round 2, two more study models (approved 2026-12-27)

**This is a pilot. It is not main-study data.** Same 24 documents, prompt_v3, JSON format, 5 replies each and judge as the first paid round.

## Decisions by the user (2026-12-27)
- Models, both on Mistral's own API: Mistral 5 Flash (`mistral-5-flash`) and GLM 5.4 (`zai-glm-5-4`). No thinking setting is sent.
- Caps: test calls $1.50, **GLM 5.4 $10**, Mistral 5 Flash $3, judge $1. Total $15.50.
- Timeout 60 minutes. 10 replies per new model are marked by hand.

## Steps (each needs its own OK)
1. The 4 test calls: DOC-14 and DOC-08 once per model. Not data.
2. First session of each model: 10 replies, then look at the cost projection.
3. The other 110 replies of each model.
4. Freeze the logs, then parse them (offline).
5. Pick 10 replies per model by a fixed seed and make a blank marking sheet. **Not built yet.** The marks are finished and locked before any judge result is opened.
6. Judge dry run, then the judge run (240 calls, sealed).
7. Open the results, only after the user types UNSEAL. **The results script is not built yet.**

## What the GLM cap means
Before each call, the money spent plus the worst case of that call (about $0.57) must fit in $10. All 120 replies fit if GLM writes
about 17,000 tokens or fewer per reply on average, thinking included. If it writes more, the run stops early and the user decides.

## Known limits
- Default thinking levels are not confirmed on Mistral's API. Z.ai states max for GLM 5.4; OpenRouter lists high for Mistral 5 Flash.
- Z.ai says GLM 5.4 can fall into very long thinking. A cut-off is possible even at 128,000 tokens. Two cut-offs stop the model.
- The judge (GLM 5.3 Flash) is from the same family as GLM 5.4 and might favour it. This is why some replies are marked by hand.
- These two models were chosen after the results of the first round were opened.
- The parser needs all 120 replies of both models. If one is missing or cut off, it stops and the user decides.
