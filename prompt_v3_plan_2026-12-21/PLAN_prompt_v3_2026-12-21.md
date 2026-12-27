# prompt_v3 plan: structured output for the score part (2026-12-21, PLAN ONLY)

Nothing built, no model calls, no key read. Files read (read-only) and their hashes: read_files_hashes_2026-12-21.csv.
prompt_v2.txt (c1c9d8cc...) and everything in corpus_main/study_config/ stay untouched.

## Today (prompt_v2)
- Reply layout asked for: "Score: [total]/20", then five lines "<criterion>: [score]/4", then "Problems:" and
  "1. [copied sentence] - [what is wrong]", or "None".
- The square brackets are placeholders, but nothing says so; Gemini 3.5 Flash-Lite copied them ("Competition: [3]/4")
  in 43 of 120 pilot replies; 2 replies had a stated total different from the sum.
- Parser (parse_reply_2026-12-16.py, not installed): reads the "Score: N/20" line (kept as stated_total), the five
  "name: N/4" lines (brackets allowed), total = sum of the five, and the numbered items after "Problems:"
  (numbers removed, continuation lines joined) -> problems = list of texts, n_problems.
- Judge (v7): gets only the problems, rebuilt as "1. <text>" lines under "REVIEWER'S NUMBERED PROBLEM LIST"
  ("(no problems listed)" if none). It never sees the scores.

## Options
- A1: one call, JSON {five integer scores, "problems": one free-text string numbered 1., 2., ...}.
- A2: one call, JSON {five integer scores, "problems": list of free-text strings, one per problem}.
- B: two calls (structured scores; free-text problems).
- C: keep free text, fix only the template wording (no brackets, no model total).
See the chat report of 2026-12-21 for the comparison; recommendation A2, with C as fallback.

## Freeze checklist (prompt_v3)
New files only, in a new dated folder: prompt_v3.txt, schema_v3.json, build_prompt_v3.py, parse_reply_v3.py,
judge-message adapter, tests. marking_scheme_v2.txt reused byte-identical (70eed6ed...). Pinned hashes: those files +
answer key f20201b5 + 24 documents + 24 built prompts + judge_instructions_v1 (d022b766) + run config.
