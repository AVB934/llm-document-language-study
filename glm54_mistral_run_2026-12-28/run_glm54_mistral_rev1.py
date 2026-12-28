"""run_glm54_mistral_rev1.py (2026-12-28, PILOT): GLM 5.4 through Mistral, strict JSON format OFF: 24 English documents x 5 replies = 120 calls.
Run from this folder with  python -I -B -X utf8 run_glm54_mistral_rev1.py ...
  --dry-run                                     no key, no network, writes nothing: request, worst case, what is left to send
  --run --i-approve [--max-calls K]             send the calls never sent before (the same command carries on after a stop)
  --run --i-approve --retry-refused             send again only calls refused before any answer (limits below)
  --report                                      read only: progress, cost, every unusable reply, every warning. No scores.

SAME REQUEST as the passed 6-call test (built by that file's function, hash-pinned), with the output limit at 32,000. Test replies are
not used. States, log, raw files, lock and reading of a reply come from run_round_rev1.py (hash-pinned), the script of the other paid
study models. Problems are counted with parse_reply_v3b.py (hash-pinned, the new split). No reply is ever repaired.

REV1 (the only change from run_glm54_mistral.py, which is kept and must not be used): how a call WITHOUT an answer counts, see COST.

MONEY  Before every call: spent + worst case of this call <= $8. Mistral reports no cost and no balance: the cost is worked out from the
  tokens at $1.40 / $4.40 per million.
COST OF A CALL WITHOUT AN ANSWER  Anything that may have reached the model counts at its full worst case:
  * no reply in our waiting time, connection lost, killed: worst case, never sent again
  * a timeout reported by the server (HTTP 408, 504): worst case, never sent again
  * another server error (HTTP 500 and above): worst case for every attempt; may be sent again once (--retry-refused)
  * HTTP 200 with an error or an unreadable body, or a redirect: worst case, never sent again
  * turned away before the model started (HTTP 429 and the other 400s): $0
NEVER TWICE  A "started" record is on disk before each send. An answered call is never sent again, usable or not. A call that was sent
  but has no recorded answer (see COST) is "unclear": never sent again; if its raw file is complete, the answer is read from it.
  Only a call refused before any answer (HTTP 400 or above) may be sent again, with --retry-refused: 3 times if every refusal was
  "too many requests" (429), else once.
USABLE  Finished normally below the limit, one valid JSON object with all five scores, and a numbered problem list with real text or
  "None": the reply reader's status must be "ok" and rule A of the tests must hold.
UNUSABLE  Kept, counted, never sent again; the run goes on. Limits of the other paid study models: it stops at 2 cut-off replies in total,
  3 empty replies in a row, or 5 replies in a row that are not JSON. How they count in the results: PLAN_glm54_mistral_2026-12-28.md.
STOPS AT ONCE  Another model, or missing token counts: ALARM_STOP.json is written and every later run is refused until the user decides.
  Also: request format refused, key refused (401/402/403), 3 calls in a row or 10 in total without an answer, 20 times 429 in total.
Writes only here: logs/, raw/, requests/ (each request once, without the key), ALARM_STOP.json, round.lock. No judge call in this file.
"""
import argparse, hashlib, importlib.util, json, os, sys, time, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ENV_FILE = ROOT / ".env"
FILES = {"runner": ("paid_round_2026-12-22/run_round_rev1.py", "5761c5a945ca36b2c574a7d34a54990cbe75eca2746a4f7694c64ef2ed961cc8"),
         "test": ("glm54_format_check_2026-12-28/mistral_noformat_test.py", "6666a434500eb32e90402cc4ba6d301fdd3a1fcdde449fdbda0e44432baf2ffa"),
         "split": ("count_fix_2026-12-27/parse_reply_v3b.py", "4f2e1183973c3beded22f0b29253337e828e1fa6aa6f973ed4172b11f954fa6f")}


def _load(name):
    rel, h = FILES[name]
    if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != h:
        raise SystemExit(f"STOP: {rel} hash differs from the pinned value; nothing imported")
    s = importlib.util.spec_from_file_location("glm54_mistral_" + name, ROOT / rel)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


R, X, V = _load("runner"), _load("test"), _load("split")
T, M = R.T, R.M
MODEL, LIMIT, SEED, CAP = X.MODEL, 32000, 20261228, 8.0
STOP = dict(no_answer_errors_in_a_row=3, no_answer_errors_total=10, cut_off_total=2, empty_in_a_row=3, unreadable_json_in_a_row=5,
            rate_limited_total=20)                                     # as round_config_rev1.json
RESEND = dict(re_sends=dict(after_429=3, after_other_refusal=1))       # as round_config_rev1.json
# in memory only: this one model, the 32,000 limit, the new split
X.MAX_TOKENS = X.G.MAX_TOKENS = LIMIT
R.ORDER = T.ORDER = (MODEL,)
T.MODELS = {MODEL: dict(route="mistral", key_name=X.KEY_NAME, price_in=X.PRICE_IN, price_out=X.PRICE_OUT)}
T.SETTINGS = {MODEL: dict(max_tokens=LIMIT)}
T.TIMEOUT = X.T.TIMEOUT
R.P = T.P = V
TIMEOUTS = (408, 504)
ORDERS = R.make_order(SEED)["orders"]
IDS = ORDERS[MODEL]


def prechecks(model, out_dir, pins, say, allowlist=None):
    bad = T.check_pins(pins)
    if bad:
        say(f"REFUSED: input file changed or missing: {', '.join(bad)}. Nothing sent."); return 2
    prompts = {d: T.build_prompt(d) for d in R.DOCS}
    bad = [d for d in R.DOCS if hashlib.sha256(prompts[d].encode("utf-8")).hexdigest() != R.PROMPT_SHA[d]]
    if bad or len(IDS) != 120 or len(set(IDS)) != 120:
        say(f"REFUSED: built prompt differs for {', '.join(bad) or 'none, but the call list is wrong'}. Nothing sent."); return 2
    return dict(phase="pilot"), None, ORDERS, prompts


def usable(res, parse):
    return res["category"] == "answered" and not res.get("alarm") and bool(parse) and parse["status"] == "ok" and res.get("rule_A") is True


def settle(res, w):
    """REV1: the cost and state of a call without an answer. "no_response" and "bad_body" = unclear: worst case, never sent again."""
    st, out = res.get("http_status"), res["outcome"]
    if out == "http_error" and (st in TIMEOUTS or st < 400):
        res["outcome"] = "no_response"
    elif out == "api_error":
        res["outcome"] = "bad_body"
    if res["outcome"] in R.UNKNOWN_COST or (out == "http_error" and st >= 500):
        res.update(cost_usd=w, cost_source="worst case (no answer)")
    err = str(res.get("error")).lower()
    res["timeout"] = st in TIMEOUTS or (out == "no_response" and ("timed out" in err or "timeouterror" in err))


def alarm_reason(res):
    if res["category"] == "pin_mismatch":
        return f"another model answered: {res.get('model_returned')}"
    if res["outcome"] == "ok" and res.get("cost_source") != "computed":
        return "the token counts are missing, so the cost is not known"
    return None


def read_reply(iid, a, status, raw, err, secs, w, scrub, extra, recovered=False):
    """(result record, checks record or None) with rule A and the alarm reason added."""
    res, checks = R.build_result(MODEL, iid, a, status, raw, err, secs, w, scrub, recovered=recovered)
    settle(res, w)
    res.update(extra, alarm=alarm_reason(res))
    if res["outcome"] in ("ok", "pin_mismatch"):
        e = X.G.evaluate(res.get("reply") or "", res.get("finish_reason"), res.get("completion_tokens"))
        res.update(rule_A=e["A"], rule_A_why=e["A_why"], rule_B=e["B"])
    return res, checks


def session(model, out_dir, env_file, opener, sleeper, max_calls, retry, pre):
    prompts, say0, cnt = pre[3], M.sayer(M.KeyScrub([])), R.counts(out_dir, MODEL)
    for k, name, words in (("no_answer_errors", "no_answer_errors_total", "calls without an answer"), ("cut_offs", "cut_off_total", "cut-off replies"),
                           ("rate_limited", "rate_limited_total", "times 'too many requests'")):
        if cnt[k] >= STOP[name]:
            say0(f"REFUSED: already {cnt[k]} {words} (limit {STOP[name]} in total). Your decision is needed. Nothing sent."); return 2
    key = T.load_key(X.KEY_NAME, env_file)
    if not key:
        say0(f"STOP: {X.KEY_NAME} not found. Nothing sent."); return 1
    scrub = M.KeyScrub([key]); say = M.sayer(scrub)
    log = lambda **rec: R.append_synced(R.log_path(out_dir, MODEL), dict(t=M.now(), model=MODEL, phase="pilot", **rec), scrub)
    states = lambda: R.full_states(out_dir, MODEL, ORDERS)
    spent = lambda: R.model_spent(out_dir, MODEL)
    log(event="run_start", label="PILOT: GLM 5.4 through Mistral, strict format off, 24 documents x 5 replies. NOT main-study data.",
        script_sha256=R._sha(__file__), files=FILES, max_calls=max_calls, retry_refused=retry, cap_usd=CAP, spent_before_usd=spent())

    def alarm(iid, reason):
        (out_dir / R.ALARM).write_text(json.dumps(scrub.obj(dict(t=M.now(), id=iid, reason=reason)), ensure_ascii=False) + "\n", encoding="utf-8")
        log(event="stop", rule="alarm", id=iid, reason=reason)
        say(f"ALARM, STOP after {iid}: {reason}. ALARM_STOP.json written; every later run is refused until you decide.")

    for iid, s in states().items():                                    # sent, no result, raw file there: read it, send nothing
        for a in s["open_attempts"]:
            rel = R.raw_rel(MODEL, iid, a)
            if not (out_dir / rel).is_file():
                continue
            raw = (out_dir / rel).read_bytes()
            res, checks = read_reply(iid, a, None, raw, None, None, T.worst_case(MODEL, prompts[iid[:6]]), scrub,
                                     dict(raw_file=rel, raw_sha256=hashlib.sha256(raw).hexdigest()), recovered=True)
            if res["outcome"] not in ("ok", "pin_mismatch"):
                say(f"{iid}: its raw file holds no complete answer; stays unclear"); continue
            log(**res)
            if checks:
                log(**checks)
            say(f"{iid}: result read from its raw file (nothing sent)")
            if res["alarm"]:
                alarm(iid, res["alarm"]); return 1
    if R.counts(out_dir, MODEL)["cut_offs"] >= STOP["cut_off_total"]:
        say("STOP: 2 cut-off replies in total. Nothing sent."); return 1

    st = states()
    todo = [i for i in IDS if (R.resend_allowed(st[i], RESEND) if retry else st[i]["state"] == "new")]
    sent, stop, row = 0, None, dict(no_answer_error=0, empty=0, unreadable_json=0)
    for iid in todo:
        if max_calls is not None and sent >= max_calls:
            say(f"--max-calls {max_calls} reached"); break
        doc, prompt = iid[:6], prompts[iid[:6]]
        w, sp = T.worst_case(MODEL, prompt), spent()
        data = json.dumps(X.build_body(prompt), ensure_ascii=False).encode("utf-8")
        rf = out_dir / "requests" / f"{doc}.json"
        if sp + w > CAP:
            stop = f"spending cap: spent ${sp:.4f} + worst case ${w:.4f} would pass ${CAP:g}"
        elif rf.is_file() and rf.read_bytes() != data:
            stop = "the request differs from the saved one"
        if stop:
            log(event="stop", rule="before_call", id=iid, reason=stop); say(f"STOP before {iid}: {stop}. Not sent."); break
        if not rf.is_file():
            rf.parent.mkdir(parents=True, exist_ok=True); rf.write_bytes(data)
        a = st[iid]["attempts"] + 1
        if retry:
            log(event="rerun_allowed", id=iid, note="refused before any answer; sent again")
        log(event="started", id=iid, doc=doc, reply_no=int(iid[-1]), attempt=a, order_pos=IDS.index(iid) + 1, url=X.URL, worst_case_usd=w,
            max_tokens=LIMIT, strict_format="off", prompt_sha256=R.PROMPT_SHA[doc], request_sha256=hashlib.sha256(data).hexdigest(), timeout_s=T.TIMEOUT)
        t0 = time.monotonic()
        status, raw, err = T.send(opener, urllib.request.Request(X.URL, data=data, method="POST", headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json"}), T.TIMEOUT)
        secs = round(time.monotonic() - t0, 1); sent += 1
        extra = {}
        if raw is not None:
            rel = R.raw_rel(MODEL, iid, a); rp = out_dir / rel; rp.parent.mkdir(parents=True, exist_ok=True)
            txt = raw.decode("utf-8", "replace"); clean = scrub.text(txt); keep = raw if clean == txt else clean.encode("utf-8")
            with open(rp, "xb") as fh:                                 # never overwrites
                fh.write(keep); fh.flush(); os.fsync(fh.fileno())
            extra = dict(raw_file=rel, raw_sha256=hashlib.sha256(keep).hexdigest(), raw_scrubbed=clean != txt)
        res, checks = read_reply(iid, a, status, raw, err, secs, w, scrub, extra)
        log(**res)
        if checks:
            log(**checks)
        p, cat = checks["parse"] if checks else {}, res["category"]
        say(f"{sent}. {iid}: " + ("usable" if usable(res, p) else f"NOT USABLE ({cat})" if res["outcome"] == "ok" else f"{cat}, HTTP {status}")
            + (f" | problems {p['n_problems']}" if p else "") + f" | {secs} s | ${res['cost_usd']:.4f} | total ${spent():.4f}"
            + "".join(f"\n     WARNING: {x}" for x in p.get("warnings", [])))
        for k in row:
            row[k] = row[k] + 1 if cat == k else 0
        cnt = R.counts(out_dir, MODEL)
        if res["alarm"]:
            alarm(iid, res["alarm"]); stop = "alarm"; break
        stop = ("the request format was refused" if cat == "schema_refused" else "the key was refused" if cat == "auth" else
                "3 calls in a row without an answer" if row["no_answer_error"] >= STOP["no_answer_errors_in_a_row"] else
                "10 calls without an answer in total" if cnt["no_answer_errors"] >= STOP["no_answer_errors_total"] else
                "20 times 'too many requests' in total" if cnt["rate_limited"] >= STOP["rate_limited_total"] else
                "2 cut-off replies in total" if cnt["cut_offs"] >= STOP["cut_off_total"] else
                "3 empty replies in a row" if row["empty"] >= STOP["empty_in_a_row"] else
                "5 replies in a row that are not JSON" if row["unreadable_json"] >= STOP["unreadable_json_in_a_row"] else None)
        if stop:
            log(event="stop", rule="after_call", id=iid, reason=stop, counts=cnt); say(f"STOP after {iid}: {stop}"); break
    log(event="run_end", calls_sent=sent, stop=stop, spent_usd=spent())
    report(out_dir)
    return 1 if stop else 0


R.prechecks, R._session = prechecks, session                          # R.run_model keeps its lock and its ALARM_STOP.json refusal


def report(out_dir):
    say = M.sayer(M.KeyScrub([]))
    recs = M.read_log(R.log_path(out_dir, MODEL)); st = R.full_states(out_dir, MODEL, ORDERS)
    n = {k: sum(s["state"] == k for s in st.values()) for k in ("done", "new", "rejected", "unclear")}
    res = [r for r in recs if r.get("event") == "result" and r.get("outcome") in ("ok", "pin_mismatch")]
    chk = {(r["id"], r["attempt"]): r["parse"] for r in recs if r.get("event") == "checks"}
    par = lambda r: chk.get((r["id"], r["attempt"]), {})
    good = [r for r in res if usable(r, par(r))]
    say(f"\nGLM 5.4 through Mistral, strict format off | answered {n['done']} of 120 | never sent {n['new']} | refused {n['rejected']} | unclear {n['unclear']}")
    say(f"Usable: {len(good)} | not usable: {len(res) - len(good)} | problems counted (new split): {sum(par(r)['n_problems'] for r in good)}")
    for r in res:
        if r not in good:
            why = [r["alarm"]] if r.get("alarm") else list(dict.fromkeys(r.get("rule_A_why", []) + par(r).get("issues", [])))
            say(f"  NOT USABLE {r['id']}: {r['category']} | finish {r.get('finish_reason')} | {r.get('completion_tokens')} tokens | " + "; ".join(why))
    warn = [(r["id"], w) for r in res for w in par(r).get("warnings", [])]
    split = [(r["id"], x) for r in res for x in par(r).get("notes", []) if x.startswith("numbered problems on one line")]
    for title, items in (("Warnings", warn), ("Lists on one line, split by the new counting", split)):
        say(f"{title}: {len(items)}")
        for i, x in items:
            say(f"  {i}: {x}")
    last = {r["id"]: r for r in recs if r.get("event") == "result"}
    timeouts = [i for i, s in st.items() if s["state"] == "unclear" and last.get(i, {}).get("timeout")]
    say(f"Without an answer, treated like unusable replies: {n['unclear']} | of them timeouts: {len(timeouts)}")
    for i, s in st.items():
        if s["state"] in ("rejected", "unclear"):
            r = last.get(i, {})
            say(f"  {'REFUSED' if s['state'] == 'rejected' else 'TIMEOUT' if i in timeouts else 'NO ANSWER'} {i}: {s['attempts']} attempt(s) | HTTP {r.get('http_status')} | "
                f"counted ${s['spend']:.4f}" + (f" | may be sent again: {'yes' if R.resend_allowed(s, RESEND) else 'no'}" if s["state"] == "rejected" else ""))
    say(f"Spent, worked out from tokens (calls without an answer as in COST): ${R.model_spent(out_dir, MODEL):.4f} of ${CAP:g}")
    if res:
        mean = sum(r["cost_usd"] for r in res) / len(res); secs = [r["seconds"] for r in res if r.get("seconds")]
        say(f"Mean ${mean:.4f} a reply; 120 replies at this mean: ${mean * 120:.2f}" + (f" | mean {sum(secs) / len(secs):.0f} s a reply" if secs else "")
            + f" | most output tokens in one reply: {max(r.get('completion_tokens') or 0 for r in res)} of {LIMIT}")
    stops = [r for r in recs if r.get("event") == "stop"]
    if stops:
        say(f"Last stop: {stops[-1]['reason']}")
    if (Path(out_dir) / R.ALARM).exists():
        say("ALARM_STOP.json exists: every run is refused until you decide")
    return 0


def dry_run(out_dir):
    pre = prechecks(MODEL, out_dir, None, print)
    if pre == 2:
        return 2
    w = [T.worst_case(MODEL, pre[3][i[:6]]) for i in IDS]
    print("Request:", json.dumps(X.build_body("(the built prompt)")), "to", X.URL)
    print(f"24 prompts, hashes as in the paid rounds | 120 calls, first: {', '.join(IDS[:4])} ...")
    print(f"Worst case: ${max(w):.4f} for one call, ${sum(w):.2f} for all 120 | cap ${CAP:g} | already spent ${R.model_spent(out_dir, MODEL):.4f}")
    print(f"Not sent yet: {sum(s['state'] == 'new' for s in R.full_states(out_dir, MODEL, ORDERS).values())} of 120. Nothing was sent.")
    return 0


def main(argv=None, out_dir=HERE, env_file=ENV_FILE, opener=None, sleeper=time.sleep):
    ap = argparse.ArgumentParser(allow_abbrev=False); g = ap.add_mutually_exclusive_group(required=True)
    for x in ("--dry-run", "--run", "--report"):
        g.add_argument(x, action="store_true")
    ap.add_argument("--i-approve", action="store_true"); ap.add_argument("--retry-refused", action="store_true"); ap.add_argument("--max-calls", type=int)
    a = ap.parse_args(argv); out_dir = Path(out_dir)
    if a.i_approve != a.run or (not a.run and (a.retry_refused or a.max_calls is not None)) or (a.max_calls is not None and a.max_calls < 1):
        print("REFUSED: --run needs --i-approve; --max-calls (1 or more) and --retry-refused go only with --run. Nothing sent."); return 2
    try:
        M.read_log(R.log_path(out_dir, MODEL))
    except ValueError:
        print("REFUSED: a line in the log is broken (killed while writing?). Your decision is needed. Nothing sent."); return 2
    if a.dry_run:
        return dry_run(out_dir)
    if a.report:
        return report(out_dir)
    return R.run_model(MODEL, out_dir, env_file, opener or X.G.default_opener(), sleeper, None, a.max_calls, a.retry_refused)


if __name__ == "__main__":
    sys.exit(main())
