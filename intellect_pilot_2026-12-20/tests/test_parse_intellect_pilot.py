"""Fake-data test for parse_intellect_pilot.py. No network, no key. Builds a fake calls.jsonl in a temp folder.
Run: python -I -B tests/test_parse_intellect_pilot.py
"""
import contextlib, hashlib, io, json, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import parse_intellect_pilot as PP    # noqa: E402

MODEL = PP.MODEL
MARK = "UNIQUEPROBLEMTEXTXYZ"
GOOD = ("Score: 15/20\nCompany and products: 3/4\nTarget market and customers: 3/4\nCompetition: 3/4\n"
        "Strategy and growth plans: 3/4\nFinancial summary: 3/4\nProblems:\n1. \"A sentence.\" - " + MARK + ".\n")
DIFFERS = GOOD.replace("Score: 15/20", "Score: 16/20")
NOPROB = GOOD.split("Problems:")[0] + "Problems:\nNone.\n"
GARBAGE = "I am not able to mark this document."
RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def rec(doc, rep, status, reply=None, finish="stop"):
    r = {"key": f"{doc}|{MODEL}|{rep}", "doc": doc, "replica": rep, "model_requested": MODEL, "status": status}
    if status == "ok":
        r.update(reply=reply, finish_reason=finish)
    return r


def build(records):
    d = Path(tempfile.mkdtemp(prefix="parse_fake_"))
    (d / "calls.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records) + "{broken line\n", encoding="utf-8")
    return d


def run(d):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            code = PP.main(d)
        except SystemExit as e:
            code = e
    return code, buf.getvalue()


def main():
    mod = PP.load_parser()
    pg, pd, pn, px = (mod.parse(t) for t in (GOOD, DIFFERS, NOPROB, GARBAGE))
    check("precondition: GOOD parses ok; GARBAGE does not; DIFFERS flags total_differs", pg["status"] == "ok"
          and px["status"] != "ok" and pd["total_differs"] is True)
    # everything ok except special cells
    recs = []
    special = {("DOC-01", 1): rec("DOC-01", 1, "ok", GOOD, finish="length"),
               ("DOC-01", 2): rec("DOC-01", 2, "ok", GARBAGE),
               ("DOC-02", 1): rec("DOC-02", 1, "failed"),
               ("DOC-02", 2): rec("DOC-02", 2, "empty"),
               ("DOC-02", 3): rec("DOC-02", 3, "provider_mismatch"),
               ("DOC-02", 4): rec("DOC-02", 4, "rate_limited_stop"),
               ("DOC-03", 1): rec("DOC-03", 1, "ok", DIFFERS),
               ("DOC-03", 2): rec("DOC-03", 2, "ok", NOPROB)}
    left = {("DOC-24", 5), ("DOC-24", 4)}
    for d in PP.DOCS:
        for r in range(1, 6):
            if (d, r) in left:
                continue
            recs.append(special.get((d, r), rec(d, r, "ok", GOOD)))
    recs.insert(0, rec("DOC-05", 1, "failed"))            # an earlier failed line, later ok: ok wins
    recs.append({"key": "DOC-01|other-model|1", "model_requested": "other-model", "status": "ok", "reply": GOOD})
    d = build(recs)
    code, screen = run(d)
    rep = (d / "parse_report.txt").read_text(encoding="utf-8")
    out = [json.loads(l) for l in (d / "parsed_intellect_pilot.jsonl").read_text(encoding="utf-8").splitlines()]
    o = {(r["doc"], r["replica"]): r["outcome"] for r in out}
    exp_noprob = "ok" if pn["status"] == "ok" else "parse_fail"
    exp_diff = "ok" if pd["status"] == "ok" else "parse_fail"
    check("cut-off (finish length) -> cut_off; garbage -> parse_fail", o[("DOC-01", 1)] == "cut_off" and o[("DOC-01", 2)] == "parse_fail")
    check("total_differs and no_problems replies get the parser's own outcome, and are flagged",
          o[("DOC-03", 1)] == exp_diff and o[("DOC-03", 2)] == exp_noprob and "total_differs 1" in rep
          and f"no_problems {int(pn['n_problems'] == 0)}" in rep)
    check("earlier failed line then ok -> ok", o[("DOC-05", 1)] == "ok")
    n_parse_fail = 1 + (exp_diff == "parse_fail") + (exp_noprob == "parse_fail")
    n_ok = 120 - 2 - 4 - n_parse_fail - 1
    check(f"report: planned 120, ok {n_ok}, FAILED {4 + 1 + n_parse_fail}, left 2",
          f"planned 120 | ok {n_ok} | FAILED {4 + 1 + n_parse_fail} | left 2" in rep)
    check("report: failed by reason lists cut_off 1, failed 1, empty 1, provider_mismatch 1, rate_limited_stop 1",
          all(s in rep for s in ("cut_off 1", f"parse_fail {n_parse_fail}", "failed 1", "empty 1", "provider_mismatch 1", "rate_limited_stop 1")))
    check("report table: DOC-02 row shows FAIL EMPTY PROV 429 ok; DOC-24 row ends with two '-'",
          [x.split() for x in rep.splitlines() if x.startswith("DOC-02")][0] == ["DOC-02", "FAIL", "EMPTY", "PROV", "429", "ok"]
          and [x.split() for x in rep.splitlines() if x.startswith("DOC-24")][0][-2:] == ["-", "-"])
    check("parsed jsonl: one line per ok-logged reply (114), layout of parsed_pilot + finish_reason + outcome, other model ignored",
          len(out) == 114 and all(sorted(r) == sorted(["call_id", "doc", "model", "replica", "parse_status", "scores", "total",
                                                         "stated_total", "total_differs", "n_problems", "problems",
                                                         "finish_reason", "outcome"]) for r in out)
          and all(r["model"] == MODEL for r in out))
    check("unreadable line counted (1); exit 1 because of failures", "unreadable lines 1" in rep and code == 1)
    check("no reply text printed on screen", MARK not in screen and "A sentence" not in screen)
    code2, _ = run(d)
    check("refuses to overwrite its outputs", isinstance(code2, SystemExit) and "already exists" in str(code2))
    d2 = build([rec(dd, r, "ok", GOOD) for dd in PP.DOCS for r in range(1, 6)])
    code3, screen3 = run(d2)
    check("all 120 ok -> exit 0, FAILED 0, left 0", code3 == 0 and "ok 120 | FAILED 0 | left 0" in screen3)
    check("parser pinned hash checked (0f6a2a87)", PP.PARSER_SHA.startswith("0f6a2a87")
          and hashlib.sha256(PP.PARSER.read_bytes()).hexdigest() == PP.PARSER_SHA)


if __name__ == "__main__":
    main()
    n = sum(ok for _, ok in RESULTS)
    print(f"\n{n}/{len(RESULTS)} passed")
    sys.exit(0 if n == len(RESULTS) else 1)
