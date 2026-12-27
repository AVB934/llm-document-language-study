# Step 5 plan: paid English round with prompt_v3 (PILOT) — approved 2026-12-22

**This round is a PILOT, not main-study data.** The professor asked for one more English round with paid models. The
main English replies are run fresh in January 2027. This round may run before the 4 Jan freeze. Everything is still
pinned by hash so the runner can be reused unchanged in January (new folder + new config).

## User decisions (2026-12-22)
- Models, in this order, each with its own OK: Qwen4-35B-A3B (OpenRouter, Alibaba), Mistral 5 Nano (Mistral direct),
  Gemini 3.8 Flash (OpenRouter, Google AI Studio), Gemini 3.5 Flash-Lite (OpenRouter, Google AI Studio) = **baseline**.
- Size: 24 documents x 5 replies = 120 calls per model, 480 in all.
- Caps: Qwen $1, Nano $2, Gemini 3.8 Flash $6, Flash-Lite $1, **round $10**.
- Stop limits: as proposed (below). Balance read every N = 10 calls. Freeze stays 4 Jan.
- Telugu check: prompt_v3 UNCHANGED (English) + one Telugu document, one call per model; its own small step AFTER the
  runner is built. The user picks the document from telugu_doc/ (names and sizes listed, files not opened).

## 1. Runner
run_round.py imports paid_test_rev1.py (hash-pinned, unchanged) and reuses: request shape, one attempt, 1,800 s timeout,
key loader and scrubber, raw save, reply parts, copy check, v2-path check, pin check, worst case, prices, pins.
New: 24 docs x 5 replies, 24 built-prompt hashes pinned, fixed-seed run_order.json, model + round caps, resume,
new stop rules, balance every N, --max-calls, --status, --retry-rejected, --close, --make-order, --balance, --dry-run.

## 2. Resume and never-twice
Id = model | DOC | reply. Write order: "started" (synced) -> send -> raw file -> "result" -> "checks". An id with a
"started" record is never sent again automatically. Sent but no recorded answer = "unclear": never re-sent, counted at
worst case; rebuilt from the raw file if that holds an answer. Timeouts and unreadable HTTP 200 bodies are unclear.
Rejected before any answer (HTTP >= 400, no tokens, no reply): ONE re-send, only with --retry-rejected.

## 3. Timing
Sequential, one call at a time, one model at a time. Estimates (2-call test, +50%): Qwen 1-2 h, Nano 2-4 h,
Gemini 3.8 Flash 1-2 h, Flash-Lite < 10 min.

## 4. Spend guard
Before each call: model spent + worst case <= model cap; round spent + worst case <= round cap; OpenRouter limit
remaining minus costs not yet shown >= worst case. Spent = real costs + worst case of unclear calls. Balance read before,
every 10 calls and at the end, compared round-wide (baseline file) so lag does not add up: bigger -> 60 s re-read ->
still bigger -> ALARM (round stops); smaller -> note; at the end a smaller rise is re-read after 60 s and 120 s.
Likely cost ~$2.85 for the round; high ~$7.2; worst case (all max_tokens) ~$64.6 (the caps stop long before).

## 5. Stops
At once: schema refused, provider/model mismatch, HTTP 401/402/403, a cap/limit check (nothing sent), pinned hash
differs (at start). Whole round: spend ALARM. Counts: no-answer errors 3 in a row or 10 in total; cut-off replies 2 in
total; empty replies 3 in a row; unreadable JSON 5 in a row. Recorded only: copied sentences found (n of m), loose
matches, lines without " - ", a single "needs a look" parse.

## 6. Records
logs/<model>.jsonl (append only; every record carries phase "pilot"), raw/<model>/<DOC>_r<k>_try<n>.json. The parse
(parse_reply_v3) and the checks (judge input buildable, same as v2 path) are recorded per call in the log. Separate
parsed/ and judge_inputs/ files: a later small offline step (parse_round.py), not built yet. No judge call.

## 7. Judge (later, note only)
Free GLM-5.3 (Decart), instructions v1, scoring rule rev2; ~480 judge calls + retries; free limit 1,000 requests/day
(every attempt counts); Decart rate limits seen 18-19 Dec; results sealed until the user types UNSEAL.

## 8. Telugu
Own small step after this build: prompt_v3 unchanged + one Telugu document (user's pick), one call per model. A full
Telugu round would need Telugu versions of the 24 study documents with the same planted flaws and a Telugu answer key.

## 9. Freeze (4 Jan)
This pilot may run before it. For January pin: prompt_v3 files, build/parse/judge-input scripts, 24 documents + 24
prompt hashes, answer key f20201b5, judge inputs, run_round.py + test output, the January config and run order, model
ids / provider pins / max_tokens / prices, paid_test_rev1.py, mistral_check.py and pilot5 run_pilot.py (imported).

## 10. Not confirmed
Nano speed/cost from 1 call; Gemini from 2; Mistral rate limits on the key; Nano default reasoning; size of the
OpenRouter usage lag; /generation 404 cause; whether the $15 key limit is one-off or monthly and whether the key is
shared; the 1,000/day free allowance on this account; prices after 21 Dec; Telugu with strict JSON.
