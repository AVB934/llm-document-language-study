"""Fake-data test for run_intellect_pilot.py. NO network: the runner's http() is replaced inside this process,
urllib's urlopen is blocked as a second guard, a fake key is used (the real key and ../.env are never read: the
test passes its own keys_fn). Waits are recorded, never slept. Every run writes into a fresh temp folder.
Run: python -I -B tests/test_run_intellect_pilot.py
"""
import contextlib, email.message, hashlib, io, json, os, re, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run_intellect_pilot as RP      # noqa: E402
rp, IC = RP.rp, RP.IC

FAKE_KEY = "sk-or-v1-FAKEKEYFORTESTONLY0123456789abcdef"
FAKE_LABEL = "sk-or-v1-FAK...LABELTEXT"
KEYS = lambda: {"OPENROUTER_API_KEY": FAKE_KEY}
REPLY = ("Score: 15/20\nCompany and products: 3/4\nTarget market and customers: 3/4\nCompetition: 3/4\n"
         "Strategy and growth plans: 3/4\nFinancial summary: 3/4\nProblems:\n1. \"A sentence.\" - A problem.\n")
EP_OK = [{"provider_name": "PrimeIntellect", "status": 0, "pricing": {"prompt": "0", "completion": "0"},
          "max_completion_tokens": 131072, "tag": "primeintellect"}]
RESULTS = []
MODEL = RP.MODEL


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def ok_resp(provider="PrimeIntellect", content=REPLY, finish="stop"):
    return {"model": MODEL, "provider": provider,
            "choices": [{"message": {"content": content, "reasoning": "fake thinking"}, "finish_reason": finish,
                         "native_finish_reason": finish}],
            "usage": {"prompt_tokens": 2600, "completion_tokens": 900, "total_tokens": 3500, "cost": 0,
                      "completion_tokens_details": {"reasoning_tokens": 700}}}


def http_error(code, body, headers=None):
    h = email.message.Message()
    for k, v in (headers or {}).items():
        h[k] = v
    return urllib.error.HTTPError("https://openrouter.ai/api/v1/chat/completions", code, "err", h, io.BytesIO(body.encode("utf-8")))


def e429(ra=None):
    body = json.dumps({"error": {"message": "Provider returned error", "code": 429,
                                 "metadata": {"raw": "temporarily rate-limited upstream " + FAKE_KEY}}})
    return http_error(429, body, {"Retry-After": ra} if ra is not None else None)


class FakeNet:
    """script: {post_number (1-based): response or exception}; any other post gets ok_resp()."""
    def __init__(self, script=None, usages=None, endpoints=EP_OK, crash_at=None):
        self.script, self.usages, self.endpoints, self.crash_at = dict(script or {}), list(usages or []), endpoints, crash_at
        self.calls, self.n = [], 0

    def http(self, method, url, headers, body=None, timeout=60):
        self.calls.append({"method": method, "url": url, "headers": dict(headers), "body": body, "timeout": timeout})
        if url.endswith("/endpoints"):
            return {"data": {"endpoints": self.endpoints}}
        if url.endswith("/key"):
            u = self.usages.pop(0) if self.usages else 0
            return {"data": {"usage": u, "usage_daily": u, "limit": 15, "limit_remaining": 15, "is_free_tier": False,
                             "label": FAKE_LABEL, "free_model_daily_requests": 7}}
        if url.endswith("/chat/completions"):
            self.n += 1
            if self.crash_at == self.n:
                raise SystemExit("simulated crash / power loss")
            nxt = self.script.get(self.n, None)
            if nxt is None:
                return ok_resp()
            if isinstance(nxt, Exception):
                raise nxt
            return nxt
        raise AssertionError("unexpected url " + url)

    def posts(self):
        return [c for c in self.calls if c["url"].endswith("/chat/completions")]

    def n_key(self):
        return sum(c["url"].endswith("/key") for c in self.calls)


def blocked(*a, **k):
    raise AssertionError("NETWORK BLOCKED in test")


def go(net, argv=("--run", "--i-approve"), folder=None, other=()):
    folder = Path(folder or tempfile.mkdtemp(prefix="intellect_pilot_fake_"))
    rp.http, real = net.http, urllib.request.urlopen
    urllib.request.urlopen = blocked
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            try:
                code = RP.run(list(argv), folder=folder, keys_fn=KEYS, other_attempts=list(other),
                              sleeper=lambda s: None, time_scale=0.0, per_minute=10 ** 6)
            except SystemExit as e:
                code = e
    finally:
        urllib.request.urlopen = real
    return code, folder, buf.getvalue()


def lines(folder, name):
    f = folder / name
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def waits(screen):
    m = re.search(r"\(seconds: (\[.*?\])\)", screen)
    return json.loads(m.group(1)) if m else None


def no_secret(folder):
    return all(FAKE_KEY not in p.read_text(encoding="utf-8", errors="replace") and "LABELTEXT" not in p.read_text(encoding="utf-8", errors="replace")
               for p in folder.iterdir() if p.is_file())


def other_file(n, model="z-ai/glm-5.3:free"):
    d = Path(tempfile.mkdtemp(prefix="other_att_")); f = d / "attempts.jsonl"
    now = time.time()
    f.write_text("".join(json.dumps({"t": now - 10 - i, "model": model, "kind": "first"}) + "\n" for i in range(n)), encoding="utf-8")
    return f


def snapshot(paths):
    out = {}
    for base in paths:
        for p in sorted(Path(base).rglob("*")) if Path(base).is_dir() else [Path(base)]:
            if p.is_file() and p.name != ".env":
                out[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def main():
    real_http = rp.http
    watch = [RP.PILOT, RP.CHECK, RP.FREEZE_CSV, RP.PARSER, RP.ROOT / "corpus_main" / "study_config",
             RP.ROOT / "judge_2026-12-17" / "judge_pilot_run1" / "attempts.jsonl"]
    before = snapshot(watch)
    frozen = RP.frozen_prompt_hashes()

    # A. full run: 120 calls, each once, order = seed 20261220, frozen prompts, pin, no temperature
    net = FakeNet()
    code, f, screen = go(net)
    L = lines(f, "calls.jsonl")
    keys = [r["key"] for r in L]
    check("A exit 0, 120 requests, 120 ok lines, 120 distinct keys", code == 0 and len(net.posts()) == 120
          and [r["status"] for r in L] == ["ok"] * 120 and len(set(keys)) == 120)
    want = RP.planned_calls()
    order = json.loads((f / "run_order.json").read_text(encoding="utf-8"))
    check("A run_order.json: seed 20261220, 120 calls, calls sent in that order",
          order["seed"] == 20261220 and order["n"] == 120 and keys == [f"{c['doc']}|{MODEL}|{c['replica']}" for c in want])
    check("A all 24 documents x replicas 1..5 covered", {(r["doc"], r["replica"]) for r in L} == {(d, k) for d in RP.DOCS for k in range(1, 6)})
    check("A every prompt hash equals the frozen record (24 docs)",
          len(frozen) == 24 and all(r["prompt_sha256"] == frozen[r["doc"]] for r in L))
    bodies = [p["body"] for p in net.posts()]
    check("A request body: model, user message, max_tokens 131072, pin primeintellect, no fallbacks, nothing else",
          all(sorted(b) == ["max_tokens", "messages", "model", "provider"] and b["model"] == MODEL and b["max_tokens"] == 131072
              and b["provider"] == {"order": ["primeintellect"], "allow_fallbacks": False} for b in bodies))
    check("A request timeout = 1800 s (runner setting) on every model request", all(p["timeout"] == 1800 for p in net.posts()))
    check("A only the OpenRouter key header is sent; no Gemini endpoint touched",
          all(p["headers"] == {"Authorization": "Bearer " + FAKE_KEY} for p in net.posts())
          and not any("googleapis" in c["url"] for c in net.calls))
    sp = lines(f, "spend_checks.jsonl")
    check("A spend read 6 times: before, after 25/50/75/100 calls, after", [s["when"] for s in sp][0] == "before"
          and [s["when"] for s in sp][-1] == "after" and len(sp) == 6 and net.n_key() == 6)
    check("A free_model_daily_requests logged (7); label never kept", all(s.get("free_model_daily_requests") == 7 and "label" not in s for s in sp))
    check("A 120 attempts lines; files only: calls, attempts, spend_checks, run_order",
          len(lines(f, "attempts.jsonl")) == 120 and sorted(p.name for p in f.iterdir()) ==
          ["attempts.jsonl", "calls.jsonl", "run_order.json", "spend_checks.jsonl"])
    check("A fake key and label text in no file; runner settings back to its 3 models", no_secret(f) and len(rp.CFG["models"]) == 3)
    code2, f, _ = go(FakeNet(), folder=f)
    check("A2 rerun of a finished run: 0 requests, exit 0", code2 == 0 and len(lines(f, "calls.jsonl")) == 120)

    # B. crash half way, then resume: no repeat, no skip, no second ok
    net = FakeNet(crash_at=51)
    code, f, _ = go(net)
    L1 = lines(f, "calls.jsonl")
    check("B crash at request 51: 50 ok lines, 51 attempts recorded", len(L1) == 50 and len(lines(f, "attempts.jsonl")) == 51)
    net2 = FakeNet()
    code, f, _ = go(net2, folder=f)
    L2 = lines(f, "calls.jsonl")
    k1, k2 = {r["key"] for r in L1}, [r["key"] for r in L2[50:]]
    check("B resume: 70 requests, 120 ok in total, each key once, none of the first 50 re-sent",
          code == 0 and len(net2.posts()) == 70 and len(L2) == 120 and len({r["key"] for r in L2}) == 120 and not (k1 & set(k2)))
    check("B the call in flight at the crash (order 51) is the first one sent on resume",
          k2[0] == f"{want[50]['doc']}|{MODEL}|{want[50]['replica']}")

    # C. 429 Retry-After 1 -> runner back-off is used (max(RA, back-off))
    net = FakeNet({1: e429("1"), 2: e429("1"), 3: ok_resp()})
    code, f, screen = go(net)
    check("C 429 (RA 1), 429 (RA 1), ok: waits [30, 60], call ok, exit 0", code == 0 and waits(screen) == [30, 60]
          and len(net.posts()) == 122)
    net = FakeNet({1: e429("45")})
    code, f, screen = go(net)
    check("C2 429 with RA 45: wait 45 (RA above back-off 30)", code == 0 and waits(screen) == [45])
    net = FakeNet({1: {"error": {"code": 429, "message": "Rate limit exceeded"}}})
    code, f, screen = go(net)
    check("C3 429 inside a 200 body (no Retry-After): wait 30", code == 0 and waits(screen) == [30])

    # D. 9 x 429 on one call -> 8 waits then the queue stops; call stays left; resume sends it
    net = FakeNet({i: e429("1") for i in range(1, 10)})
    code, f, screen = go(net)
    L = lines(f, "calls.jsonl")
    check("D nine 429s: 9 requests, waits [30,60,120,240,480,900,900,900], status rate_limited_stop, exit 1",
          code == 1 and len(net.posts()) == 9 and waits(screen) == [30, 60, 120, 240, 480, 900, 900, 900]
          and [r["status"] for r in L] == ["rate_limited_stop"] and "STOPPED" in screen)
    check("D the 9 failed attempts kept with error bodies (key removed)", len(L[0]["failed_attempts"]) == 9 and no_secret(f))
    net2 = FakeNet()
    code, f, _ = go(net2, folder=f)
    check("D resume: the stopped call is sent again; 120 ok", code == 0 and len(net2.posts()) == 120
          and sum(r["status"] == "ok" for r in lines(f, "calls.jsonl")) == 120)

    # E. Retry-After above 900 -> no wait, stop, retry_after_too_long logged with the value
    net = FakeNet({1: e429("901")})
    code, f, screen = go(net)
    ev = lines(f, "stop_events.jsonl")
    check("E Retry-After 901: 1 request, no wait, exit 1, stop_events retry_after_too_long value 901, call left",
          code == 1 and len(net.posts()) == 1 and waits(screen) == [] and len(ev) == 1
          and ev[0]["stop_reason"] == "retry_after_too_long" and ev[0]["retry_after_value"] == 901
          and lines(f, "calls.jsonl") == [] and "retry_after_too_long" in screen and no_secret(f))
    net = FakeNet({1: e429("900")})
    code, f, screen = go(net)
    check("E2 Retry-After exactly 900: waits 900, not a stop", code == 0 and waits(screen) == [900])

    # F. daily limit
    net = FakeNet()
    code, f, screen = go(net, other=[other_file(881)])
    check("F 881 free attempts in 24 h: 881 + 120 > 1000 -> refused, 0 requests, exit 2",
          code == 2 and len(net.posts()) == 0 and "REFUSED" in screen)
    net = FakeNet({1: e429("1")})
    code, f, screen = go(net, other=[other_file(880)])
    check("F2 880 + 1 extra 429 attempt: stops at 1000 instead of waiting; 119 ok, 1 left, exit 1",
          code == 1 and len(net.posts()) == 120 and sum(r["status"] == "ok" for r in lines(f, "calls.jsonl")) == 119
          and "daily limit 1000 reached" in screen)
    net = FakeNet()
    code, f, screen = go(net, other=[other_file(500, model="google/gemma-4-31b-it"), other_file(50)])
    check("F3 only ':free' attempts count (500 non-free ignored, 50 free counted)", code == 0 and "(local files): 50/1000" in screen)

    # G. spend
    net = FakeNet(usages=[0.01])
    code, f, _ = go(net)
    check("G spend 0.01 before: 0 requests, ALARM_STOP.json, exit 2", code == 2 and len(net.posts()) == 0 and (f / "ALARM_STOP.json").exists())
    net = FakeNet(usages=[0, 0.002])
    code, f, _ = go(net)
    check("G2 spend rises at the 25-call check: stops (25 requests), alarm, exit 2",
          code == 2 and len(net.posts()) == 25 and (f / "ALARM_STOP.json").exists())
    net = FakeNet()
    code, f, _ = go(net, folder=f)
    check("G3 restart with ALARM_STOP.json present: refused, no network", isinstance(code, SystemExit) and "ALARM_STOP" in str(code) and not net.calls)

    # H. empty, errors, mismatch, cut-off
    net = FakeNet({1: ok_resp(content=""), 2: ok_resp(content="")})
    code, f, screen = go(net)
    L = lines(f, "calls.jsonl")
    check("H empty twice: retried once (20 s pause), status empty, the rest ok, exit 1",
          code == 1 and L[0]["status"] == "empty" and waits(screen) == [20] and sum(r["status"] == "ok" for r in L) == 119)
    net2 = FakeNet()
    code, f2, _ = go(net2, folder=f)
    check("H2 restart without --retry-failed: the empty call is NOT re-sent (0 requests)", len(net2.posts()) == 0)
    net3 = FakeNet()
    code, f3, _ = go(net3, argv=("--run", "--i-approve", "--retry-failed"), folder=f)
    check("H3 --retry-failed: exactly that call re-sent; 120 ok", len(net3.posts()) == 1
          and sum(r["status"] == "ok" for r in lines(f, "calls.jsonl")) == 120)
    err = lambda: http_error(500, '{"error": {"code": 500, "message": "internal"}}')
    net = FakeNet({i: err() for i in range(1, 7)})
    code, f, screen = go(net)
    check("H4 three calls fail twice each: queue stops after 3 failed in a row (6 requests), exit 1",
          code == 1 and len(net.posts()) == 6 and [r["status"] for r in lines(f, "calls.jsonl")] == ["failed"] * 3 and "STOPPED" in screen)
    net = FakeNet({1: ok_resp(provider="SomeOther")})
    code, f, _ = go(net)
    check("H5 provider mismatch: stop after 1 request, status provider_mismatch",
          code == 1 and len(net.posts()) == 1 and [r["status"] for r in lines(f, "calls.jsonl")] == ["provider_mismatch"])
    net = FakeNet({1: ok_resp(finish="length")})
    code, f, _ = go(net)
    L = lines(f, "calls.jsonl")
    check("H6 cut-off reply (finish length): runner logs it ok with finish_reason length (parse script counts it failed)",
          code == 0 and L[0]["status"] == "ok" and L[0]["finish_reason"] == "length")
    net2 = FakeNet()
    go(net2, argv=("--run", "--i-approve", "--retry-failed"), folder=f)
    check("H7 cut-off reply never re-sent, not even with --retry-failed", len(net2.posts()) == 0)

    # I. endpoint, pins, argv, --check, --status
    net = FakeNet(endpoints=[{**EP_OK[0], "status": -2}])
    code, f, _ = go(net)
    check("I endpoint status -2: exit 2, 0 requests, no key read, no files", code == 2 and not net.posts() and net.n_key() == 0 and not any(f.iterdir()))
    saved = dict(RP.PINNED)
    RP.PINNED[RP.PARSER] = "0" * 64
    net = FakeNet()
    code, f, _ = go(net)
    RP.PINNED.clear(); RP.PINNED.update(saved)
    check("I pinned hash differs: refused, no network", isinstance(code, SystemExit) and "pinned" in str(code) and not net.calls)
    for argv in [(), ("--run",), ("--i-approve",), ("--retry-failed",), ("--check", "--i-approve"), ("--run", "--check", "--i-approve"), ("--x",)]:
        net = FakeNet()
        code, f, _ = go(net, argv=argv)
        check(f"I argv {list(argv)} refused, no network, no files", isinstance(code, SystemExit) and "REFUSED" in str(code)
              and not net.calls and not any(f.iterdir()))
    net = FakeNet()
    code, f, screen = go(net, argv=("--check",))
    check("I --check: 0 model requests, only endpoints + key GETs, exit 0, no run_order/calls files",
          code == 0 and not net.posts() and all(c["method"] == "GET" for c in net.calls) and net.n_key() == 1
          and sorted(p.name for p in f.iterdir()) == ["spend_checks.jsonl"] and "no model call made" in screen)
    code, f, screen = go(FakeNet(crash_at=11))
    net = FakeNet()
    code, f, screen = go(net, argv=("--status",), folder=f)
    check("I --status: offline, 'done 10 | failed 0 | left 110'", code == 0 and not net.calls and "done 10 | failed 0 | left 110" in screen)

    # J. key loading: only OPENROUTER_API_KEY
    d = Path(tempfile.mkdtemp(prefix="envtest_")); env = d / "fake.env"
    env.write_text("GEMINI_API_KEY=AIzaFAKEGEMINI000000000000000000000000\nOPENROUTER_API_KEY=\"sk-or-v1-FROMFILE\"\nOTHER=x\n", encoding="utf-8")
    had = os.environ.pop("OPENROUTER_API_KEY", None)
    try:
        k = RP.load_openrouter_key(env)
    finally:
        if had is not None:
            os.environ["OPENROUTER_API_KEY"] = had
    check("J key loader returns only OPENROUTER_API_KEY (from the file); no Gemini key", k == {"OPENROUTER_API_KEY": "sk-or-v1-FROMFILE"})
    net = FakeNet()
    rp.http = net.http
    try:
        RP.run(["--run", "--i-approve"], folder=tempfile.mkdtemp(), keys_fn=lambda: {"OPENROUTER_API_KEY": FAKE_KEY, "GEMINI_API_KEY": "x"},
               other_attempts=[], sleeper=lambda s: None, time_scale=0.0, per_minute=10 ** 6)
        refused = False
    except SystemExit as e:
        refused = "exactly OPENROUTER_API_KEY" in str(e)
    check("J a Gemini key handed in is refused before any model request", refused and not net.posts())

    # K. originals unchanged
    rp.http = real_http
    after = snapshot(watch)
    check("K pilot5_english_free/, intellect_check_2026-12-20/, freeze csv, parser, study_config/, judge attempts unchanged",
          after == before)
    check("K no __pycache__ in pilot5_english_free, study_config, intellect_check, the new folder, tests",
          not any((p / "__pycache__").exists() for p in (RP.PILOT, RP.ROOT / "corpus_main" / "study_config", RP.CHECK, RP.HERE, HERE)))


if __name__ == "__main__":
    main()
    n = sum(ok for _, ok in RESULTS)
    print(f"\n{n}/{len(RESULTS)} passed")
    sys.exit(0 if n == len(RESULTS) else 1)
