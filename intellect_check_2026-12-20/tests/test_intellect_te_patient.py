"""Fake-client test for intellect_te_patient.py. NO network: the runner's http() is replaced inside this process only,
urllib's urlopen is blocked as a second guard, and a fake key is used (the real key and ../.env are never read).
Waits are recorded, not slept. Every run writes into a fresh temp folder.
Run: python -I -B tests/test_intellect_te_patient.py
"""
import contextlib, email.message, hashlib, io, json, sys, tempfile, urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import intellect_te_patient as TP    # noqa: E402
TR, IC, rp = TP.TR, TP.IC, TP.rp

FAKE_KEY = "sk-or-v1-FAKEKEYFORTESTONLY0123456789abcdef"
KEYS = lambda: {"OPENROUTER_API_KEY": FAKE_KEY, "GEMINI_API_KEY": ""}
REPLY = ("Score: 15/20\nCompany and products: 3/4\nTarget market and customers: 3/4\nCompetition: 3/4\n"
         "Strategy and growth plans: 3/4\nFinancial summary: 3/4\nProblems:\n1. \u0c35\u0c3e\u0c15\u0c4d\u0c2f\u0c02. - A problem.\n")
EP_OK = [{"provider_name": "PrimeIntellect", "status": 0, "pricing": {"prompt": "0", "completion": "0"},
          "max_completion_tokens": 131072}]
RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def ok_resp(provider="PrimeIntellect", content=REPLY):
    return {"model": IC.MODEL, "provider": provider,
            "choices": [{"message": {"content": content, "reasoning": "fake thinking"}, "finish_reason": "stop",
                         "native_finish_reason": "stop"}],
            "usage": {"prompt_tokens": 2600, "completion_tokens": 900, "total_tokens": 3500, "cost": 0,
                      "completion_tokens_details": {"reasoning_tokens": 700}}}


def http_error(code, body, headers=None):
    h = email.message.Message()
    for k, v in (headers or {}).items():
        h[k] = v
    return urllib.error.HTTPError("https://openrouter.ai/api/v1/chat/completions", code, "err", h, io.BytesIO(body.encode("utf-8")))


def e429(retry_after=None, extra=""):
    body = json.dumps({"error": {"message": "Provider returned error", "code": 429,
                                 "metadata": {"raw": "temporarily rate-limited upstream " + extra,
                                              "provider_name": "PrimeIntellect"}}})
    return http_error(429, body, {"Retry-After": retry_after} if retry_after is not None else None)


class FakeNet:
    def __init__(self, posts, usages=(0, 0), endpoints=EP_OK):
        self.posts, self.usages, self.endpoints, self.calls = list(posts), list(usages), endpoints, []

    def http(self, method, url, headers, body=None, timeout=60):
        self.calls.append({"method": method, "url": url, "headers": dict(headers), "body": body, "timeout": timeout})
        if url.endswith("/endpoints"):
            return {"data": {"endpoints": self.endpoints}}
        if url.endswith("/key"):
            return {"data": {"usage": self.usages.pop(0) if self.usages else 0, "limit": None}}
        if url.endswith("/chat/completions"):
            nxt = self.posts.pop(0)
            if isinstance(nxt, Exception):
                raise nxt
            return nxt
        raise AssertionError("unexpected url " + url)

    def n_posts(self):
        return sum(c["url"].endswith("/chat/completions") for c in self.calls)

    def order(self):
        """Sequence of call kinds: E endpoints, K key/spend, P post."""
        return "".join("E" if c["url"].endswith("/endpoints") else "K" if c["url"].endswith("/key") else "P" for c in self.calls)


def blocked(*a, **k):
    raise AssertionError("NETWORK BLOCKED in test")


def go(net, argv=("--run", "--i-approve"), out=None):
    out = Path(out or tempfile.mkdtemp(prefix="te_patient_fake_"))
    sleeps = []
    rp.http, real_urlopen = net.http, urllib.request.urlopen
    urllib.request.urlopen = blocked
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            try:
                code = TP.run(list(argv), keys_fn=KEYS, out_dir=out, other_attempts=[], sleeper=sleeps.append)
            except SystemExit as e:
                code = e
    finally:
        urllib.request.urlopen = real_urlopen
    return code, out, sleeps, buf.getvalue()


def log(out):
    f = out / TP.F["log"]
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def lines(out, name):
    f = out / TP.F[name]
    return f.read_text(encoding="utf-8").splitlines() if f.exists() else []


def no_key_anywhere(out):
    return all(FAKE_KEY not in p.read_text(encoding="utf-8", errors="replace") for p in out.iterdir() if p.is_file())


def all_logged(L):
    need = ("attempt", "started_at", "ended_at", "seconds", "status", "retry_after_header")
    return all(all(k in r for k in need) for r in L) and all("error_body_full" in r for r in L if r["status"] != "ok")


def main():
    real_http = rp.http
    folder_before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in TP.HERE.iterdir() if p.is_file()}
    pinned_before = {p: IC.sha(p) for p in TP.PINNED}

    # 1. 429 (Retry-After 45) -> 429 (no Retry-After) -> ok
    net = FakeNet([e429("45", FAKE_KEY), e429(None), ok_resp()])
    code, out, sleeps, screen = go(net)
    L = log(out)
    check("1 429,429,ok: exit 0, exactly 3 requests, statuses rate_limited,rate_limited,ok",
          code == 0 and net.n_posts() == 3 and [r["status"] for r in L] == ["rate_limited", "rate_limited", "ok"])
    check("1 waits = [45, 20] (max(20, Retry-After 45); max(20, none)); no other sleep", sleeps == [45.0, 20.0])
    check("1 one at a time, spend before first and after last: order E K P P P K", net.order() == "EKPPPK")
    check("1 every attempt logged: attempt 1..3, start, end, seconds, status, Retry-After ('45', None, -), full body",
          all_logged(L) and [r["attempt"] for r in L] == [1, 2, 3]
          and [r.get("retry_after_header") for r in L[:2]] == ["45", None]
          and L[0]["error_body_full"]["http_status"] == 429)
    check("1 three identical request bodies (same prompt sha 5d5f8884, pin, max_tokens 131072, nothing else)",
          (lambda bs: len(bs) == 3 and all(b == bs[0] for b in bs)
           and bs[0]["provider"] == {"order": ["primeintellect"], "allow_fallbacks": False} and bs[0]["max_tokens"] == 131072
           and sorted(bs[0]) == ["max_tokens", "messages", "model", "provider"]
           and rp.sha256_bytes(bs[0]["messages"][0]["content"].encode("utf-8")) == TR.TE_PROMPT_SHA)
          ([c["body"] for c in net.calls if c["url"].endswith("/chat/completions")]))
    check("1 files: 3 attempts lines, 2 spend lines (0, 0), raw files for attempts 1 and 2, reply saved",
          len(lines(out, "attempts")) == 3 and [json.loads(x)["usage"] for x in lines(out, "spend")] == [0, 0]
          and (out / "TE_patient_failed_raw_1.json").exists() and (out / "TE_patient_failed_raw_2.json").exists()
          and (out / TP.F["reply"]).read_text(encoding="utf-8") == REPLY)
    check("1 only new-named files written",
          sorted(p.name for p in out.iterdir()) == sorted(["TE_patient_failed_raw_1.json", "TE_patient_failed_raw_2.json",
                                                            "TE_patient_raw.json", "TE_patient_reply.txt", "te_patient_attempts.jsonl",
                                                            "te_patient_calls_log.jsonl", "te_patient_prompt_sha256.txt",
                                                            "te_patient_spend_checks.jsonl"]))
    check("1 fake key in no file; runner settings back to 3 models", no_key_anywhere(out) and len(rp.CFG["models"]) == 3)

    # 2. five 429s (ten queued) -> hard stop after 5
    net = FakeNet([e429("5") for _ in range(10)])
    code, out, sleeps, screen = go(net)
    L = log(out)
    check("2 five 429s: exit 1, exactly 5 requests (10 were queued), 5 log lines all rate_limited",
          code == 1 and net.n_posts() == 5 and len(net.posts) == 5 and [r["status"] for r in L] == ["rate_limited"] * 5)
    check("2 4 waits of 20 s (Retry-After 5 < 20), none after the 5th", sleeps == [20.0] * 4)
    check("2 last line says stop after 5 attempts; spend before and after (E K PPPPP K)",
          L[-1]["next"] == "stop: 5 attempts used" and net.order() == "EKPPPPPK" and len(lines(out, "spend")) == 2)
    check("2 every attempt logged with full body and Retry-After '5'", all_logged(L) and all(r["retry_after_header"] == "5" for r in L))

    # 3. non-429 errors stop at once
    net = FakeNet([http_error(500, '{"error": {"code": 500, "message": "internal"}}'), ok_resp()])
    code, out, sleeps, _ = go(net)
    L = log(out)
    check("3a HTTP 500 first: exit 1, 1 request, no wait, status failed, 'stop: not a 429', spend after",
          code == 1 and net.n_posts() == 1 and sleeps == [] and L[0]["status"] == "failed"
          and L[0]["next"] == "stop: not a 429" and net.order() == "EKPK")
    net = FakeNet([e429("30"), http_error(502, '{"error": {"code": 502, "message": "bad gateway"}}'), ok_resp()])
    code, out, sleeps, _ = go(net)
    check("3b 429 then 502: exit 1, 2 requests, one wait of 30 s, then stop",
          code == 1 and net.n_posts() == 2 and sleeps == [30.0] and [r["status"] for r in log(out)] == ["rate_limited", "failed"])
    net = FakeNet([http_error(402, '{"error": {"code": 402, "message": "quota exceeded"}}'), ok_resp()])
    code, out, sleeps, _ = go(net)
    r = (log(out) or [{}])[0]
    check("3c HTTP 402 with 'quota' text (runner calls it rate-limited) counts as NOT a 429: 1 request, no wait",
          code == 1 and net.n_posts() == 1 and sleeps == [] and r.get("is_429") is False and r.get("next") == "stop: not a 429")
    net = FakeNet([{"error": {"code": 429, "message": "Rate limit exceeded"}}, ok_resp()])
    code, out, sleeps, _ = go(net)
    check("3d 429 inside a 200 body counts as a 429: wait 20, then ok on attempt 2",
          code == 0 and net.n_posts() == 2 and sleeps == [20.0] and [r["status"] for r in log(out)] == ["rate_limited", "ok"])
    net = FakeNet([ok_resp(content=""), ok_resp()])
    code, out, sleeps, _ = go(net)
    check("3e empty reply: not a 429, stop after 1 request", code == 1 and net.n_posts() == 1 and sleeps == []
          and [r["status"] for r in log(out)] == ["empty"])
    net = FakeNet([ok_resp(provider="SomeOther"), ok_resp()])
    code, out, _, _ = go(net)
    check("3f provider mismatch: exit 1, 1 request, stop", code == 1 and net.n_posts() == 1
          and [r["status"] for r in log(out)] == ["provider_mismatch"])

    # 3g. cap: Retry-After above 300 -> no wait, stop, log retry_after_too_long with the value, exit 1
    net = FakeNet([e429("301"), ok_resp()])
    code, out, sleeps, _ = go(net)
    L = log(out)
    check("3g Retry-After 301 (> 300): exit 1, 1 request, no wait, stop_reason retry_after_too_long, value '301' logged, spend after",
          code == 1 and net.n_posts() == 1 and sleeps == [] and len(L) == 1 and L[0].get("stop_reason") == "retry_after_too_long"
          and L[0].get("retry_after_value") == "301" and "retry_after_too_long" in L[0].get("next", "")
          and net.order() == "EKPK" and TP.MAX_WAIT == 300)

    # 4. spend
    net = FakeNet([e429("1"), ok_resp()], usages=(0, 0.002))
    code, out, sleeps, _ = go(net)
    check("4a spend rises (0 -> 0.002) after 429,ok: exit 2, TE_PATIENT_ALARM_STOP.json, ALARM_STOP.json not",
          code == 2 and net.n_posts() == 2 and (out / TP.F["alarm"]).exists() and not (out / "ALARM_STOP.json").exists()
          and len(lines(out, "spend")) == 2)
    net = FakeNet([ok_resp()], usages=(0.01,))
    code, out, _, _ = go(net)
    check("4b spend 0.01 before: exit 2, 0 requests, alarm file written", code == 2 and net.n_posts() == 0 and (out / TP.F["alarm"]).exists())
    net = FakeNet([e429() for _ in range(5)], usages=(0, 0.5))
    code, out, _, _ = go(net)
    check("4c spend rises after five 429s: exit 2, alarm", code == 2 and net.n_posts() == 5 and (out / TP.F["alarm"]).exists())

    # 5. guards
    for argv in [(), ("--run",), ("--i-approve",), ("--i-approve", "--run"), ("--run", "--i-approve", "--x")]:
        net = FakeNet([])
        code, out, _, _ = go(net, argv=argv)
        check(f"5 argv {list(argv)} refused, no network, no files", isinstance(code, SystemExit) and "REFUSED" in str(code)
              and not net.calls and not any(out.iterdir()))
    for f in TP.REFUSE_IF:
        d = Path(tempfile.mkdtemp(prefix="te_patient_fake_")); (d / f).write_text("x", encoding="utf-8")
        net = FakeNet([ok_resp()])
        code, out, _, _ = go(net, out=d)
        check(f"5 {f} present: refused, no network call", isinstance(code, SystemExit) and "already exists" in str(code) and not net.calls)
    d = Path(tempfile.mkdtemp(prefix="te_patient_fake_")); (d / "te_retry_calls_log.jsonl").write_text("x", encoding="utf-8")
    net = FakeNet([ok_resp()])
    code, out, _, _ = go(net, out=d)
    check("5 the earlier te_retry_calls_log.jsonl does NOT block this script; that file unchanged",
          code == 0 and (d / "te_retry_calls_log.jsonl").read_text(encoding="utf-8") == "x")
    net = FakeNet([ok_resp()], endpoints=[{**EP_OK[0], "status": -5}])
    code, out, _, _ = go(net)
    check("5 endpoint not as expected: exit 2, 0 requests, no spend read", code == 2 and net.n_posts() == 0 and net.order() == "E")
    check("5 MAX_ATTEMPTS 5, MIN_WAIT 20; pins = intellect_te_retry pins + intellect_te_retry.py",
          TP.MAX_ATTEMPTS == 5 and TP.MIN_WAIT == 20 and len(TP.PINNED) == len(TR.PINNED) + 1
          and TP.PINNED[TP.HERE / "intellect_te_retry.py"].startswith("13466a56"))
    check("5 default other-attempts include attempts.jsonl, te_retry_attempts.jsonl and the pilot files",
          TP.HERE / "attempts.jsonl" in TP.OTHER_ATTEMPTS and TP.HERE / "te_retry_attempts.jsonl" in TP.OTHER_ATTEMPTS
          and IC.PILOT / "attempts.jsonl" in TP.OTHER_ATTEMPTS)

    # 6. nothing outside the temp folders changed
    rp.http = real_http
    folder_after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in TP.HERE.iterdir() if p.is_file()}
    check("6 every file in intellect_check_2026-12-20/ unchanged, none added", folder_after == folder_before)
    check("6 pinned files unchanged; no __pycache__ anywhere checked",
          all(IC.sha(p) == h for p, h in pinned_before.items())
          and not any((p / "__pycache__").exists() for p in (IC.PILOT, IC.ROOT / "corpus_main" / "study_config", TP.HERE, HERE)))


if __name__ == "__main__":
    main()
    n = sum(ok for _, ok in RESULTS)
    print(f"\n{n}/{len(RESULTS)} passed")
    sys.exit(0 if n == len(RESULTS) else 1)
