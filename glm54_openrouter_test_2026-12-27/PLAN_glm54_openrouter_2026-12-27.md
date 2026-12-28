# GLM 5.4 through OpenRouter: plan (27 December 2026)

Test only, not study data. Nothing is sent without the user's OK for that step.

## First test

- **Model:** `z-ai/glm-5.4`, served by Z.ai's own service only, no fallback. $1.40 per million tokens in, $4.40 out (public list, 27 December).
- **Sent:** the same prompt v3, document and strict JSON format as for the other paid study models, in one user message. The study has no
  separate system prompt.
- **Not sent:** thinking setting, temperature, seed, top_p.
- **Output limit:** 32,000 tokens.
- **Calls:** DOC-14, DOC-18, DOC-05, once each. No automatic retries. Cap $0.50; worst case $0.44.

## Rule, fixed before any call

- **A. Usable:** finished normally, valid JSON with all five scores, and a problem list with real text or "None".
- **B. List format:** each problem on its own numbered line. Reported separately.
- **The test passes if all 3 replies meet A.** If any reply fails B, the report says so, and how to count it is decided before a full run.

How the script reads "real text": at least 3 words. A reply with "None" has no list, so B does not apply to it.

## Full run: NOT approved, no code for it here

- 24 documents x 5 = 120 replies. **Cap: $8.** Likely cost about $3 to $6 (5,500 to 10,000 output tokens a reply).
- If every reply reached the output limit, it would cost about $17. The cap would stop the run long before that.
- Left on the key on 27 December: $12.26 of its $15 limit.
- The judge, GLM 5.3 Flash, is from the same family as GLM 5.4. A hand check of the judge would be needed.
