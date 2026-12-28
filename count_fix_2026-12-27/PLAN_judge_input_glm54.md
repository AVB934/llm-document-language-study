# How the judge input for GLM 5.4 would use the new split (plan only, 27 December 2026)

Nothing here is built. A full GLM 5.4 run and its judging are not approved.

**The rule: one split, made once, used everywhere.** The judge never splits a list itself. It gets a list that our script has already split and numbered.

1. **Reply log.** The GLM run script reads each reply with `parse_reply_v3b.py` and logs that result.
2. **Parse step.** It reads the saved raw reply again with the same script and stops if the result differs from the log. It writes `problems` and `n_problems` to the judge input file. Warnings go to a separate list for a person to read, never to the judge.
3. **Judge message.** `judge_input_v3.py` stays unchanged. It writes the split problems as 1, 2, 3 ..., one per line. Problem 3 in the reply is therefore problem 3 for the judge.
4. **Judge answer check.** The existing check already refuses a problem number above `n_problems`. With the new split, that limit is the true number of problems.
5. **Hand-check sheets and results.** They take the same `problems` list, so a person, the judge and the metrics all use the same numbers.

**Checks before any judge call**
- The new script is locked by its hash in the run, parse and judge steps.
- For every reply, the numbered list in the judge message has exactly `n_problems` items, and their texts equal a fresh split of the raw reply.
- A made-up reply with 4 problems on one line reaches the judge message as 4 numbered lines.
- Every reply with a warning is listed for you before the judge run.

**What stays as it is.** Judge instructions, judge model, flaw descriptions and the rule on when a flaw counts as found.

**Flash-Lite, round 1.** The judge saw the old numbering for the 17 replies. The new counts must not be mixed with those judge answers. Any corrected Flash-Lite result needs its own decision: judge the 17 again with the new split, or mark them by hand.
