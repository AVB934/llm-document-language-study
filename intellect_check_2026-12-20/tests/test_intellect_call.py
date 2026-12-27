"""Fake-client test for intellect_call.py. NO network: the runner's http() is replaced by a fake inside this process
only (run_pilot.py on disk is not changed), and urllib's urlopen is blocked as a second guard. A fake key is used;
the real key and ../.env are never read. Every run writes into a fresh temp folder, never into the project.
Run: python -I -B tests/test_intellect_call.py
"""
import contextlib, email.message, io, json, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import intellect_call as IC          # noqa: E402
rp = IC.rp

FAKE_KEY = "sk-or-v1-FAKEKEYFORTESTONLY0123456789abcdef"
KEYS = lambda: {"OPENROUTER_API_KEY": FAKE_KEY, "GEMINI_API_KEY": ""}
REPLY = ("Score: 15/20\nCompany and products: 3/4\nTarget market and customers: 3/4\nCompetition: 3/4\n"
         "Strategy and growth plans: 3/4\nFinancial summary: 3/4\nProblems:\n1. A sentence. - A problem.\n")
EP_OK = [{"provider_name": "PrimeIntellect", "status": 0, "pricing": {"prompt": "0", "completion": "0"},
          "max_completion_tokens": 131072}]
RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def ok_resp(provider="PrimeIntellect", model=IC.MODEL, content=REPLY):
    return {"model": model, "provider": provider,
            "choices": [{"message": {"content": content, "reasoning": "fake thinking"}, "finish_reason": "stop",
                         "native_finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1500, "completion_tokens": 900, "total_tokens": 2400, "cost": 0,
                      "completion_tokens_details": {"reasoning_tokens": 700}}}


def http_error(code, body):
    return urllib.error.HTTPError("https://openrouter.ai/api/v1/chat/completions", code, "err",
                                  email.message.Message(), io.BytesIO(body.encode("utf-8")))


class FakeNet:
    def __init__(self, posts, usages=(0, 0, 0), endpoints=EP_OK):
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
    out = Path(out or tempfile.mkdtemp(prefix="intellect_fake_"))
    rp.http, real_urlopen = net.http, urllib.request.urlopen
    urllib.request.urlopen = blocked
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            try:
                code = IC.run(list(argv), keys_fn=KEYS, out_dir=out, other_attempts=list(other), sleeper=lambda s: None)
            except SystemExit as e:
                code = e
    finally:
        urllib.request.urlopen = real_urlopen
    return code, out, buf.getvalue()


def log(out):
    f = out / "calls_log.jsonl"
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def no_key_anywhere(out):
    return all(FAKE_KEY not in p.read_text(encoding="utf-8", errors="replace") for p in out.iterdir() if p.is_file())


def main():
    pinned_before = {p: IC.sha(p) for p in IC.PINNED}
    real_http = rp.http

    # A. both calls ok
    net = FakeNet([ok_resp(), ok_resp()])
    code, out, screen = go(net)
    L = log(out)
    check("A both ok: exit 0, exactly 2 requests, 2 log lines status ok", code == 0 and net.n_posts() == 2 and [r["status"] for r in L] == ["ok", "ok"])
    posts = [c for c in net.calls if c["url"].endswith("/chat/completions")]
    b = posts[0]["body"]
    check("A request body keys are exactly model, messages, max_tokens, provider", sorted(b) == ["max_tokens", "messages", "model", "provider"])
    check("A model = prime-intellect/intellect-4:free, max_tokens 131072", b["model"] == IC.MODEL and b["max_tokens"] == 131072)
    check("A provider pinned: order ['primeintellect'], allow_fallbacks False", b["provider"] == {"order": ["primeintellect"], "allow_fallbacks": False})
    check("A no temperature, no response_format, no reasoning sent", not any(k in b for k in ("temperature", "response_format", "reasoning", "top_p")))
    check("A one user message; EN prompt has no Telugu, TE prompt has Telugu letters; both LF",
          len(b["messages"]) == 1 and b["messages"][0]["role"] == "user"
          and not any("\u0c00" <= ch <= "\u0c7f" for ch in posts[0]["body"]["messages"][0]["content"])
          and any("\u0c00" <= ch <= "\u0c7f" for ch in posts[1]["body"]["messages"][0]["content"])
          and all("\r" not in p["body"]["messages"][0]["content"] for p in posts))
    check("A key sent only in the Authorization header of POST and /key; endpoints page fetched without a key",
          all(c["headers"].get("Authorization") == "Bearer " + FAKE_KEY for c in net.calls if not c["url"].endswith("/endpoints"))
          and all(not c["headers"] for c in net.calls if c["url"].endswith("/endpoints")))
    check("A endpoints page = /models/prime-intellect/intellect-4:free/endpoints",
          net.calls[0]["url"] == "https://openrouter.ai/api/v1/models/prime-intellect/intellect-4:free/endpoints")
    check("A wall-clock per call logged: started_at, ended_at, seconds (number >= 0)",
          all(r["started_at"] and r["ended_at"] and isinstance(r["seconds"], (int, float)) and r["seconds"] >= 0 for r in L))
    check("A log has provider, model_returned, tokens, finish reason, reasoning length",
          all(r["provider"] == "PrimeIntellect" and r["model_returned"] == IC.MODEL and r["tokens_in"] == 1500
              and r["tokens_thinking"] == 700 and r["finish_reason"] == "stop" and r["reasoning_chars"] == 13 for r in L))
    files = sorted(p.name for p in out.iterdir())
    check("A files: prompt_sha256, attempts, calls_log, spend_checks, EN/TE raw + reply, nothing else",
          files == ["EN_raw.json", "EN_reply.txt", "TE_raw.json", "TE_reply.txt", "attempts.jsonl", "calls_log.jsonl",
                    "prompt_sha256.txt", "spend_checks.jsonl"])
    check("A reply text saved as returned", (out / "EN_reply.txt").read_text(encoding="utf-8") == REPLY)
    check("A 2 attempts written, 3 spend checks (before, after EN, after TE)",
          len((out / "attempts.jsonl").read_text().splitlines()) == 2 and len((out / "spend_checks.jsonl").read_text().splitlines()) == 3)
    check("A fake key appears in no written file", no_key_anywhere(out))
    check("A runner settings back to 3 models after the run", len(rp.CFG["models"]) == 3 and IC.MODEL not in rp.CFG["models"])

    # B. call 1 HTTP 429 -> logged, raw saved, no call 2 (and the key in the error body is removed)
    net = FakeNet([http_error(429, json.dumps({"error": {"message": "rate limited " + FAKE_KEY}}))])
    code, out, _ = go(net)
    L = log(out)
    check("B 429 on call 1: exit 1, 1 request, status rate_limited, EN_failed_raw.json, no TE",
          code == 1 and net.n_posts() == 1 and [r["status"] for r in L] == ["rate_limited"]
          and (out / "EN_failed_raw.json").exists() and not (out / "TE_raw.json").exists())
    check("B failed call also has started_at, ended_at, seconds", L and all(k in L[0] for k in ("started_at", "ended_at", "seconds")))
    check("B fake key removed from the saved error body", no_key_anywhere(out))

    # C. call 1 empty reply with reasoning -> status empty, raw saved, no call 2
    net = FakeNet([ok_resp(content="")])
    code, out, _ = go(net)
    L = log(out)
    check("C empty reply: exit 1, 1 request, status empty, empty_reply_but_reasoning True, raw saved",
          code == 1 and net.n_posts() == 1 and [r["status"] for r in L] == ["empty"]
          and L[0]["empty_reply_but_reasoning"] is True and (out / "EN_failed_raw.json").exists())

    # D. call 1 served by another provider -> provider_mismatch, no call 2
    net = FakeNet([ok_resp(provider="SomeOther")])
    code, out, screen = go(net)
    check("D provider mismatch: exit 1, 1 request, status provider_mismatch, no TE",
          code == 1 and net.n_posts() == 1 and [r["status"] for r in log(out)] == ["provider_mismatch"] and "MISMATCH" in screen)

    # E. call 2 fails with HTTP 500 -> 2 requests, TE failed
    net = FakeNet([ok_resp(), http_error(500, '{"error": {"message": "server error"}}')])
    code, out, _ = go(net)
    check("E call 2 HTTP 500: exit 1, 2 requests, statuses ok / failed, TE_failed_raw.json",
          code == 1 and net.n_posts() == 2 and [r["status"] for r in log(out)] == ["ok", "failed"] and (out / "TE_failed_raw.json").exists())

    # F. spend not 0 before -> alarm, no request
    net = FakeNet([ok_resp(), ok_resp()], usages=(0.01,))
    code, out, _ = go(net)
    check("F spend 0.01 before: exit 2, 0 requests, ALARM_STOP.json", code == 2 and net.n_posts() == 0 and (out / "ALARM_STOP.json").exists())

    # G. spend rises after call 1 -> alarm, no call 2
    net = FakeNet([ok_resp(), ok_resp()], usages=(0, 0.002))
    code, out, _ = go(net)
    check("G spend rises after call 1: exit 2, 1 request, ALARM_STOP.json", code == 2 and net.n_posts() == 1 and (out / "ALARM_STOP.json").exists())

    # H. endpoints not as expected -> no request, no key read
    for name, eps in [("status -5", [{**EP_OK[0], "status": -5}]), ("2 endpoints", EP_OK * 2),
                      ("price not 0", [{**EP_OK[0], "pricing": {"prompt": "0.0000001", "completion": "0"}}]),
                      ("other provider", [{**EP_OK[0], "provider_name": "Other"}])]:
        net = FakeNet([ok_resp()], endpoints=eps)
        code, out, _ = go(net)
        check(f"H endpoints {name}: exit 2, 0 requests, no spend read, no files", code == 2 and net.n_posts() == 0
              and not any(c["url"].endswith("/key") for c in net.calls) and not any(out.iterdir()))

    # I. refused without --run --i-approve
    for argv in [(), ("--run",), ("--i-approve",), ("--run", "--i-approve", "--extra")]:
        net = FakeNet([])
        code, out, _ = go(net, argv=argv)
        check(f"I argv {list(argv)} refused: no network call, no files", isinstance(code, SystemExit) and "REFUSED" in str(code)
              and not net.calls and not any(out.iterdir()))

    # J. refused when calls_log.jsonl / ALARM_STOP.json exists
    for f in ("calls_log.jsonl", "ALARM_STOP.json"):
        d = Path(tempfile.mkdtemp(prefix="intellect_fake_")); (d / f).write_text("x", encoding="utf-8")
        net = FakeNet([ok_resp()])
        code, out, _ = go(net, out=d)
        check(f"J {f} present: refused, no network call", isinstance(code, SystemExit) and "already exists" in str(code) and not net.calls)

    # K. pilot attempts of the last 24 h are counted (read only)
    d = Path(tempfile.mkdtemp(prefix="intellect_other_")); other = d / "attempts.jsonl"
    t = time.time()
    other.write_text("".join(json.dumps({"t": t - 60 * i, "model": "nvidia/nemotron-3-ultra-550b-a55b:free"}) + "\n" for i in range(3))
                     + json.dumps({"t": t - 90000, "model": "nvidia/nemotron-3-ultra-550b-a55b:free"}) + "\n", encoding="utf-8")
    before = other.read_bytes()
    net = FakeNet([ok_resp(), ok_resp()])
    code, out, screen = go(net, other=[other])
    check("K 3 recent pilot attempts counted (the 25 h old one not): '3/1000' before calls; file unchanged",
          "attempts in the last 24 h incl. pilot files: 3/1000" in screen and other.read_bytes() == before)

    # L. nothing outside the temp folders changed
    rp.http = real_http
    check("L pinned files (run_pilot.py, run_config.json, study_config, DOC-01, Telugu) unchanged",
          all(IC.sha(p) == h for p, h in pinned_before.items()))
    check("L no __pycache__ in pilot5_english_free/, study_config/ or intellect_check_2026-12-20/",
          not any((p / "__pycache__").exists() for p in (IC.PILOT, IC.ROOT / "corpus_main" / "study_config", IC.HERE, HERE)))


if __name__ == "__main__":
    main()
    n = sum(ok for _, ok in RESULTS)
    print(f"\n{n}/{len(RESULTS)} passed")
    sys.exit(0 if n == len(RESULTS) else 1)
