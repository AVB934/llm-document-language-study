"""mistral_noformat_test.py (2026-12-28): 6 test calls to GLM 5.4 through Mistral with the strict JSON format switched OFF. NOT study data.
Run from this folder:
  python -I -B -X utf8 mistral_noformat_test.py --dry-run            no key, no network, writes nothing
  python -I -B -X utf8 mistral_noformat_test.py --run --i-approve    the 6 paid calls, once only
  python -I -B -X utf8 mistral_noformat_test.py --report             prints the saved report again

Request = the earlier Mistral calls (built by the hash-pinned run_round2.py code) with two changes: no response_format, limit 16,000.
Order: DOC-14, DOC-05, DOC-18, then the same three again. No retry. Cap $0.50: spent + worst case of the next call must fit.

RULES, fixed 2026-12-28 before any call. Nothing in a reply is ever repaired.
  A. Usable (function of the passed OpenRouter test, hash-pinned): finished normally below the limit, valid JSON with all five scores, and a
     problem list with real text or "None". Text or code fences around the JSON = not usable.
  THE TEST PASSES only if all 6 replies are usable. It stops at the first reply that reaches the limit, or at the second unusable reply.
  Reported only, never part of the pass: B (each problem on its own numbered line); correctly written backslashes (\\n or \\" in an
  answer that is valid JSON; "\\\\n" does not count); number of problems and warnings (new split, parse_reply_v3b.py).
It also stops at once on: no answer (HTTP error, timeout, unreadable body), another model, or missing token counts.
Mistral reports no cost and no balance: the cost is worked out from the tokens at $1.40 / $4.40 per million; unknown = worst case.
Writes only into run/ here: log.jsonl, requests/ (without the key), raw/, report.txt.
"""
import argparse, hashlib, importlib.util, json, math, re, sys, time, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = {"round2": ("paid_round2_2026-12-27/run_round2.py", "923b9a3028a86de157af199e51b6c18a36dd713ef37fa8736efd0d52a92ef0f7"),
         "rule": ("glm54_openrouter_test_2026-12-27/glm54_test.py", "6cee6701a935cca00e7f78cfc96837a60fe8b7c4d41c9048d24d3bc0121763db"),
         "split": ("count_fix_2026-12-27/parse_reply_v3b.py", "4f2e1183973c3beded22f0b29253337e828e1fa6aa6f973ed4172b11f954fa6f")}


def _load(name):
    rel, h = FILES[name]
    if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != h:
        raise SystemExit(f"STOP: {rel} hash differs from the pinned value; nothing imported")
    s = importlib.util.spec_from_file_location("noformat_" + name, ROOT / rel)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


N, G, V = _load("round2"), _load("rule"), _load("split")
T, M = N.T, N.M
MODEL, URL, KEY_NAME = N.GLM, T.MI_CHAT, "MISTRAL_API_KEY"
CALLS = ("DOC-14", "DOC-05", "DOC-18") * 2
MAX_TOKENS, CAP_USD, MAX_UNUSABLE = 16000, 0.50, 2
PRICE_IN, PRICE_OUT = T.MODELS[MODEL]["price_in"], T.MODELS[MODEL]["price_out"]
G.MAX_TOKENS = MAX_TOKENS                                              # in memory: rule A checks against this test's limit
ESCAPE = re.compile(r'\\(u[0-9a-fA-F]{4}|.)', re.S)


def build_body(prompt):
    b = T.build_body(MODEL, prompt)
    del b["response_format"]
    b["max_tokens"] = MAX_TOKENS
    return b


def worst_case(prompt):
    return math.ceil(len(prompt) / 2) * PRICE_IN + MAX_TOKENS * PRICE_OUT


def backslashes(text):
    """dict(valid, newline, quote, other): backslash pairs as written in the answer, read from left to right."""
    try:
        valid = isinstance(json.loads(text), dict)
    except (TypeError, ValueError):
        valid = False
    kinds = [m.group(1) for m in ESCAPE.finditer(text or "")]
    n, q = kinds.count("n"), kinds.count('"')
    return dict(valid=valid, newline=n, quote=q, other=len(kinds) - n - q)


def read_answer(status, raw, err, worst):
    """One record. stop = reason to stop at once (or None)."""
    rec = dict(http_status=status, answered=False, stop=None, cost_usd=worst, cost_source="worst case (unknown)")
    if status is None:
        rec["stop"] = f"no answer: {err}"; return rec
    if status != 200:
        if 400 <= status < 500:
            rec.update(cost_usd=0.0, cost_source="refused")
        rec["stop"] = f"no answer: HTTP {status}: " + (raw or b"").decode("utf-8", "replace")[:300]; return rec
    try:
        d = json.loads(raw.decode("utf-8")); ch = d["choices"][0]; msg = ch["message"]; u = d.get("usage") or {}
    except Exception:
        rec["stop"] = "no answer: the body holds no readable reply"; return rec
    ti, to = u.get("prompt_tokens"), u.get("completion_tokens")
    text, issues, _ = T.read_parts(msg.get("content"))
    rec.update(answered=True, reply=text or "", content_issues=issues, finish_reason=ch.get("finish_reason"), tokens_in=ti, tokens_out=to,
               tokens_thinking=(u.get("completion_tokens_details") or {}).get("reasoning_tokens"), model_returned=d.get("model"), generation_id=d.get("id"))
    if type(ti) is int and type(to) is int:
        rec.update(cost_usd=ti * PRICE_IN + to * PRICE_OUT, cost_source="worked out from tokens")
    else:
        rec["stop"] = "the token counts are missing, so the cost is not known"
    if d.get("model") != MODEL:
        rec["stop"] = f"another model answered: {d.get('model')}"
    return rec


def judge_reply(text, finish, tokens_out):
    e = G.evaluate(text, finish, tokens_out)
    v = V.parse(text, finish)
    return dict(A=e["A"], A_why=e["A_why"], B=e["B"], B_why=e["B_why"], total=e["total"], n_problems=v["n_problems"], warnings=v["warnings"],
                notes=e["notes"], at_limit=str(finish).lower() == "length" or (type(tokens_out) is int and tokens_out >= MAX_TOKENS),
                backslashes=backslashes(text), longest_blank=max((len(x) for x in re.findall(r"\s+", text or "")), default=0))


def backslash_text(b):
    if not b["valid"]:
        return f"cannot be judged, the answer is not valid JSON (seen: \\n {b['newline']}, \\\" {b['quote']}, other {b['other']})"
    return (f"yes (\\n {b['newline']}, \\\" {b['quote']})" if b["newline"] + b["quote"] else "NO") + (f", other {b['other']}" if b["other"] else "")


def report(rows):
    L = ["GLM 5.4 through Mistral, strict JSON format OFF: 6 test calls (NOT study data)", ""]
    for k, doc in enumerate(CALLS, 1):
        r = next((x for x in rows if x["call"] == k), None)
        if r is None:
            L += [f"{k}. {doc}: not sent", ""]; continue
        L.append(f"{k}. {doc}:")
        if not r["answered"]:
            L += [f"  {r['stop']}", f"  Cost counted: ${r['cost_usd']:.4f} ({r['cost_source']})", ""]; continue
        e = r["eval"]
        L.append("  A. Usable: " + ("yes" if e["A"] else "NO - " + "; ".join(e["A_why"])))
        L.append("  B. Each problem on its own numbered line: " + {True: "yes", False: "NO", None: "nothing to check"}[e["B"]] + ("" if e["B"] else " - " + "; ".join(e["B_why"])))
        L.append("  Correctly written backslashes: " + backslash_text(e["backslashes"]))
        L.append(f"  Problems (new split): {e['n_problems']} | longest run of blanks: {e['longest_blank']}")
        L.append(f"  Finish reason: {r['finish_reason']} | output tokens: {r['tokens_out']}, of them thinking: {'not given' if r['tokens_thinking'] is None else r['tokens_thinking']}")
        L.append(f"  Cost: ${r['cost_usd']:.4f} ({r['cost_source']}) | model named: {r['model_returned']} | {r['seconds']} s")
        L += [f"  WARNING: {w}" for w in e["warnings"]] + [f"  Note: {n}" for n in e["notes"]] + ([f"  STOPPED HERE: {r['stop']}"] if r["stop"] else []) + [""]
    ans = [r for r in rows if r["answered"]]
    good = sum(r["eval"]["A"] for r in ans)
    ok = len(rows) == len(CALLS) and good == len(CALLS) and not any(r["stop"] for r in rows)
    L.append(f"A. Usable replies: {good} of 6 ({len(rows)} sent). TEST {'PASSED' if ok else 'NOT PASSED'}")
    b = [f"{r['call']} ({r['doc']})" for r in ans if r["eval"]["B"] is False]
    L.append("B. List format (reported only): " + (f"FAILED in reply {', '.join(b)}" if b else "no failure found"))
    bs = [r["eval"]["backslashes"] for r in ans]
    n = sum(x["valid"] and x["newline"] + x["quote"] > 0 for x in bs)
    L.append(f"Backslashes (reported only): written correctly in {n} of {len(bs)} answers. " + (
        "GLM can write them without the strict format, which supports the explanation." if n else "The strict format alone is not shown to be the cause."))
    L.append(f"Total cost: ${sum(r['cost_usd'] for r in rows):.4f} of ${CAP_USD:.2f} (Mistral gives no balance to compare with)")
    return L


def dry_run():
    total = 0
    for k, doc in enumerate(CALLS, 1):
        p = G.build_prompt(doc); w = worst_case(p); total += w                  # build_prompt checks the prompt hash
        print(f"{k}. {doc}: prompt hash as in the paid rounds | worst case ${w:.4f}")
    b = build_body("(the built prompt)")
    print("Request:", json.dumps(b), "to", URL); print(f"Worst case of all 6: ${total:.4f} of ${CAP_USD:.2f}. Nothing was sent.")
    return 0


def run(env_file=None, opener=None, out=None):
    out = Path(out or HERE / "run"); opener = opener or G.default_opener()
    if out.exists():
        print("REFUSED: run/ exists, so this test was already started. Nothing sent."); return 2
    prompts = {d: G.build_prompt(d) for d in set(CALLS)}
    if sum(worst_case(prompts[d]) for d in CALLS) > CAP_USD:
        print("REFUSED: the worst case of the 6 calls is above the cap. Nothing sent."); return 2
    key = T.load_key(KEY_NAME, env_file or T.ENV_FILE)
    if not key:
        print(f"STOP: {KEY_NAME} not found. Nothing sent."); return 1
    scrub = M.KeyScrub([key]); say = M.sayer(scrub)
    (out / "requests").mkdir(parents=True); (out / "raw").mkdir()
    log = lambda rec: M.append_log(out / "log.jsonl", {"t": M.now(), **rec}, scrub)
    log(dict(event="run_start", model=MODEL, cap_usd=CAP_USD, max_tokens=MAX_TOKENS, strict_format="off", script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    rows, spent, unusable = [], 0.0, 0
    for k, doc in enumerate(CALLS, 1):
        w = worst_case(prompts[doc])
        if spent + w > CAP_USD:
            log(dict(event="stop", why="cap")); say(f"STOP: call {k} could go over the cap; not sent"); break
        data = json.dumps(build_body(prompts[doc]), ensure_ascii=False).encode("utf-8")
        (out / "requests" / f"{k}_{doc}.json").write_bytes(data)
        log(dict(event="started", call=k, doc=doc, url=URL, worst_case_usd=w, prompt_sha256=G.PROMPT_SHA[doc], request_sha256=hashlib.sha256(data).hexdigest()))
        say(f"{k}. {doc}: sending ..."); t0 = time.monotonic()
        status, raw, err = T.send(opener, urllib.request.Request(URL, data=data, method="POST", headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json"}), T.TIMEOUT)
        rec = dict(call=k, doc=doc, seconds=round(time.monotonic() - t0, 1), **read_answer(status, raw, err, w))
        if raw:
            txt = raw.decode("utf-8", "replace"); clean = scrub.text(txt); rec["raw_scrubbed"] = clean != txt
            (out / "raw" / f"{k}_{doc}.json").write_bytes(raw if clean == txt else clean.encode("utf-8"))
        text = rec.pop("reply", None)
        if rec["answered"]:
            rec["eval"] = judge_reply(text, rec["finish_reason"], rec["tokens_out"]); unusable += not rec["eval"]["A"]
            if not rec["stop"] and rec["eval"]["at_limit"]:
                rec["stop"] = "the reply reached the output limit"
            elif not rec["stop"] and unusable >= MAX_UNUSABLE:
                rec["stop"] = "second unusable reply"
        rec["stop"] = scrub.text(rec["stop"]) if rec["stop"] else None
        spent += rec["cost_usd"]; rows.append(rec); log(dict(event="result", **rec))
        if rec["stop"]:
            say(f"STOP: {rec['stop']}"); break
    text = scrub.text("\n".join(report(rows))) + "\n"
    log(dict(event="end", sent=len(rows), spent_usd=spent))
    (out / "report.txt").write_bytes(text.encode("utf-8")); say("\n" + text)
    return 0 if "TEST PASSED" in text else 1


def main(argv=None):
    a = argparse.ArgumentParser(allow_abbrev=False); g = a.add_mutually_exclusive_group(required=True)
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
