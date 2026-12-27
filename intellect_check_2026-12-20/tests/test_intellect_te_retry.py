"""Fake-client test for intellect_te_retry.py. NO network: the runner's http() is replaced inside this process only,
urllib's urlopen is blocked as a second guard, and a fake key is used (the real key and ../.env are never read).
Every run writes into a fresh temp folder. Run: python -I -B tests/test_intellect_te_retry.py
"""
import contextlib, email.message, hashlib, io, json, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import intellect_te_retry as TR      # noqa: E402
IC, rp = TR.IC, TR.rp

FAKE_KEY = "sk-or-v1-FAKEKEYFORTESTONLY0123456789abcdef"
KEYS = lambda: {"OPENROUTER_API_KEY": FAKE_KEY, "GEMINI_API_KEY": ""}
REPLY = ("Score: 15/20\nCompany and products: 3/4\nTarget market and customers: 3/4\nCompetition: 3/4\n"
         "Strategy and growth plans: 3/4\nFinancial summary: 3/4\nProblems:\n1. \u0c35\u0c3e\u0c15\u0c4d\u0c2f\u0c02. - A problem.\n")
EP_OK = [{"provider_name": "PrimeIntellect", "status": 0, "pricing": {"prompt": "0", "completion": "0"},
          "max_completion_tokens": 131072}]
OLD_NAMES = ["calls_log.jsonl", "attempts.jsonl", "spend_checks.jsonl", "prompt_sha256.txt", "EN_raw.json",
             "EN_reply.txt", "TE_failed_raw.json", "run_stdout.txt", "parse_check.txt", "parse_check.json"]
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


def blocked(*a, **k):
    raise AssertionError("NETWORK BLOCKED in test")


def go(net, argv=("--run", "--i-approve"), other=(), out=None):
    out = Path(out or tempfile.mkdtemp(prefix="te_retry_fake_"))
    rp.http, real_urlopen = net.http, urllib.request.urlopen
    urllib.request.urlopen = blocked
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            try:
                code = TR.run(list(argv), keys_fn=KEYS, out_dir=out, other_attempts=list(other), sleeper=lambda s: None)
            except SystemExit as e:
                code = e
    finally:
        urllib.request.urlopen = real_urlopen
    return code, out, buf.getvalue()


def log(out):
    f = out / TR.F["log"]
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def with_old_files():
    d = Path(tempfile.mkdtemp(prefix="te_retry_fake_"))
    for n in OLD_NAMES:
        (d / n).write_text(f"old content of {n}\n", encoding="utf-8")
    return d, {n: (d / n).read_bytes() for n in OLD_NAMES}


def no_key_anywhere(out):
    return all(FAKE_KEY not in p.read_text(encoding="utf-8", errors="replace") for p in out.iterdir() if p.is_file())


def main():
    real_http = rp.http
    folder_before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in TR.HERE.iterdir() if p.is_file()}
    pinned_before = {p: IC.sha(p) for p in TR.PINNED}

    # A. ok; the request body equals what the runner's RealClient.send would send for the same prompt
    d, old = with_old_files()
    net = FakeNet([ok_resp()])
    code, out, screen = go(net, out=d)
    L = log(out)
    check("A ok: exit 0, exactly 1 request, 1 log line status ok", code == 0 and net.n_posts() == 1 and [r["status"] for r in L] == ["ok"])
    post = next(c for c in net.calls if c["url"].endswith("/chat/completions"))
    ref = FakeNet([ok_resp()]); rp.http = ref.http
    rp.CFG["models"][IC.MODEL] = IC.ENTRY
    try:
        rp.RealClient(KEYS(), rp.Scrubber(KEYS().values())).send(IC.MODEL, IC.build_telugu_prompt())
    finally:
        rp.CFG["models"].pop(IC.MODEL, None); rp.http = real_http
    rpost = ref.calls[0]
    check("A request body, URL, headers and timeout identical to the runner's RealClient.send",
          post["body"] == rpost["body"] and post["url"] == rpost["url"] and post["headers"] == rpost["headers"] and post["timeout"] == rpost["timeout"])
    b = post["body"]
    check("A pin order ['primeintellect'], allow_fallbacks False; max_tokens 131072; no temperature/response_format/reasoning",
          b["provider"] == {"order": ["primeintellect"], "allow_fallbacks": False} and b["max_tokens"] == 131072
          and sorted(b) == ["max_tokens", "messages", "model", "provider"])
    check("A prompt = the earlier TE prompt (sha 5d5f8884), Telugu letters present, LF only",
          rp.sha256_bytes(b["messages"][0]["content"].encode("utf-8")) == TR.TE_PROMPT_SHA
          and any("\u0c00" <= ch <= "\u0c7f" for ch in b["messages"][0]["content"]) and "\r" not in b["messages"][0]["content"])
    check("A wall-clock start, end, seconds logged", L and L[0]["started_at"] and L[0]["ended_at"] and isinstance(L[0]["seconds"], (int, float)))
    new = sorted(p.name for p in out.iterdir() if p.name not in OLD_NAMES)
    check("A new files only: te_retry_* logs, TE_retry_raw.json, TE_retry_reply.txt",
          new == ["TE_retry_raw.json", "TE_retry_reply.txt", "te_retry_attempts.jsonl", "te_retry_calls_log.jsonl",
                  "te_retry_prompt_sha256.txt", "te_retry_spend_checks.jsonl"])
    check("A old-named files (calls_log, attempts, spend_checks, prompt_sha256, TE_failed_raw, ...) byte-identical",
          all((out / n).read_bytes() == old[n] for n in OLD_NAMES))
    check("A 1 attempt and 2 spend checks (before, after) in the new files",
          len((out / TR.F["attempts"]).read_text().splitlines()) == 1 and len((out / TR.F["spend"]).read_text().splitlines()) == 2)
    check("A fake key in no file; runner settings back to 3 models", no_key_anywhere(out) and len(rp.CFG["models"]) == 3)

    # B. 429 with Retry-After and rate-limit headers, long body containing the key -> all logged, key removed, no retry
    d, old = with_old_files()
    body = json.dumps({"error": {"message": "Provider returned error", "code": 429,
                                 "metadata": {"raw": "temporarily rate-limited upstream " + FAKE_KEY + " " + "x" * 3000,
                                              "provider_name": "PrimeIntellect"}}})
    net = FakeNet([http_error(429, body, {"Retry-After": "17", "X-RateLimit-Limit": "20", "X-RateLimit-Remaining": "0",
                                          "Content-Type": "application/json"})])
    code, out, screen = go(net, out=d)
    L = log(out)
    r = L[0] if L else {}
    check("B 429: exit 1, exactly 1 request (no retry), status rate_limited", code == 1 and net.n_posts() == 1 and r.get("status") == "rate_limited")
    check("B Retry-After header logged as raw text '17'", r.get("retry_after_header") == "17")
    check("B rate-limit headers logged (X-RateLimit-Limit 20, Remaining 0), other headers not",
          r.get("rate_limit_headers") == {"X-RateLimit-Limit": "20", "X-RateLimit-Remaining": "0"})
    eb = r.get("error_body_full") or {}
    check("B full error body logged (the 3000-char text not cut) and saved in TE_retry_failed_raw.json",
          eb.get("http_status") == 429 and "x" * 3000 in json.dumps(eb) and (out / TR.F["failed"]).exists()
          and "x" * 3000 in (out / TR.F["failed"]).read_text(encoding="utf-8"))
    check("B error time logged (error_at, started_at, ended_at, seconds)", all(k in r for k in ("error_at", "started_at", "ended_at", "seconds")))
    check("B fake key removed from the logged and saved body; old files byte-identical",
          no_key_anywhere(out) and all((out / n).read_bytes() == old[n] for n in OLD_NAMES))
    check("B spend still checked after the failure (2 spend lines)", len((out / TR.F["spend"]).read_text().splitlines()) == 2)

    # C. 429 without Retry-After -> null
    net = FakeNet([http_error(429, '{"error": {"code": 429, "message": "rate limited"}}')])
    code, out, _ = go(net)
    r = (log(out) or [{}])[0]
    check("C 429 without Retry-After: retry_after_header null, rate_limit_headers {}, 1 request",
          code == 1 and net.n_posts() == 1 and r.get("retry_after_header") is None and r.get("rate_limit_headers") == {})

    # D. 429 inside a 200 response body
    net = FakeNet([{"error": {"code": 429, "message": "Rate limit exceeded: free-models-per-day"}}])
    code, out, _ = go(net)
    r = (log(out) or [{}])[0]
    check("D 429 in a 200 body: status rate_limited, body logged, note says it came in a 200 response, 1 request",
          code == 1 and net.n_posts() == 1 and r.get("status") == "rate_limited" and r.get("error_body_full", {}).get("error", {}).get("code") == 429
          and "200 response" in r.get("note", ""))

    # E. empty reply; F. provider mismatch
    net = FakeNet([ok_resp(content="")])
    code, out, _ = go(net)
    check("E empty reply: status empty, raw saved, 1 request", code == 1 and net.n_posts() == 1 and [x["status"] for x in log(out)] == ["empty"]
          and (out / TR.F["failed"]).exists())
    net = FakeNet([ok_resp(provider="SomeOther")])
    code, out, _ = go(net)
    check("F provider mismatch: status provider_mismatch, exit 1", code == 1 and [x["status"] for x in log(out)] == ["provider_mismatch"])

    # G. spend not 0 before -> TE_RETRY_ALARM_STOP.json, no request, ALARM_STOP.json NOT created; H. spend rises after
    net = FakeNet([ok_resp()], usages=(0.01,))
    code, out, _ = go(net)
    check("G spend 0.01 before: exit 2, 0 requests, TE_RETRY_ALARM_STOP.json written, ALARM_STOP.json not",
          code == 2 and net.n_posts() == 0 and (out / TR.F["alarm"]).exists() and not (out / "ALARM_STOP.json").exists())
    net = FakeNet([ok_resp()], usages=(0, 0.002))
    code, out, _ = go(net)
    check("H spend rises after the call: exit 2, TE_RETRY_ALARM_STOP.json", code == 2 and net.n_posts() == 1 and (out / TR.F["alarm"]).exists())

    # I. endpoints not as expected
    for name, eps in [("status -5", [{**EP_OK[0], "status": -5}]), ("2 endpoints", EP_OK * 2),
                      ("price not 0", [{**EP_OK[0], "pricing": {"prompt": "0.0000001", "completion": "0"}}])]:
        net = FakeNet([ok_resp()], endpoints=eps)
        code, out, _ = go(net)
        check(f"I endpoints {name}: exit 2, 0 requests, no spend read, no files", code == 2 and net.n_posts() == 0
              and not any(c["url"].endswith("/key") for c in net.calls) and not any(out.iterdir()))

    # J. argv refusals
    for argv in [(), ("--run",), ("--i-approve",), ("--run", "--i-approve", "--x")]:
        net = FakeNet([])
        code, out, _ = go(net, argv=argv)
        check(f"J argv {list(argv)} refused, no network, no files", isinstance(code, SystemExit) and "REFUSED" in str(code)
              and not net.calls and not any(out.iterdir()))

    # K. refuse if own log / alarm files exist
    for f in (TR.F["log"], TR.F["alarm"], "ALARM_STOP.json"):
        d = Path(tempfile.mkdtemp(prefix="te_retry_fake_")); (d / f).write_text("x", encoding="utf-8")
        net = FakeNet([ok_resp()])
        code, out, _ = go(net, out=d)
        check(f"K {f} present: refused, no network call", isinstance(code, SystemExit) and "already exists" in str(code) and not net.calls)

    # L. the first run's attempts.jsonl (this model) is counted, read only
    d = Path(tempfile.mkdtemp(prefix="te_retry_other_")); att = d / "attempts.jsonl"
    att.write_text("".join(json.dumps({"t": time.time() - 100 * i, "model": IC.MODEL}) + "\n" for i in range(2)), encoding="utf-8")
    before = att.read_bytes()
    net = FakeNet([ok_resp()])
    code, out, screen = go(net, other=[att])
    check("L 2 earlier intellect attempts counted ('2/1000'); that file unchanged",
          "in the last 24 h incl. earlier files: 2/1000" in screen and att.read_bytes() == before)
    check("L default 'other attempts' include this folder's attempts.jsonl and the pilot files",
          TR.HERE / "attempts.jsonl" in TR.OTHER_ATTEMPTS and IC.PILOT / "attempts.jsonl" in TR.OTHER_ATTEMPTS)

    # M. nothing outside the temp folders changed
    rp.http = real_http
    folder_after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in TR.HERE.iterdir() if p.is_file()}
    check("M every file in intellect_check_2026-12-20/ unchanged (first-run logs included), none added",
          folder_after == folder_before)
    check("M pinned files unchanged (incl. intellect_call.py); no __pycache__ anywhere checked",
          all(IC.sha(p) == h for p, h in pinned_before.items())
          and not any((p / "__pycache__").exists() for p in (IC.PILOT, IC.ROOT / "corpus_main" / "study_config", TR.HERE, HERE)))


if __name__ == "__main__":
    main()
    n = sum(ok for _, ok in RESULTS)
    print(f"\n{n}/{len(RESULTS)} passed")
    sys.exit(0 if n == len(RESULTS) else 1)
