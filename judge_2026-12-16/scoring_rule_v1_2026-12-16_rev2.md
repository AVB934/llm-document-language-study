# Scoring rule v1 (16 December 2026)

Revision 1, 16 December 2026: adds the main-run rule in section 5. Nothing else changed from `scoring_rule_v1_2026-12-16.md`, which is kept.

Revision 2, 18 December 2026: adds the problem_no rule in section 3. Nothing else changed from `scoring_rule_v1_2026-12-16_rev1.md`, which is kept.

This rule says how the planted flaws in a reply are counted as found. It is written before any reply is judged or scored.

## 1. What "found" means

A planted flaw is found at one of three nested levels:

- **L1, pointed at it:** a numbered problem quotes or clearly refers to the changed sentence or the other sentence, for any reason.
- **L2, understood:** L1, and the same problem says that sentence does not fit, is wrong, contradicts something or is not supported, and gives the clash as the reason.
- **L3, fully explained:** L2, and the same problem clearly names both sides of the clash.

The levels are nested: L3 means L2, and L2 means L1. All three levels for a flaw must come from one numbered problem. Problems are never combined.

## 2. Which result counts

- **L2 is the main result for H2.**
- L1 and L3 are reported as extra checks only.

## 3. What the judge gives

- For each of the document's 4 planted flaws the judge gives only TRUE or FALSE for L1, L2 and L3, plus the number of the problem it used (0 if none).
- problem_no is the number of the one problem the judge used for that flaw; 0 when L1, L2 and L3 are all FALSE; at least 1 when any is TRUE. (Added 18 December 2026.)
- The judge does not score the overview, and it gives no reasons.
- The judge's exact instructions are in `judge_instructions_v1.txt`. That file is fixed, and its SHA-256 hash is recorded.

## 4. Extra problems

- A problem is **matched** if it is the problem number given for at least one flaw with L1 TRUE.
- Every other problem in the reply is an **extra problem**.
- Extra problems are counted and reported separately. They are kept out of H2.

## 5. How the judge is run

- One judge model, one fixed model version. The model and version are named and recorded before the first judge call.
- Temperature 0.
- Forced JSON output. Each reply is checked by `validate_judge_output.py`: the JSON must be valid, it must have exactly the document's 4 flaw ids, and the levels must be nested (L3 → L2 → L1).
- Every reply is judged **twice**, to check that the judge repeats itself. Agreement between the two runs is reported.
- **The first run is the main run.** All reported results come from it. The second run is used only for the repeatability check. (Added 16 December 2026.)
- Every raw judge output is saved unchanged, together with the exact input sent.

## 6. What the judge sees

For each flaw the judge sees only:

- the changed sentence;
- the other sentence, or "same sentence";
- one fixed CLASH sentence per flaw type (slot groups S1, S2, S3, S4 close and S4 far).

It also sees the reply's numbered problem list.

The judge never sees the model name, the language, the replica number or the slot name. The study flaw ids (for example 05-W1) contain a slot letter, so the judge is shown neutral labels F1 to F4 instead. The labels are mapped back to the study ids after the run, and the checker is given the same labels.

## 7. Checking the judge against hand marks

- The researcher marks a sample of replies by hand without seeing the judge's answers: 0 = not found, 1 = pointed at it, 2 = understood, 3 = fully explained.
- A hand mark of 2 or 3 counts as L2 TRUE. A mark of 0 or 1 counts as L2 FALSE.
- On the **test set** (60 replies, 20 per model, so 240 flaw checks), agreement on L2 is reported as:
  - percent agreement;
  - Cohen's kappa;
  - agreement on the TRUE cases on their own: of the flaw checks that either the judge or the hand marks call TRUE, the share that both call TRUE (2a / (2a + b + c)).
- **The bar is kappa ≥ 0.70** on L2.
- **If kappa is below the bar:** the instructions are revised **once**, using only the **practice set** (20 replies). The revised judge is then tested again on a **new** sample of replies. That sample is drawn by code from replies in neither earlier set, with a new seed recorded before the draw. The result of that second test is final.

## 8. The samples

- Drawn by code with seed 20261216, without anyone looking at a reply, from the 360 replies in `parsed_pilot_2026-12-16.jsonl`.
- Practice set: 20 replies. Test set: 60 replies. The two sets do not overlap.
- Test set: 20 replies per model, and every document appears at least twice.
- The list is in `sample_ids.csv`, and its hash is recorded.
