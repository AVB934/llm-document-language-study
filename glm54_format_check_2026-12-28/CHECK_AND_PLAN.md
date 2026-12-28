# Why GLM 5.4 failed through Mistral, and a small test (28 December 2026)

Check of saved files and public documentation. No paid calls, nothing existing changed.

## 1. The seven saved replies

"Backslash" matters because JSON needs one for a quote mark inside text (`\"`) and for a new line (`\n`).

| Route, document | Where the answer text stopped | What came next | Closed early by a quote mark? | Quote style its thinking settled on | Backslashes in the answer |
|---|---|---|---|---|---|
| Mistral, DOC-14 (limit 128,000) | `...Company and products section, which says: "` | 3,802,080 blank characters, cut off | **Yes** | escaped double quotes `\"` | 0 |
| Mistral, DOC-14 (limit 32,000) | `...sentence in the financial summary, "` | 783,582 blank characters, cut off | **Yes** | escaped double quotes `\"` | 0 |
| Mistral, DOC-05 | `"1. "` | two line breaks and `}` | **Yes** | escaped double quotes: its draft begins `"1. \"A contract manufacturer` | 0 |
| Mistral, DOC-18 | complete, 4 problems on one line | normal end | No | single quotes | 0 |
| OpenRouter, DOC-14 | complete, 3 problems on one line | normal end | No | no choice stated; used single quotes | 0 |
| OpenRouter, DOC-05 | complete, 5 problems on one line | normal end | No | single quotes | 0 |
| OpenRouter, DOC-18 | `...or “grew”.”}XXX` | normal end | No, but the ending is odd | no choice stated; used curly quotes | 0 |

- All 7 thinking texts planned `\n` between problems. No answer contains one.
- Replies with at least one backslash, other paid study models, same strict format: Gemini 3.8 Flash 120 of 120, Qwen 120, Mistral 5 Nano 120, Mistral 5 Flash 120, Gemini 3.5 Flash-Lite 68.

## 2. Differences between the two requests

Rebuilt with the original hash-locked code. The full Mistral request was not saved; the logs confirm its prompt hash, address and limit.

| | Mistral | OpenRouter |
|---|---|---|
| Address | api.mistral.ai | openrouter.ai |
| Model name | `zai-glm-5-4` | `z-ai/glm-5.4` |
| Who runs the model | Mistral | Z.ai |
| Output limit | 128,000 (1 reply), 32,000 (3 replies) | 32,000 |
| `provider` (Z.ai only, no fallback) | not sent | sent |
| `usage: include` (asks for the cost) | not sent | sent |
| Our waiting time | 3,600 s | 1,800 s |

Identical: the prompt, the strict JSON format, one user message, and no temperature, thinking setting, seed or top_p. Both sides counted the same number of input tokens (1,741 / 1,774 / 1,803).

## 3. Mistral's documentation (read 28 December 2026)

- Structured outputs are listed as supported for GLM 5.4, which Mistral runs itself. [Features](https://docs.mistral.ai/inference/model-features), [release note](https://docs.mistral.ai/resources/release-notes/2026-12-02-zai-glm-5-4-release)
- For third-party models "(for example GLM), the schema is still enforced, but field descriptions may not influence the output". [Chat API](https://docs.mistral.ai/api/endpoint/chat)
- `strict` is off by default. What it does is not explained. [Chat API](https://docs.mistral.ai/api/endpoint/chat)
- JSON mode needs the word JSON in the prompt, or "the model may produce an infinite whitespace stream". Our prompt has the word, and we used the schema format, not JSON mode. [Known limitations](https://docs.mistral.ai/resources/known-limitations)
- Not documented: how the schema is enforced for GLM 5.4, any known fault with it, its thinking settings, or a setting that would fix this.
- Outside Mistral, the same endless-blank fault is reported for software that forces JSON: blanks stay allowed between JSON parts without a limit. [vLLM](https://github.com/vllm-project/vllm/pull/44619). Whether Mistral uses that software is not known.

## 4. Proven, likely, unknown

**Proven from the files**
- In all 3 failures a plain quote mark closed the text where a quotation was about to begin.
- The 3 replies whose thinking settled on `\"` are exactly the 3 failures.
- GLM wrote no backslash in any of its 7 answers, on either route. The other models did, in the same format.
- The token limit, the prompt and the strict format do not explain the difference between the routes: a 32,000 limit failed too, and the other two were the same.

**Likely**
- With the strict format on, GLM 5.4's backslashes are lost or blocked. `\"` becomes `"`, which ends the text. The format then allows only `}` or blanks, and GLM sometimes writes blanks until the limit.
- The same fault explains the lists on one line (`\n` is lost).
- **OpenRouter has the same weakness.** Its 3 replies avoided double quotes, so the fault was never triggered. The DOC-18 ending may be a sign of it.

**Cannot be told**
- Whether the backslash is lost in the model, in the strict-format software, or in later processing.
- How often it would happen in 120 replies on either route.
- Whether Mistral is worse than Z.ai: 4 and 3 replies are too few.

## 5. Options

| Option | Would it help? | Fair comparison with the other models? |
|---|---|---|
| **A. Same prompt, strict format switched off (recommended)** | Likely, if the strict format is the cause. The prompt already asks for one JSON object with these six keys | **Mostly.** Same words, documents, counting and judge. But the others had the format enforced, so this must be reported. Fully fair if every model runs this way in January |
| B. JSON mode instead of the schema | Unclear: JSON is still enforced, and support for GLM 5.4 is not stated | Mostly, as A |
| C. Schema with `strict` off | Unclear: the effect is not documented | Nearly the same as now |
| D. Tell the model to use single quotes | Likely stops the early closing, but not the one-line lists | **No**, the prompt changes. Fair only if all models are run again |
| E. Change thinking, temperature or repeat penalties | Does not address the cause | **No**, it changes how GLM works |
| F. One field per problem instead of one text | Fixes the one-line lists, not the quote marks | **No**, unless all models are run again |

## 6. Proposed test: option A on Mistral

- **Calls:** 6, in this order: DOC-14, DOC-05, DOC-18, DOC-14, DOC-05, DOC-18. No retries. Test only, not study data.
- **Request:** as the earlier Mistral calls, with the JSON format setting left out. The full request is saved without the key.
- **Limit:** 16,000 output tokens for this test, to keep a runaway cheap. The longest normal GLM reply so far used 8,772.
- **Cost:** worst case about $0.46 of the $0.50 cap. Likely about $0.20.

**Pass rule, fixed before any call**
1. *Usable* (same rule A as before): finished normally below the limit, valid JSON with all five scores, and a problem list with real text or "None". Text or code fences around the JSON make a reply unusable. Nothing is repaired.
2. **The test passes only if all 6 replies are usable.** It stops at the first reply that reaches the limit, or at the second unusable reply.
3. Reported separately, not part of the pass: each problem on its own line; warnings; number of problems.
4. *Cause:* if at least one answer contains a correct `\"` or `\n`, GLM can write them without the strict format, which supports the explanation above. If none does, the strict format alone is not the cause.

**What a pass would not show:** six good replies cannot rule out occasional failures. Even a true failure rate of about 1 in 3 would give six good replies about 9% of the time.
