"""glm54_test.py (2026-12-27): 3 test calls to GLM 5.4 through OpenRouter, served by Z.ai only. TEST, NOT study data.
Run from this folder:
  python -I -B -X utf8 glm54_test.py --dry-run            no key, no network, writes nothing: shows what would be sent
  python -I -B -X utf8 glm54_test.py --run --i-approve    the 3 paid calls, once only
  python -I -B -X utf8 glm54_test.py --report             read only: prints the report of the finished test again

Request: the same as for the other paid study models: ONE user message (prompt_v3 + marking scheme + document; the study has no
separate system prompt), strict json_schema (schema_v3.json), max_tokens 32,000. No thinking setting, temperature, seed or top_p.
Provider: Z.ai only (order ["z-ai"], allow_fallbacks false, require_parameters true).

Before sending: the hashes of all inputs, the public provider list (Z.ai listed once, up, strict JSON, price not above the plan) and the
amount left on the key. Money: spent + worst case of the next call must fit in $0.50, or it is not sent.
One attempt per call, never sent again. A redirect is refused, so the key cannot go to another address.
An unusable reply does NOT stop the test. It stops at once on: no answer (HTTP error, timeout, error body), another provider or model, or
an unexpected cost.

The rule, fixed 2026-12-27 before any call:
  A. Usable: finished normally, valid JSON with all five scores, and a problem list with real text or "None".
  B. List format: each problem on its own numbered line. Reported separately. A reply with "None" has no list to check.
  The test PASSES if all 3 replies meet A. A failure of B is reported clearly and does not change the result.

Writes only into run/ here: log.jsonl, requests/ (the full request, without the key), raw/, report.txt.
There is no code for a full run in this file.
"""
import argparse, hashlib, importlib.util, json, math, re, sys, time, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PAID_TEST, PAID_TEST_SHA = ROOT / "paid_test_2026-12-21/paid_test_rev1.py", "1eb21bd7e1c76ba10cf4017da689b168256181ea0c8ec65b944bb5d72af68a6d"
if hashlib.sha256(PAID_TEST.read_bytes()).hexdigest() != PAID_TEST_SHA:
    raise SystemExit("STOP: paid_test_rev1.py hash differs; nothing imported")
_s = importlib.util.spec_from_file_location("paid_test_rev1_readonly", PAID_TEST)
T = importlib.util.module_from_spec(_s); _s.loader.exec_module(T)       # this checks its own pinned files on import
M, P = T.M, T.P

MODEL, SLUG, PROVIDER = "z-ai/glm-5.4", "z-ai", "Z.AI"
DOCS = ("DOC-14", "DOC-18", "DOC-05")
PROMPT_SHA = {"DOC-14": "651b6eff008cb1adff59894cb02198c4246e357b84d09d16d9004ab48d5cea25",
              "DOC-18": "325088b31ee71038f16c3df98920bda7be1731c1026da44ab60d0209614af165",
              "DOC-05": "514edb8f390cf6d98335ff9df5d29a8b4b8558dc00ad0e33786bc6df90003cef"}
MAX_TOKENS, CAP_USD, TIMEOUT = 32000, 0.50, 1800
PRICE_IN, PRICE_OUT = 1.40e-6, 4.40e-6           # dollars per token, public provider list 2026-12-27
TOLERANCE, RECHECK_WAIT, MIN_WORDS = 0.001, 60, 3
ENDPOINTS = T.OR_BASE + "/models/" + MODEL + "/endpoints"
NONE = re.compile(r'"?none\.?"?', re.I)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def default_opener():
    return urllib.request.build_opener(NoRedirect).open


# ------------------------------------------------------------------ request
def build_prompt(doc):
    p = T.build_prompt(doc)
    if hashlib.sha256(p.encode("utf-8")).hexdigest() != PROMPT_SHA[doc]:
        raise SystemExit(f"STOP: the built prompt of {doc} differs from the one used in the paid rounds")
    return p


def build_body(prompt):
    return {"model": MODEL, "messages": [{"role": "user", "content": prompt}], "max_tokens": MAX_TOKENS,
            "response_format": {"type": "json_schema", "json_schema": {"name": "review_v3", "strict": True, "schema": T.SCHEMA}},
            "provider": {"order": [SLUG], "allow_fallbacks": False, "require_parameters": True}, "usage": {"include": True}}


def worst_case(prompt):
    return math.ceil(len(prompt) / 2) * PRICE_IN + MAX_TOKENS * PRICE_OUT


# ------------------------------------------------------------------ the rule
def words(s):
    """Words of 2 or more letters."""
    return len(re.findall(r"[^\W\d_]{2,}", s))


def evaluate(text, finish, tokens_out=None):
    """Results A and B for one reply. Returns dict(A, A_why, B, B_why, n_problems, total, notes); B is True, False or None (no list)."""
    r = P.parse(text, None)
    why = []
    if str(finish).lower() != "stop":
        why.append(f"did not finish normally (finish reason {finish})")
    elif isinstance(tokens_out, int) and tokens_out >= MAX_TOKENS:
        why.append("reached the output limit")
    missing = [k for k, v in r["scores"].items() if v is None]
    if missing:
        first = [i for i in r["issues"] if "flaw_description" not in i and "numbered" not in i and "problem numbers" not in i]
        why.append("no valid JSON with all five scores (" + "; ".join(first)[:200] + ")")
    try:
        obj = json.loads(text)
        fd = obj.get("flaw_description") if isinstance(obj, dict) else None
    except (TypeError, ValueError):
        fd = None
    if any(i.startswith('key "flaw_description" appears more than once') for i in r["issues"]):
        fd = None
    is_none = isinstance(fd, str) and bool(NONE.fullmatch(fd.strip()))
    if not missing and not is_none and (not isinstance(fd, str) or words(fd) < MIN_WORDS):
        why.append("the problem list has no real text")
    A = not why
    out = dict(A=A, A_why=why, B=None, B_why=[], n_problems=0, total=r["total"], notes=list(r["notes"]))
    out["notes"] += [i for i in r["issues"] if i.startswith("extra key")]
    if not isinstance(fd, str) or is_none or words(fd) < MIN_WORDS:
        out["B_why"] = ["no problems listed (None)"] if is_none else ["no list to check"]
        return out
    probs, _, issues, _ = P.split_problems(fd)
    bad = list(issues)
    n = len(probs)
    if any(words(p) < MIN_WORDS for p in probs):
        bad.append("a numbered item has no real text")
    hidden, last = 0, probs[-1] if probs else ""
    while probs:                                        # "... 2. Next problem" inside the last item = several problems on one line
        m = re.search(rf"(?:^|\s){n + hidden + 1}[.)]\s+(?=\S)", last)
        if not m:
            break
        hidden += 1; last = last[m.end():]
    if hidden:
        bad.append(f"{hidden + 1} numbered problems on one line")
    lines = [x for x in fd.replace("\r", "\n").split("\n") if x.strip()]
    if not bad and len(lines) > n:
        out["notes"].append(f"{len(lines) - n} line(s) without a number, read as part of the problem above: please look")
    out.update(B=not bad, B_why=bad, n_problems=n + hidden)
    return out


# ------------------------------------------------------------------ checks before sending
def check_endpoint(opener):
    """Public list, no key. Returns (facts, reason to stop or None)."""
    st, raw, err = T.send(opener, urllib.request.Request(ENDPOINTS, headers={"User-Agent": "python"}), T.SMALL_TIMEOUT)
    try:
        rows = json.loads(raw.decode("utf-8"))["data"]["endpoints"] if st == 200 else None
    except Exception:
        rows = None
    if not isinstance(rows, list):
        return {}, f"public provider list not readable ({err or 'HTTP ' + str(st)})"
    mine = [e for e in rows if str(e.get("tag", "")).split("/")[0] == SLUG]
    if len(mine) != 1:
        return {}, f"Z.ai is listed {len(mine)} times, expected once"
    e, s = mine[0], mine[0].get("supported_parameters") or []
    try:
        pin, pout = float(e["pricing"]["prompt"]), float(e["pricing"]["completion"])
    except (KeyError, TypeError, ValueError):
        return {}, "Z.ai's price is not readable"
    f = dict(provider=e.get("provider_name"), tag=e.get("tag"), status=e.get("status"), usd_per_million_in=round(pin * 1e6, 4),
             usd_per_million_out=round(pout * 1e6, 4), max_output=e.get("max_completion_tokens"),
             strict_json="response_format" in s and "structured_outputs" in s)
    if f["status"] != 0:
        return f, f"Z.ai is not fully up (status {f['status']})"
    if not f["strict_json"] or "max_tokens" not in s:
        return f, "Z.ai no longer lists the strict JSON format or max_tokens"
    if pin > PRICE_IN + 1e-12 or pout > PRICE_OUT + 1e-12:
        return f, "Z.ai's price is higher than in the plan"
    if isinstance(f["max_output"], int) and f["max_output"] < MAX_TOKENS:
        return f, "Z.ai's output limit is below 32,000"
    return f, None


# ------------------------------------------------------------------ one answer
def read_answer(status, raw, err, worst):
    """Returns a record. stop = reason to stop the test at once (or None). An unknown cost counts at the worst case."""
    rec = dict(http_status=status, answered=False, stop=None, cost_usd=worst, cost_source="worst case (unknown)")
    if status is None:
        rec["stop"] = f"no answer: {err}"; return rec
    if status != 200:
        if 400 <= status < 500:
            rec.update(cost_usd=0.0, cost_source="refused")
        rec["stop"] = f"no answer: HTTP {status}: " + (raw or b"").decode("utf-8", "replace")[:300]; return rec
    try:
        d = json.loads(raw.decode("utf-8")); ch = (d.get("choices") or [{}])[0]; u = d.get("usage") or {}
    except Exception:
        rec["stop"] = "no answer: the body is not readable JSON"; return rec
    ti, to = u.get("prompt_tokens"), u.get("completion_tokens")
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0
    calc = ti * PRICE_IN + to * PRICE_OUT if num(ti) and num(to) else None
    if num(u.get("cost")):
        rec.update(cost_usd=u["cost"], cost_source="reported by OpenRouter")
    elif calc is not None:
        rec.update(cost_usd=calc, cost_source="worked out from tokens")
    rec.update(finish_reason=ch.get("finish_reason"), tokens_in=ti, tokens_out=to, provider=d.get("provider"), model_returned=d.get("model"),
               tokens_thinking=(u.get("completion_tokens_details") or {}).get("reasoning_tokens"), generation_id=d.get("id"))
    if d.get("error") or ch.get("error") or str(ch.get("finish_reason")).lower() == "error" or not d.get("choices"):
        rec["stop"] = "no answer: error in the body: " + json.dumps(d.get("error") or ch.get("error"))[:300]; return rec
    text = (ch.get("message") or {}).get("content")
    rec.update(answered=True, reply=text if isinstance(text, str) else "")
    model = str(d.get("model"))
    if str(d.get("provider")).lower() != PROVIDER.lower():
        rec["stop"] = f"another provider answered: {d.get('provider')}"
    elif not re.fullmatch(re.escape(MODEL) + r"(-\d{8})?", model):
        rec["stop"] = f"another model answered: {model}"
    elif rec["cost_source"].startswith("worst"):
        rec["stop"] = "the cost is not known"
    elif rec["cost_usd"] > worst + 1e-9 or (calc is not None and rec["cost_usd"] > calc + TOLERANCE):
        rec["stop"] = f"unexpected cost: ${rec['cost_usd']:.6f}"
    return rec


# ------------------------------------------------------------------ report
def report(rows):
    """rows = result records with 'eval'. Returns text lines."""
    L = ["GLM 5.4 through OpenRouter, served by Z.ai: 3 test calls (NOT study data)", ""]
    got = {r["doc"]: r for r in rows}
    yn = lambda v: "yes" if v else "NO"
    for doc in DOCS:
        r = got.get(doc)
        if not r:
            L += [f"{doc}: not sent", ""]; continue
        L.append(f"{doc}:")
        if not r.get("answered"):
            L += [f"  No answer. {r['stop']}", f"  Cost counted: ${r['cost_usd']:.4f} ({r['cost_source']})", ""]; continue
        e = r["eval"]
        L.append(f"  A. Usable: {yn(e['A'])}" + ("" if e["A"] else " - " + "; ".join(e["A_why"])))
        b = {True: "yes", False: "NO", None: "nothing to check"}[e["B"]]
        L.append(f"  B. Each problem on its own numbered line: {b}" + ("" if e["B"] else " - " + "; ".join(e["B_why"])))
        L.append(f"  Problems: {e['n_problems']} | score: {e['total'] if e['total'] is not None else 'none'} of 20")
        L.append(f"  Finish reason: {r['finish_reason']} | output tokens: {r['tokens_out']}, of them thinking: "
                 f"{'not given' if r['tokens_thinking'] is None else r['tokens_thinking']}")
        L.append(f"  Cost: ${r['cost_usd']:.4f} ({r['cost_source']}) | provider: {r['provider']} | {r.get('seconds')} s")
        L += [f"  Note: {n}" for n in e["notes"]]
        if r.get("stop"):
            L.append(f"  TEST STOPPED HERE: {r['stop']}")
        L.append("")
    ok = len(got) == 3 and all(r.get("answered") and r["eval"]["A"] and not r.get("stop") for r in rows)
    na = sum(bool(r.get("answered") and r["eval"]["A"]) for r in rows)
    bf = [r["doc"] for r in rows if r.get("answered") and r["eval"]["B"] is False]
    L.append(f"Total cost: ${sum(r['cost_usd'] for r in rows):.4f} of ${CAP_USD:.2f}")
    L.append(f"A. Usable replies: {na} of 3. TEST {'PASSED' if ok else 'NOT PASSED'}")
    L.append("B. List format: " + (f"FAILED in {len(bf)} reply/replies: {', '.join(bf)}. To be decided before any full run." if bf else "no failure found"))
    return L


# ------------------------------------------------------------------ commands
def dry_run():
    total = 0
    for doc in DOCS:
        p = build_prompt(doc); b = build_body(p); w = worst_case(p); total += w
        print(f"{doc}: prompt {len(p)} characters, hash as in the paid rounds | worst case ${w:.4f}")
    b["messages"][0]["content"] = "(prompt)"; b["response_format"]["json_schema"]["schema"] = "(schema_v3.json)"
    print("Request:", json.dumps(b))
    print(f"Worst case of all 3: ${total:.4f} of ${CAP_USD:.2f}. Nothing was sent.")
    return 0


def run(env_file=None, opener=None, out=None, sleeper=time.sleep):
    out = Path(out or HERE / "run"); opener = opener or default_opener()
    if out.exists():
        print("REFUSED: run/ exists, so this test was already started. Nothing sent."); return 2
    prompts = {d: build_prompt(d) for d in DOCS}
    if sum(map(worst_case, prompts.values())) > CAP_USD:
        print("REFUSED: the worst case of the 3 calls is above the cap. Nothing sent."); return 2
    facts, why = check_endpoint(opener)
    if why:
        print(f"STOP: {why}. Nothing sent."); return 1
    key = T.load_key("OPENROUTER_API_KEY", env_file or T.ENV_FILE)
    if not key:
        print("STOP: OPENROUTER_API_KEY not found. Nothing sent."); return 1
    scrub = M.KeyScrub([key]); say = M.sayer(scrub)
    bal0, err = T.read_balance(opener, key, scrub)
    if err:
        say(f"STOP: the balance is not readable ({err}). Nothing sent."); return 1
    left = bal0.get("limit_remaining")
    if isinstance(left, (int, float)) and left < CAP_USD:
        say(f"STOP: only ${left:.2f} left on the key. Nothing sent."); return 1
    (out / "requests").mkdir(parents=True); (out / "raw").mkdir()
    log = lambda rec: M.append_log(out / "log.jsonl", {"t": M.now(), **rec}, scrub)
    log(dict(event="run_start", model=MODEL, cap_usd=CAP_USD, max_tokens=MAX_TOKENS, provider=facts, balance_before=bal0,
             script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    say(f"Provider list ok: {facts}"); say("Balance before: " + T.balance_text(bal0))
    rows, spent = [], 0.0
    for doc in DOCS:
        w = worst_case(prompts[doc])
        if spent + w > CAP_USD:
            log(dict(event="stop", why="cap")); say(f"STOP: {doc} could go over the cap; not sent"); break
        data = json.dumps(build_body(prompts[doc]), ensure_ascii=False).encode("utf-8")
        (out / "requests" / f"{doc}.json").write_bytes(data)
        log(dict(event="started", doc=doc, url=T.OR_CHAT, worst_case_usd=w, prompt_sha256=PROMPT_SHA[doc], request_sha256=hashlib.sha256(data).hexdigest()))
        say(f"{doc}: sending ...")
        t0 = time.monotonic()
        req = urllib.request.Request(T.OR_CHAT, data=data, headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"}, method="POST")
        status, raw, err = T.send(opener, req, TIMEOUT)
        rec = read_answer(status, raw, err, w); rec.update(doc=doc, seconds=round(time.monotonic() - t0, 1))
        if raw:
            has_key = key.encode() in raw
            (out / "raw" / f"{doc}.json").write_bytes(scrub.text(raw.decode("utf-8", "replace")).encode("utf-8") if has_key else raw)
            rec["raw_scrubbed"] = has_key
        text = rec.pop("reply", None)
        if rec["answered"]:
            rec["eval"] = evaluate(text, rec["finish_reason"], rec["tokens_out"])
        if rec["stop"]:
            rec["stop"] = scrub.text(rec["stop"])
        spent += rec["cost_usd"]; rows.append(rec); log(dict(event="result", **rec))
        if rec["stop"]:
            say(f"STOP: {rec['stop']}"); break
    bal1, err = T.read_balance(opener, key, scrub)
    rise = lambda b: b["usage"] - bal0["usage"]
    if not err and abs(rise(bal1) - spent) > TOLERANCE:
        sleeper(RECHECK_WAIT); bal1, err = T.read_balance(opener, key, scrub)
    verdict = f"not readable ({err})" if err else "MORE than the counted cost: please check" if rise(bal1) > spent + TOLERANCE else \
        "less than the counted cost (the balance can lag)" if rise(bal1) < spent - TOLERANCE else "matches the counted cost"
    log(dict(event="end", spent_usd=spent, balance_after=None if err else bal1, spend_check=verdict))
    lines = report(rows) + ["Spend check on the key: " + verdict] + ([] if err else ["Balance after: " + T.balance_text(bal1)])
    text = scrub.text("\n".join(lines)) + "\n"
    (out / "report.txt").write_bytes(text.encode("utf-8")); say("")
    for ln in text.splitlines():
        say(ln)
    return 0 if "TEST PASSED" in text else 1


def main(argv=None):
    a = argparse.ArgumentParser(); g = a.add_mutually_exclusive_group(required=True)
    for x in ("--dry-run", "--run", "--report"):
        g.add_argument(x, action="store_true")
    a.add_argument("--i-approve", action="store_true"); a = a.parse_args(argv)
    if a.dry_run:
        return dry_run()
    if a.report:
        f = HERE / "run" / "report.txt"
        print(f.read_text(encoding="utf-8") if f.is_file() else "No report yet."); return 0
    if not a.i_approve:
        print("REFUSED: --run needs --i-approve. Nothing sent."); return 2
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
