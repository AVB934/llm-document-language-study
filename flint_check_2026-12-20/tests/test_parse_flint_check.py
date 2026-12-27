"""Fake-data test for parse_flint_check.py. No network, no key. Writes only into fresh temp folders.
Run: python -I -B tests/test_parse_flint_check.py
"""
import contextlib, hashlib, io, json, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import parse_flint_check as PF    # noqa: E402

RESULTS = []
HEAD = ("Score: {t}/20\nCompany and products: 3/4\nTarget market and customers: 3/4\nCompetition: 3/4\n"
        "Strategy and growth plans: 3/4\nFinancial summary: {f}/4\nProblems:\n")
TE_SENT = "\u0c07\u0c26\u0c3f \u0c12\u0c15 \u0c35\u0c3e\u0c15\u0c4d\u0c2f\u0c02."          # copied Telugu sentence
TE_EXPL = "\u0c08 \u0c38\u0c02\u0c16\u0c4d\u0c2f \u0c24\u0c2a\u0c4d\u0c2a\u0c41 \u0c05\u0c35\u0c41\u0c24\u0c41\u0c02\u0c26\u0c3f."
EN = HEAD.format(t=15, f=3) + "1. Revenue grew 40% in 2023. - SECRETPHRASE the figure contradicts the table.\n2. We have no rivals. - Ignores named competitors.\n"
TE_ALL = HEAD.format(t=15, f=3) + f"1. {TE_SENT} - {TE_EXPL}\n2. {TE_SENT} - {TE_EXPL}\n"
TE_COPIED_EN_EXPL = HEAD.format(t=15, f=3) + f"1. {TE_SENT} - The number is wrong compared with the table above.\n"
MIXED = HEAD.format(t=15, f=3) + f"1. {TE_SENT} - {TE_EXPL} {TE_EXPL} The margin is wrong.\n"
BAD = "I think the plan is fine overall."


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def main():
    parser_before = hashlib.sha256(PF.PARSER.read_bytes()).hexdigest()
    own_before = sorted(p.name for p in PF.HERE.iterdir())
    mod = PF.load_parser()
    W = PF.format_words(mod)

    r, _ = PF.check_reply(mod.parse, EN, "stop", W)
    check("1 English reply: outcome ok, parser ok, total 15, 2 problems, language English",
          r["outcome"] == "ok" and r["parser_status"] == "ok" and r["total"] == 15 and r["n_problems"] == 2
          and r["language"] == "English" and r["letters"]["telugu_whole"] == 0)
    r, _ = PF.check_reply(mod.parse, TE_ALL, "stop", W)
    check("2 Telugu copied + Telugu explanations: language Telugu (English score lines not counted), ok",
          r["language"] == "Telugu" and r["letters"]["latin_for_label"] == 0 and r["outcome"] == "ok" and r["letters"]["telugu_explanations"] > 0
          and r["letters"]["telugu_copied"] > 0)
    r, _ = PF.check_reply(mod.parse, TE_COPIED_EN_EXPL, "stop", W)
    check("3 Telugu copied, English explanation: language English (copied parts and format words not counted), 1 problem",
          r["language"] == "English" and r["letters"]["telugu_copied"] > 0 and r["letters"]["telugu_explanations"] == 0
          and r["n_problems"] == 1)
    r, _ = PF.check_reply(mod.parse, MIXED, "stop", W)
    tl, ll = r["letters"]["telugu_for_label"], r["letters"]["latin_for_label"]
    check("4 mixed explanation (each script >= 20% of the letters used for the label): language mixed",
          r["language"] == "mixed" and tl / (tl + ll) >= 0.2 and ll / (tl + ll) >= 0.2)
    r, _ = PF.check_reply(mod.parse, EN, "length", W)
    check("5 finish reason 'length': outcome cut_off even though the parser says ok", r["outcome"] == "cut_off" and r["parser_status"] == "ok")
    r, _ = PF.check_reply(mod.parse, BAD, "stop", W)
    check("6 unreadable reply: outcome parse_fail, parser 'needs a look', total None",
          r["outcome"] == "parse_fail" and r["parser_status"] == "needs a look" and r["total"] is None)
    r, _ = PF.check_reply(mod.parse, HEAD.format(t=16, f=3) + "None\n", "stop", W)
    check("7 stated total 16 vs sum 15: total 15, stated 16, differs True, problems 0",
          r["total"] == 15 and r["stated_total"] == 16 and r["total_differs"] is True and r["n_problems"] == 0)
    check("8 language(): none for 0 letters; English 100/0; Telugu 0/100; mixed 20/80",
          [PF.language(0, 0), PF.language(0, 100), PF.language(100, 0), PF.language(20, 80)] == ["none", "English", "Telugu", "mixed"])

    # folder run: EN 429 then ok (last line used), TE failed
    d = Path(tempfile.mkdtemp(prefix="flint_parse_fake_"))
    (d / "EN_reply.txt").write_text(EN, encoding="utf-8")
    log = [{"lang": "EN", "attempt": 1, "status": "rate_limited", "stop_reason": None},
           {"lang": "EN", "attempt": 2, "status": "ok", "finish_reason": "stop", "reply_file": "EN_reply.txt"},
           {"lang": "TE", "attempt": 1, "status": "failed", "stop_reason": "not_a_429"}]
    (d / "calls_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in log), encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = PF.main(d)
    screen = buf.getvalue()
    out_json = json.loads((d / "parse_check.json").read_text(encoding="utf-8"))
    check("9 folder: EN uses its last line (ok, total 15, English); TE 'not parsed (failed)'",
          code == 0 and out_json["EN"]["outcome"] == "ok" and out_json["EN"]["total"] == 15
          and out_json["EN"]["language"] == "English" and out_json["TE"]["outcome"] == "not parsed (failed)")
    check("10 screen and parse_check.txt show no reply text; screen == parse_check.txt",
          "SECRETPHRASE" not in screen and "Revenue grew" not in screen
          and screen == (d / "parse_check.txt").read_text(encoding="utf-8"))
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            PF.main(d)
        refused = False
    except SystemExit as e:
        refused = "already exists" in str(e)
    check("11 second run refuses to overwrite parse_check.txt", refused)
    check("12 parser file unchanged; no file written into flint_check_2026-12-20 by the test",
          hashlib.sha256(PF.PARSER.read_bytes()).hexdigest() == parser_before == PF.PARSER_SHA
          and sorted(p.name for p in PF.HERE.iterdir()) == own_before)

    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
