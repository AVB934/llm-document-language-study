"""test_parse_round.py: offline FAKE tests for parse_round.py (paid_round_2026-12-22, PILOT). Written 2026-12-23,
BEFORE parse_round.py, with the expected answers.

The real logs and raw files are NEVER given to parse_round.py here. Every case builds a fake round folder inside
tests/_tmp_parse_round/ (removed at the end) with fake logs and fake raw files in the runner's layout, plus a byte copy
of round_config_rev1.json and run_order.json (so the real 4 x 120 ids are used). Real inputs (the 24 documents, the
judge inputs, prompt_v3 files, run_round_rev1.py, paid_test_rev1.py) are only read through the pinned modules. Their
hashes, the real logs, the real raw/ folder listing + hashes, and the absence of real parsed/ and judge_inputs/ folders
are checked before and after.

No network (sockets blocked), no key, no .env.

Run from paid_round_2026-12-22/:  python -I tests/test_parse_round.py
"""
import sys
sys.dont_write_bytecode = True
import contextlib, csv, hashlib, importlib.util, io, json, re, shutil, socket, traceback, urllib.request  # urllib before the block (ssl)
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # paid_round_2026-12-22/
ROOT = HERE.parent
TMP = HERE / "tests" / "_tmp_parse_round"
DOC_ROOT = ROOT / "corpus_main" / "flaw_build" / "flawed"      # the 24 documents


def _blocked(*a, **k):
    raise RuntimeError("network blocked in tests")


socket.socket = _blocked
socket.create_connection = _blocked


def sha_b(b):
    return hashlib.sha256(b).hexdigest()


def sha(p):
    return sha_b(Path(p).read_bytes())


# ---------------------------------------------------------------- real files: snapshot before
def real_snapshot():
    snap = {}
    for rel in ["run_round_rev1.py", "round_config_rev1.json", "run_order.json", "CHANGES.md", "README.md"]:
        snap[rel] = sha(HERE / rel)
    for p in sorted((HERE / "logs").glob("*.jsonl")):
        snap["logs/" + p.name] = sha(p)
    for p in sorted((HERE / "raw").rglob("*")):
        if p.is_file():
            snap[p.relative_to(HERE).as_posix()] = sha(p)
    for p in sorted((ROOT / "prompt_v3_2026-12-21").glob("*")):
        if p.is_file():
            snap["prompt_v3/" + p.name] = sha(p)
    for rel in ["paid_test_2026-12-21/paid_test_rev1.py", "judge_2026-12-16/judge_inputs_2026-12-16.jsonl"]:
        snap[rel] = sha(ROOT / rel)
    for p in sorted(DOC_ROOT.glob("DOC-*/document.txt")):
        snap[p.relative_to(ROOT).as_posix()] = sha(p)
    snap["real parsed/ exists"] = (HERE / "parsed").exists()
    snap["real judge_inputs/ exists"] = (HERE / "judge_inputs").exists()
    return snap


BEFORE = real_snapshot()

spec = importlib.util.spec_from_file_location("parse_round_under_test", HERE / "parse_round.py")
PR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(PR)
R, T, P, J = PR.R, PR.T, PR.P, PR.J

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({detail})" if detail and not cond else ""))


# ---------------------------------------------------------------- score names as FIELD names, at any level
SCORE_NAMES = list(P.SCORE_KEYS) + list(J.V2_NAMES) + ["total", "scores"]     # v3 keys, v2 names, total, scores
_SCORE_LOWER = {n.lower() for n in SCORE_NAMES}


def score_fields(x):
    """Every field name in x, at any level, that is a score name (case ignored). Text values are never searched."""
    if isinstance(x, dict):
        return [k for k in x if k.lower() in _SCORE_LOWER] + [f for v in x.values() for f in score_fields(v)]
    if isinstance(x, list):
        return [f for v in x for f in score_fields(v)]
    return []


# ---------------------------------------------------------------- fake round builder
FAKE_USER_ID = "user_FAKEID_zz99"
ORDERS = json.loads((HERE / "run_order.json").read_text(encoding="utf-8"))["orders"]
QWEN = "qwen/qwen4-35b-a3b"
QWEN_429 = ORDERS[QWEN][:11]                           # these get a 429 try1 and an answered try2


def doc_lines(doc):
    lines = [ln.strip() for ln in T.doc_text(doc).split("\n")]
    return [ln for ln in lines if len(ln) > 40 and " - " not in ln and '"' not in ln][:6]


def fake_reply(model, iid, kind="normal"):
    """kind: normal (3 problems, all copied exactly), none ("None", 0 problems), badquote (1 of 2 not in the doc),
    needs_look (score 7 -> parse needs a look), leak (a problem names a study model as a whole word),
    sum_* (summary case; the five scores all differ): sum_exact = 3 exact copies; sum_mixed = 5 problems: 1 exact,
    1 found only loosely (double space), 2 without a separator, 1 not in the doc; sum_none = "None";
    sum_look = 3 exact copies and a score 7 (needs a look)."""
    doc = iid.split("|")[0]
    ls = doc_lines(doc)
    scores = {k: 3 for k in P.SCORE_KEYS}
    if kind.startswith("sum_"):
        scores = dict(zip(P.SCORE_KEYS, (1, 0, 2, 4, 3) if kind == "sum_mixed" else (0, 1, 2, 3, 4)))
        exact = f'"{ls[0]}" - clashes.'
        items = {"sum_exact": [exact] * 3, "sum_look": [exact] * 3, "sum_none": [],
                 "sum_mixed": [exact, '"' + ls[0].replace(" ", "  ", 1) + '" - clashes.', "No separator in this one.",
                               "No separator here either.", '"This sentence is not in the document at all." - made up.']}[kind]
        fd = "\n".join(f"{i}. {s}" for i, s in enumerate(items, 1)) or "None"
        kind = "needs_look" if kind == "sum_look" else kind
    elif kind == "none":
        fd = "None"
    elif kind == "badquote":
        fd = f"1. \"{ls[0]}\" - clashes with the plan.\n2. \"This sentence is not in the document at all.\" - made up."
    elif kind == "leak":
        fd = f"1. \"{ls[0]}\" - the Gemini reviewer would agree.\n2. \"{ls[1]}\" - clashes."
    else:
        fd = "\n".join(f"{i}. \"{s}\" - clashes with another part." for i, s in enumerate(ls[:3], 1))
    if kind == "needs_look":
        scores["competition"] = 7
    obj = dict(scores)
    obj["flaw_description"] = fd
    return json.dumps(obj, ensure_ascii=False)


def answered_records(model, iid, attempt, text, rel):
    doc, r = iid.split("|")
    body = {"id": f"gen-fake-{r}", "model": model, "provider": "Fake",
            "choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "cost": 0.0001}}
    raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
    rep = P.parse(text, finish_reason="stop")
    cc = T.copied_check(rep["problems"], T.doc_text(doc))
    res = dict(t="2026-12-22T10:00:00+00:00", model=model, phase="pilot", event="result", id=iid, doc=doc,
               reply_no=int(r[1:]), attempt=attempt, http_status=200, seconds=1.0, outcome="ok", category="answered",
               model_returned=model, provider_returned="Fake", finish_reason="stop", usage=body["usage"],
               prompt_tokens=100, completion_tokens=50, reasoning_tokens=None, cost_usd=0.0001,
               cost_source="usage.cost", generation_id=body["id"], schema_accepted=True, reply=text, reply_issues=[],
               reply_notes=[], raw_file=rel, raw_scrubbed=False, raw_sha256=sha_b(raw))
    items = {"parse_ok": rep["status"] == "ok", "copied": cc, "copied_total": len(cc),
             "copied_found_n": sum(c["found"] for c in cc), "copied_loose_n": sum(c["loose"] for c in cc),
             "no_separator_n": sum(c["split_points"] == 0 for c in cc), "copied_all_found": all(c["found"] for c in cc)}
    chk = dict(t=res["t"], model=model, phase="pilot", event="checks", id=iid, doc=doc, reply_no=int(r[1:]),
               attempt=attempt, parse=json.loads(json.dumps(rep)), items=json.loads(json.dumps(items)), recorded_only=True)
    return raw, res, chk


def build_fake(case, kinds=None, refused=None):
    """A fake round folder with all 480 ids answered. kinds: {(model, iid): kind}.
    refused: {model: how many of its first ids get a 429 try1 and an answered try2}; default: the 11 Qwen ids."""
    kinds = kinds or {}
    refused = {QWEN: len(QWEN_429)} if refused is None else refused
    d = TMP / case
    if d.exists():
        shutil.rmtree(d)
    (d / "logs").mkdir(parents=True)
    for f in ("round_config_rev1.json", "run_order.json"):
        (d / f).write_bytes((HERE / f).read_bytes())
    for model in R.ORDER:
        recs = []
        for iid in ORDERS[model]:
            doc, r = iid.split("|")
            attempt = 1
            if iid in ORDERS[model][:refused.get(model, 0)]:
                rel = R.raw_rel(model, iid, 1)
                err = json.dumps({"error": {"code": 429, "message": "rate-limited upstream",
                                            "metadata": {"user_id": FAKE_USER_ID}}}).encode("utf-8")
                (d / rel).parent.mkdir(parents=True, exist_ok=True)
                (d / rel).write_bytes(err)
                recs.append(dict(event="started", model=model, id=iid, doc=doc, reply_no=int(r[1:]), attempt=1))
                recs.append(dict(event="result", model=model, id=iid, doc=doc, reply_no=int(r[1:]), attempt=1,
                                 http_status=429, outcome="http_error", category="no_answer_error",
                                 error=f"429 rate-limited upstream {FAKE_USER_ID}", cost_usd=0.0, rate_limited=True,
                                 raw_file=rel, raw_scrubbed=True, raw_sha256=sha_b(err), schema_rejected=False))
                recs.append(dict(event="rerun_allowed", model=model, id=iid))
                attempt = 2
            rel = R.raw_rel(model, iid, attempt)
            text = fake_reply(model, iid, kinds.get((model, iid), "normal"))
            raw, res, chk = answered_records(model, iid, attempt, text, rel)
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_bytes(raw)
            recs.append(dict(event="started", model=model, id=iid, doc=doc, reply_no=int(r[1:]), attempt=attempt))
            recs.append(res)
            recs.append(chk)
        with open(R.log_path(d, model), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps({"event": "run_start", "model": model, "phase": "pilot"}) + "\n")
            for x in recs:
                fh.write(json.dumps(x, ensure_ascii=False) + "\n")
            fh.write(json.dumps({"event": "run_end", "model": model, "phase": "pilot"}) + "\n")
    return d


def edit_log(d, model, fn):
    p = R.log_path(d, model)
    recs = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    recs = fn(recs)
    p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in recs), encoding="utf-8", newline="\n")


def go(d, *extra, real_dir=None):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = PR.run(list(extra), round_dir=d, log_pins=None, real_dir=real_dir if real_dir is not None else HERE)
    return code, buf.getvalue()


def nothing_written(d):
    return not (d / "parsed").exists() and not (d / "judge_inputs").exists()


def tree_bytes(d):
    out = {}
    for sub in ("parsed", "judge_inputs"):
        for p in sorted((d / sub).rglob("*")):
            if p.is_file():
                out[p.relative_to(d).as_posix()] = p.read_bytes()
    return out


def read_csv(p):
    return list(csv.DictReader(open(p, encoding="utf-8", newline="")))


def jl(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


# ================================================================ cases
if TMP.exists():
    shutil.rmtree(TMP)
TMP.mkdir(parents=True)
LITE = "google/gemini-3.5-flash-lite"
NANO = "mistral-5-nano"
GEM = "google/gemini-3.8-flash"
ID_NONE, ID_BAD, ID_LOOK = ORDERS[LITE][0], ORDERS[NANO][0], ORDERS[GEM][0]

try:
    # ---- 1. happy path
    d = build_fake("happy", kinds={(LITE, ID_NONE): "none", (NANO, ID_BAD): "badquote", (GEM, ID_LOOK): "needs_look"})
    code, out = go(d)
    check("happy: exit 0", code == 0, out[-800:])
    parsed = jl(d / "parsed" / "parsed_round.jsonl") if code == 0 else []
    table = read_csv(d / "parsed" / "reply_table.csv") if code == 0 else []
    key = read_csv(d / "parsed" / "code_key_round.csv") if code == 0 else []
    ji = jl(d / "judge_inputs" / "judge_inputs_round.jsonl") if code == 0 else []
    left = read_csv(d / "parsed" / "left_out.csv") if code == 0 else []
    check("happy: 480 parsed records", len(parsed) == 480, len(parsed))
    check("happy: 120 per model", all(sum(1 for p in parsed if p["model"] == m) == 120 for m in R.ORDER))
    ids = [(p["model"], p["doc"], p["replica"]) for p in parsed]
    check("happy: each id once", len(set(ids)) == 480)
    check("happy: parsed record layout = to_parsed_record keys in order",
          bool(parsed) and list(parsed[0].keys()) == ["call_id", "doc", "model", "replica", "parse_status", "scores", "total",
                                                       "stated_total", "total_differs", "n_problems", "problems"])
    codes = [k["code"] for k in key]
    check("happy: 480 distinct codes, all P-XXXX", len(set(codes)) == 480 and all(re.fullmatch(r"P-[2-9A-HJKMNP-Z]{4}", c) for c in codes))
    check("happy: no code clashes with R-/H2-/SP- prefixes", not any(c.startswith(("R-", "H2-", "SP-")) for c in codes))
    # Qwen 429 ids used try2
    qk = {k["call_id"]: k for k in key}
    check("happy: the 11 Qwen 429 ids use attempt 2", all(qk[f"{QWEN}|{i}"]["attempt"] == "2" for i in QWEN_429))
    check("happy: other Qwen ids use attempt 1", all(qk[f"{QWEN}|{i}"]["attempt"] == "1" for i in ORDERS[QWEN][11:]))
    # judge inputs blind
    check("happy: 479 judge inputs (needs-a-look reply left out)", len(ji) == 479, len(ji))
    check("happy: judge input keys exactly", bool(ji) and all(set(x) == {"judge_order", "code", "doc", "n_problems", "problems", "user_sha256"} for x in ji))
    blob = (d / "judge_inputs" / "judge_inputs_round.jsonl").read_text(encoding="utf-8")
    check("happy: no model id / model name / call id in judge inputs",
          not any(w in blob.lower() for w in ["qwen", "mistral", "gemini", "nano", "flash", "alibaba", "|r1", "|r2"]))
    hits = [(x["code"], f) for x in ji for f in score_fields(x)]
    check("happy: no score names as field names in judge inputs (any level)", bool(ji) and not hits, hits[:5])
    # proof that the check above still fails when a score field is added, at each level, for every score name
    missed = []
    for name in SCORE_NAMES if ji else ():
        for where, bad in (("top level", {**ji[0], name: 3}),
                           ("in a nested object", {**ji[0], "extra": {"deeper": {name: 3}}}),
                           ("in an object inside the problems list", {**ji[0], "problems": ji[0]["problems"] + [{name: 3}]})):
            if score_fields(json.loads(json.dumps(bad))) != [name]:
                missed.append((name, where))
    check("score-name check: an added score field is caught (12 names x 3 levels)",
          bool(ji) and len(SCORE_NAMES) == 12 and not missed, missed)
    worded = [x for x in ji if any("competition" in t for t in x["problems"])]
    check("score-name check: the word 'competition' in quoted text alone is not a hit",
          bool(worded) and not any(score_fields(x) for x in worded), len(worded))
    check("happy: judge_order is 1..479", sorted(x["judge_order"] for x in ji) == list(range(1, 480)))
    check("happy: judge order is not in model blocks (first 20 come from >= 3 models)",
          len({next(k["model"] for k in key if k["code"] == x["code"]) for x in ji[:20]}) >= 3)
    by_code = {k["code"]: k for k in key}
    pmap = {p["call_id"]: p for p in parsed}
    ok_sha = True
    for x in ji:
        k = by_code[x["code"]]
        rep = pmap[k["call_id"]]
        rep2 = {"status": "ok", "problems": x["problems"], "n_problems": x["n_problems"]}
        ok_sha &= sha_b(J.user_message(T.flaws_for(x["doc"]), rep2).encode("utf-8")) == x["user_sha256"]
        ok_sha &= x["problems"] == rep["problems"] and x["doc"] == rep["doc"]
    check("happy: user_sha256 = sha of judge_input_v3.user_message; problems equal parsed", ok_sha)
    # left out
    lk = by_code
    check("happy: left_out lists the needs-a-look reply only",
          len(left) == 1 and lk[left[0]["code"]]["call_id"] == f"{GEM}|{ID_LOOK}" and "needs a look" in left[0]["reason"])
    check("happy: left_out has no model column", bool(left) and "model" not in left[0] and "call_id" not in left[0])
    # table columns
    trow = {t["call_id"]: t for t in table}
    t_none, t_bad, t_ok = trow.get(f"{LITE}|{ID_NONE}", {}), trow.get(f"{NANO}|{ID_BAD}", {}), trow.get(f"{QWEN}|{ORDERS[QWEN][20]}", {})
    check("table: 0 problems -> all_quotes_found n/a, exact share n/a",
          t_none.get("n_problems") == "0" and t_none.get("all_quotes_found") == "n/a" and t_none.get("exact_copy_share") == "n/a", t_none)
    check("table: 1 of 2 not found -> FALSE, exact 1, share 0.500",
          t_bad.get("all_quotes_found") == "FALSE" and t_bad.get("copied_exact_n") == "1" and t_bad.get("copied_total") == "2"
          and t_bad.get("exact_copy_share") == "0.500", t_bad)
    check("table: normal reply -> TRUE, 3/3, share 1.000, total 15",
          t_ok.get("all_quotes_found") == "TRUE" and t_ok.get("copied_exact_n") == "3" and t_ok.get("exact_copy_share") == "1.000"
          and t_ok.get("total") == "15" and t_ok.get("n_problems") == "3", t_ok)
    check("table: needs-a-look reply marked left_out and its total empty",
          trow.get(f"{GEM}|{ID_LOOK}", {}).get("judge_input") == "left_out" and trow.get(f"{GEM}|{ID_LOOK}", {}).get("total") == "")
    check("table: 480 rows with code column", len(table) == 480 and all(t["code"] in by_code for t in table))
    # no error-body text anywhere
    allout = b"".join(tree_bytes(d).values())
    check("happy: fake OpenRouter user id from the 429 bodies is in no output", FAKE_USER_ID.encode() not in allout)
    check("happy: hashes.csv lists every output file",
          code == 0 and {r["file"] for r in read_csv(d / "parsed" / "hashes.csv")} >= {"parsed/parsed_round.jsonl", "parsed/reply_table.csv",
            "parsed/code_key_round.csv", "parsed/left_out.csv", "judge_inputs/judge_inputs_round.jsonl", "parsed/report.txt"})
    check("happy: screen shows 480 and 120 per model", "480" in out and out.count("120") >= 4)

    # ---- 1b. per-model summary: every number, worked out by hand
    # replies per kind (120 per model)   sum_mixed  sum_none  sum_look  sum_exact   refused try1
    PLAN = {QWEN: (20, 7, 2, 91, 11), NANO: (31, 4, 5, 80, 3), GEM: (12, 9, 1, 98, 0), LITE: (44, 13, 3, 60, 6)}
    # per reply: sum_mixed 5 problems, 1 exact, 2 loose, 2 no separator; sum_look and sum_exact 3 problems, 3 exact, 3 loose.
    #   copied_total = 5*mixed + 3*(look+exact)   Qwen 100+279=379  Nano 155+255=410  Gemini 60+297=357  Lite 220+189=409
    #   exact        = 1*mixed + 3*(look+exact)   Qwen  20+279=299  Nano  31+255=286  Gemini 12+297=309  Lite  44+189=233
    #   loose        = 2*mixed + 3*(look+exact)   Qwen  40+279=319  Nano  62+255=317  Gemini 24+297=321  Lite  88+189=277
    #   no separator = 2*mixed                    Qwen 40           Nano 62           Gemini 24          Lite 88
    #   all quotes found: TRUE = look+exact, FALSE = mixed, n/a = none.  parse ok = 120 - look.  try1 = 120 - refused.
    WANT = [
        f"{QWEN}: 120 replies (answered attempt used: try1 109, try2 11) | refused attempts skipped 11 | parse ok 118 | "
        "left out 2 | copied exact 299/379 | all quotes found TRUE 93 FALSE 20 n/a 7",
        f"{NANO}: 120 replies (answered attempt used: try1 117, try2 3) | refused attempts skipped 3 | parse ok 115 | "
        "left out 5 | copied exact 286/410 | all quotes found TRUE 85 FALSE 31 n/a 4",
        f"{GEM}: 120 replies (answered attempt used: try1 120) | refused attempts skipped 0 | parse ok 119 | "
        "left out 1 | copied exact 309/357 | all quotes found TRUE 99 FALSE 12 n/a 9",
        f"{LITE}: 120 replies (answered attempt used: try1 114, try2 6) | refused attempts skipped 6 | parse ok 117 | "
        "left out 3 | copied exact 233/409 | all quotes found TRUE 63 FALSE 44 n/a 13",
        "total: 480 replies = 4 x 120, each id once: YES | judge inputs 469 | left out 11"]
    COLSUMS = {QWEN: (379, 299, 319, 40), NANO: (410, 286, 317, 62), GEM: (357, 309, 321, 24), LITE: (409, 233, 277, 88)}
    skinds = {}
    for m, (mixed, none, look, exact, _) in PLAN.items():
        names = ["sum_mixed"] * mixed + ["sum_none"] * none + ["sum_look"] * look + ["sum_exact"] * exact
        skinds.update({(m, iid): k for iid, k in zip(ORDERS[m], names, strict=True)})
    ds = build_fake("summary", kinds=skinds, refused={m: v[4] for m, v in PLAN.items()})
    cs, os_ = go(ds)
    check("summary: exit 0", cs == 0, os_[-800:])
    shown = [ln[len("[parse_round] "):] for ln in os_.splitlines() if ln.startswith("[parse_round] ")]
    for w in WANT:
        name = w.split(":")[0]
        got = [ln for ln in shown if ln.startswith(name + ": ")]
        check(f"summary: every number on the screen line of '{name}' = hand value", got == [w], got)
    rtxt = (ds / "parsed" / "report.txt").read_text(encoding="utf-8").splitlines() if cs == 0 else []
    check("summary: the same five lines stand in report.txt", [ln for ln in rtxt if ln in WANT] == WANT)
    stab = read_csv(ds / "parsed" / "reply_table.csv") if cs == 0 else []
    for m, want in COLSUMS.items():
        num = {}
        for c in ("replica", "attempt", "total", *P.SCORE_KEYS, "n_problems", "copied_total", "copied_exact_n",
                  "copied_loose_n", "no_separator_n"):
            num[c] = sum(int(t[c]) for t in stab if t["model"] == m and t[c] != "")
        got = tuple(num[c] for c in ("copied_total", "copied_exact_n", "copied_loose_n", "no_separator_n"))
        check(f"summary: {m}: copied_total / exact / loose / no separator column sums = hand values", got == want, got)
        # n_problems is left out here: it is always equal to copied_total (one copy check per problem)
        rest = [v for c, v in num.items() if c != "n_problems"]
        check(f"summary: {m}: all number columns have different sums (a wrong column cannot pass)",
              len(set(rest)) == len(rest), num)

    # ---- 2. same input twice -> byte-identical outputs
    d2 = build_fake("repeat", kinds={(LITE, ID_NONE): "none", (NANO, ID_BAD): "badquote", (GEM, ID_LOOK): "needs_look"})
    code2, _ = go(d2)
    check("repeat: second fake run gives byte-identical outputs", code2 == 0 and tree_bytes(d2) == tree_bytes(d))

    # ---- 3. output folder exists -> refused, nothing changed
    before = tree_bytes(d)
    code3, out3 = go(d)
    check("exists: refused (exit 2) when parsed/ exists", code3 == 2 and "REFUSED" in out3)
    check("exists: existing outputs unchanged", tree_bytes(d) == before)

    # ---- STOP cases: nothing written
    def stop_case(name, mutate, expect):
        dd = build_fake(name)
        mutate(dd)
        c, o = go(dd)
        check(f"{name}: STOP (exit 2)", c == 2, o[-400:])
        check(f"{name}: message mentions '{expect}'", expect in o, o[-400:])
        check(f"{name}: nothing written", nothing_written(dd))

    victim = ORDERS[NANO][5]
    stop_case("missing_id", lambda dd: edit_log(dd, NANO, lambda rs: [r for r in rs if r.get("id") != victim]), "missing")
    stop_case("two_answered", lambda dd: edit_log(dd, NANO, lambda rs: rs + [dict(r, attempt=2) for r in rs
                                                  if r.get("id") == victim and r["event"] in ("started", "result", "checks")]),
              "answered attempts")
    stop_case("started_no_result", lambda dd: edit_log(dd, NANO, lambda rs: rs + [dict(event="started", model=NANO, id=victim,
              doc=victim.split("|")[0], reply_no=int(victim.split("|r")[1]), attempt=2)]), "no result")

    def bad_raw(dd):
        p = dd / R.raw_rel(NANO, victim, 1)
        p.write_bytes(p.read_bytes().replace(b"clashes", b"Clashes"))
    stop_case("raw_hash", bad_raw, "raw sha256")

    def bad_parse(dd):
        def f(rs):
            for r in rs:
                if r.get("id") == victim and r["event"] == "checks":
                    r["parse"]["n_problems"] = 99
            return rs
        edit_log(dd, NANO, f)
    stop_case("parse_differs", bad_parse, "parse differs")

    def bad_copy(dd):
        def f(rs):
            for r in rs:
                if r.get("id") == victim and r["event"] == "checks":
                    r["items"]["copied"][0]["found"] = False
            return rs
        edit_log(dd, NANO, f)
    stop_case("copy_differs", bad_copy, "copy check differs")

    def bad_reply(dd):
        def f(rs):
            for r in rs:
                if r.get("id") == victim and r["event"] == "result":
                    r["reply"] = r["reply"] + " "
            return rs
        edit_log(dd, NANO, f)
    stop_case("reply_differs", bad_reply, "reply text differs")
    stop_case("extra_raw", lambda dd: (dd / "raw" / T.safe(NANO) / "DOC-99_r1_try1.json").write_bytes(b"{}"), "raw files")
    stop_case("extra_id", lambda dd: edit_log(dd, NANO, lambda rs: rs + [dict(event="started", model=NANO, id="DOC-99|r1",
              doc="DOC-99", reply_no=1, attempt=1)]), "not in run_order")
    stop_case("lock", lambda dd: (dd / "round.lock").write_text("x"), "round.lock")
    stop_case("alarm", lambda dd: (dd / "ALARM_STOP.json").write_text("{}"), "ALARM_STOP.json")
    stop_case("no_log", lambda dd: R.log_path(dd, LITE).unlink(), "log missing")
    stop_case("bad_log_line", lambda dd: open(R.log_path(dd, LITE), "a", encoding="utf-8").write("{not json\n"), "unreadable line")
    stop_case("order_changed", lambda dd: (dd / "run_order.json").write_text(
        (dd / "run_order.json").read_text(encoding="utf-8").replace("DOC-01|r1", "DOC-01|r9"), encoding="utf-8"), "run_order.json")

    def bad_status(dd):
        def f(rs):
            for r in rs:
                if r.get("id") == victim and r["event"] == "result":
                    r["category"] = "cut_off"
            return rs
        edit_log(dd, NANO, f)
    stop_case("not_answered", bad_status, "answered attempts")

    # ---- leak: whole-word hit -> STOP and show
    dl = build_fake("leak", kinds={(NANO, victim): "leak"})
    cl, ol = go(dl)
    check("leak: STOP (exit 2) on a whole-word model name", cl == 2, ol[-400:])
    check("leak: shows the word and the code", "LEAK" in ol and "gemini" in ol.lower() and re.search(r"P-[2-9A-HJKMNP-Z]{4}", ol))
    check("leak: nothing written", nothing_written(dl))
    check("leak: whole-word rule: 'flashlight', 'Nanotech', 'elite' are not hits",
          not PR.leak_hits("A flashlight from Nanotech for the elite market.") and PR.leak_hits("the Flash model")
          and PR.leak_hits("qwen/qwen4-35b-a3b") and PR.leak_hits("NANO") and not PR.leak_hits("geminid"))

    # ---- real-folder guard: without --i-approve refused before reading anything
    dg = build_fake("guard")
    cg, og = go(dg, real_dir=dg)
    check("guard: real folder without --i-approve refused", cg == 2 and "--i-approve" in og)
    check("guard: nothing written", nothing_written(dg))
    cg2, og2 = go(dg, "--i-approve", real_dir=dg)
    check("guard: with --i-approve it runs (fake folder standing in for the real one)", cg2 == 0, og2[-300:])

    # ---- log pins
    dp = build_fake("pins")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cp = PR.run([], round_dir=dp, log_pins={"logs/mistral-5-nano.jsonl": "0" * 64}, real_dir=HERE)
    check("pins: log hash differs -> STOP, nothing written", cp == 2 and "hash differs" in buf.getvalue() and nothing_written(dp))

    # ---- module pins
    check("module: run_round_rev1.py pinned hash is the CHANGES.md value",
          PR.RUNNER_SHA == "5761c5a945ca36b2c574a7d34a54990cbe75eca2746a4f7694c64ef2ed961cc8")
    check("module: real log pins = final hashes in CHANGES.md",
          PR.REAL_LOG_PINS == {"logs/qwen_qwen4-35b-a3b.jsonl": "ed9f93b196c208284e2997d8e23af48656472496456583fce0df3a8114b25f7e",
                               "logs/mistral-5-nano.jsonl": "9cf1f38b9657d327582e73f3b68807f4c54020136a4c22fffaef505124caf9e9",
                               "logs/google_gemini-3.8-flash.jsonl": "3bdfeb4f47636584f63ac269045af7c45fd5a192bf8bd9b1c6abcbc8dfa7e541",
                               "logs/google_gemini-3.5-flash-lite.jsonl": "c0e034360b8b93a1898ca0cf1b449ebbb329b316e3c7c63082cbc18305bebc49"})
except Exception:  # noqa: BLE001 - a crash is a FAIL, but the before/after check below must still run
    traceback.print_exc(file=sys.stdout)
    check("no crash in the cases", False)
finally:
    shutil.rmtree(TMP, ignore_errors=True)

AFTER = real_snapshot()
_dig = [sha_b(json.dumps(s, sort_keys=True).encode("utf-8")) for s in (BEFORE, AFTER)]
print(f"[before/after] real files hashed: {len(BEFORE) - 2} before, {len(AFTER) - 2} after")
print(f"[before/after] digest before {_dig[0]}\n[before/after] digest after  {_dig[1]}")
check("real files: every real input, log, raw file and prompt_v3 file unchanged", AFTER == BEFORE,
      [k for k in set(BEFORE) | set(AFTER) if BEFORE.get(k) != AFTER.get(k)][:5])
_docs = [{k for k in s if k.endswith("/document.txt")} for s in (BEFORE, AFTER)]
_want = {(Path(T.B.FLAWED) / x / "document.txt").resolve().relative_to(ROOT).as_posix() for x in R.DOCS}
check("real files: the 24 documents parse_round.py reads are in the before/after check",
      len(_want) == 24 and _docs[0] == _docs[1] == _want, [len(x) for x in _docs])
check("real files: no real parsed/ or judge_inputs/ folder made",
      not AFTER["real parsed/ exists"] and not AFTER["real judge_inputs/ exists"])
check("temp folder removed", not TMP.exists())

n_ok = sum(ok for _, ok in RESULTS)
print(f"\n{n_ok}/{len(RESULTS)} passed")
sys.exit(0 if n_ok == len(RESULTS) else 1)
