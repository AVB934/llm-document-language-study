# What happened with GLM 5.4

**In short:** GLM 5.4 was planned as a study model in paid round 2. Only 1 of its 4 test replies could be used, so it was left out. There
are no study results for it.

## The plan

24 documents, 5 replies each: 120 replies, through Mistral's service, with no thinking setting sent. First came small test calls, which do
not count as data.

## The four test calls (27 December 2026)

| Test | Document | Token limit | Tokens used | Time | Cost | Usable? | What happened |
|---|---|---|---|---|---|---|---|
| First test | DOC-14 | 128,000 | 128,000 | 1,018 s | $0.566 | **No** | Wrote the start of an answer, then about 3.8 million blank characters, until the limit cut it off |
| Second test | DOC-18 | 32,000 | 6,073 | 47 s | $0.029 | Yes | A complete answer |
| Second test | DOC-05 | 32,000 | 7,089 | 64 s | $0.034 | **No** | Gave the five scores, but the problem list was only "1." with no text |
| Second test | DOC-14 | 32,000 | 32,000 | 257 s | $0.143 | **No** | The same as the first test: about 0.78 million blank characters, then cut off |

The four calls cost $0.77 together.

- The first test had two calls planned. It stopped after the cut-off, so DOC-08 was never sent.
- The second test had five calls planned. Its rule was to stop after two unusable replies, so two documents were never sent.
- After that, GLM 5.4 was left out, and round 2 went on with Mistral 5 Flash only.

## What is not proven

- **Why it wrote blank characters.** The records show that it happened, not the cause. It could be the model, the service or the fixed
  answer format. This was not tested.
- **That long thinking was the cause.** The log counts 9,022 and 7,288 thinking tokens in the two cut-off replies, well below the limits.
- **How often it would fail.** Four calls on three documents are too few to say.
- **How good it is at finding flaws.** The judge never saw a GLM 5.4 reply.
- **That it would fail elsewhere.** Other settings and other services were not tried.

## Where the records are

| What | Where in this folder |
|---|---|
| Plan and limits | `PLAN_paid_round2_2026-12-27.md`, `settings_round2.json` |
| First test: log and full reply | `test_calls/logs/zai-glm-5-4.jsonl`, `test_calls/raw/zai-glm-5-4/` |
| Second test: script, log and full replies | `glm_32k_test.py`, `glm_32k_test/logs/zai-glm-5-4.jsonl`, `glm_32k_test/raw/zai-glm-5-4/` |
| Offline test of that script | `tests/test_glm_32k.py`, `tests/test_output_glm_32k_2026-12-27.txt` |
| Change list | `CHANGES.md` |

The full text of each request was not saved as a file of its own. The logs hold the address, the token limit and a hash of the prompt.

Do not mix it up with **GLM 5.3** and **GLM 5.3 Flash**. Those are the judges, not study models.
