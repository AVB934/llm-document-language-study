"""judge_input_v3.py: turn a parsed prompt_v3 reply into judge input. Calls no model, writes no file.

  user_message(fl, rep)   the judge's user message for one reply: the 4 planted flaws as F1-F4 and the reply's
                          numbered problem list. The lines that build it are copied UNCHANGED from
                          judge_2026-12-17/run_judge_2026-12-18_v7.py (build_pilot_jobs), so a v3 reply gives the
                          same bytes as a v2 reply with the same problems. The judge never sees scores or totals.
                          The system message stays judge_instructions_v1.txt (not touched here).
  to_parsed_record(...)   one line in the same layout as pilot5_results_2026-12-16/parsed_pilot_2026-12-16.jsonl
                          (same fields, same order; scores keyed by the v2 criterion names; stated_total and
                          total_differs are None because a v3 reply has no stated total).

Refuses (ValueError) a reply that is not "ok", whose problem count does not match, or not exactly 4 flaws.
"""
LABELS = ["F1", "F2", "F3", "F4"]
V2_NAMES = ["Company and products", "Target market and customers", "Competition",
            "Strategy and growth plans", "Financial summary"]
V3_SCORE_KEYS = ["company_and_products", "target_market_and_customers", "competition",
                 "strategy_and_growth_plans", "financial_summary"]


def user_message(fl, rep):
    """fl: the 4 flaws of the document, F1-F4 order, each with changed_sentence, other_sentence, clash.
    rep: the output of parse_reply_v3.parse (or of the v2 parser)."""
    if rep.get("status") != "ok" or len(rep["problems"]) != rep["n_problems"]:
        raise ValueError("reply is not ok or its problem count does not match; not sent to the judge")
    if len(fl) != 4:
        raise ValueError(f"{len(fl)} flaws, expected 4")
    # ---- lines copied unchanged from run_judge_2026-12-18_v7.py
    if not rep["problems"]:
        problems = "(no problems listed)"
    else:
        problems = "\n".join(f"{i}. {p}" for i, p in enumerate(rep["problems"], 1))
    blocks = [f"{lab}\nCHANGED SENTENCE: {f['changed_sentence']}\nOTHER SENTENCE: {f['other_sentence']}\nCLASH: {f['clash']}"
              for lab, f in zip(LABELS, fl)]
    user = ("PLANTED FLAWS (use these ids in your JSON: F1, F2, F3, F4)\n\n" + "\n\n".join(blocks)
            + "\n\nREVIEWER'S NUMBERED PROBLEM LIST\n" + problems)
    # ---- end of copied lines
    return user


def to_parsed_record(call_id, doc, model, replica, rep):
    return {"call_id": call_id, "doc": doc, "model": model, "replica": replica, "parse_status": rep["status"],
            "scores": {name: rep["scores"][key] for name, key in zip(V2_NAMES, V3_SCORE_KEYS)},
            "total": rep["total"], "stated_total": None, "total_differs": None,
            "n_problems": rep["n_problems"], "problems": rep["problems"]}
