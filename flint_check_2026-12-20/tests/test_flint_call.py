"""Fake-client test for flint_call.py. NO network: the runner's http() is replaced inside this process only, urllib's
urlopen is blocked as a second guard, and a fake key is used (the real key and ../.env are never read).
Waits are recorded, not slept. Every run writes into a fresh temp folder.
Run: python -I -B tests/test_flint_call.py
"""
import contextlib, email.message, hashlib, io, json, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import flint_call as FC    # noqa: E402
rp, IC = FC.rp, FC.IC

FAKE_KEY = "sk-or-v1-FAKEKEYFORTESTONLY0123456789abcdef"
KEYS = lambda: {"OPENROUTER_API_KEY": FAKE_KEY}
REPLY = ("Score: 15/20\nCompany and products: 3/4\nTarget market and customers: 3/4\nCompetition: 3/4\n"
         "Strategy and growth plans: 3/4\nFinancial summary: 3/4\nProblems:\n1. A copied sentence. - A problem.\n")
EP = {"provider_name": "Recursive", "status": 0, "pricing": {"prompt": "0", "completion": "0"},
      "max_completion_tokens": 235929}
RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def ok_resp(provider="Recursive", content=REPLY, extra=""):
    return {"model": FC.MODEL, "provider": provider, "id": "gen-" + extra,
            "choices": [{"message": {"content": content, "reasoning": "fake thinking"}, "finish_reason": "stop",
                         "native_finish_reason": "stop"}],
            "usage": {"prompt_tokens": 2600, "completion_tokens": 900, "total_tokens": 3500, "cost": 0,
                      "completion_tokens_details": {"reasoning_tokens": 700}}}


def http_error(code, body, headers=None):
    h = email.message.Message()
    for k, v in (headers or {}).items():
        h[k] = v
    return urllib.error.HTTPError("https://openrouter.ai/api/v1/chat/completions", code, "err", h, io.BytesIO(body.encode("utf-8")))


def e429(retry_after=None, extra="", more_headers=None):
    body = json.dumps({"error": {"message": "Provider returned error", "code": 429,
                                 "metadata": {"raw": "temporarily rate-limited upstream " + extra, "provider_name": "Recursive"}}})
    h = {"Retry-After": retry_after} if retry_after is not None else {}
    h.update(more_headers or {})
    return http_error(429, body, h)


class FakeNet:
    def __init__(self, posts, usages=None, endpoints=(EP,), key_extra=None):
        self.posts, self.endpoints, self.calls = list(posts), list(endpoints), []
        self.usages = list(usages) if usages is not None else None
        self.key_extra = key_extra or {}

    def http(self, method, url, headers, body=None, timeout=60):
        self.calls.append({"method": method, "url": url, "headers": dict(headers), "body": body, "timeout": timeout})
        if url.endswith("/endpoints"):
            return {"data": {"endpoints": self.endpoints}}
        if url.endswith("/key"):
            u = self.usages.pop(0) if self.usages else 0
            return {"data": {"usage": u, "usage_daily": u, "limit": None, "label": "sk-or-v1-abc...LABELSECRET",
                             "free_model_daily_requests": {"used": 5, "limit": 1000, "remaining": 995, "note": "x"},
                             **self.key_extra}}
        if url.endswith("/chat/completions"):
            nxt = self.posts.pop(0)
            if isinstance(nxt, Exception):
                raise nxt
            return nxt
        raise AssertionError("unexpected url " + url)

    def posts_sent(self):
        return [c for c in self.calls if c["url"].endswith("/chat/completions")]

    def order(self):
        return "".join("E" if c["url"].endswith("/endpoints") else "K" if c["url"].endswith("/key") else "P" for c in self.calls)


def blocked(*a, **k):
    raise AssertionError("NETWORK BLOCKED in test")


def go(net, argv=("--run", "--i-approve"), out=None, other=(), pinned=None):
    out = Path(out or tempfile.mkdtemp(prefix="flint_fake_"))
    sleeps = []
    rp.http, real_urlopen = net.http, urllib.request.urlopen
    urllib.request.urlopen = blocked
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            try:
                code = FC.run(list(argv), keys_fn=KEYS, out_dir=out, other_attempts=list(other),
                              sleeper=sleeps.append, pinned=pinned)
            except SystemExit as e:
                code = e
    finally:
        urllib.request.urlopen = real_urlopen
    return code, out, sleeps, buf.getvalue()


def log(out):
    f = out / FC.F["log"]
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def spend_lines(out):
    f = out / FC.F["spend"]
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def refused(code, text):
    return isinstance(code, SystemExit) and text in str(code)


def clean(out, screen, secrets=(FAKE_KEY, "LABELSECRET")):
    files = [p.read_text(encoding="utf-8", errors="replace") for p in out.iterdir() if p.is_file()]
    return all(s not in t for s in secrets for t in files + [screen])


def bodies(net):
    return [c["body"] for c in net.posts_sent()]


def main():
    real_http = rp.http
    check_folder = FC.CHECK
    check_before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in check_folder.rglob("*") if p.is_file()}
    own_before = sorted(p.name for p in FC.HERE.iterdir())
    pinned_before = {p: IC.sha(p) for p in FC.PINNED}

    # 1. both ok
    net = FakeNet([ok_resp(), ok_resp()])
    code, out, sleeps, screen = go(net)
    L = log(out); B = bodies(net)
    check("1 both ok: exit 0, 2 requests, statuses ok/ok, order E K P K P K", code == 0 and len(B) == 2
          and [r["status"] for r in L] == ["ok", "ok"] and net.order() == "EKPKPK" and sleeps == [])
    check("1 request body has ONLY model, messages, max_tokens, provider (no temperature/response_format/reasoning)",
          all(sorted(b) == ["max_tokens", "messages", "model", "provider"] for b in B))
    check("1 pin: provider order ['recursive'], allow_fallbacks False; model flint free; max_tokens 235929",
          all(b["provider"] == {"order": ["recursive"], "allow_fallbacks": False} and b["model"] == "recursive/flint-v1.1:free"
              and b["max_tokens"] == 235929 for b in B))
    check("1 prompts: EN sha f490187a, TE sha 5d5f8884 (the intellect test's), LF only, DOC-01",
          [rp.sha256_bytes(b["messages"][0]["content"].encode("utf-8"))[:8] for b in B] == ["f490187a", "5d5f8884"]
          and all("\r" not in b["messages"][0]["content"] for b in B) and all(r["doc"] == "DOC-01" for r in L))
    check("1 per-call timeout = run_config request_timeout_seconds (1800) on every model request",
          all(c["timeout"] == 1800 for c in net.posts_sent()) and rp.CFG["request_timeout_seconds"] == 1800)
    check("1 key sent only in the Authorization header of POST and /key; endpoints GET sent no headers",
          all(c["headers"] == {} for c in net.calls if c["url"].endswith("/endpoints"))
          and all(c["headers"] == {"Authorization": "Bearer " + FAKE_KEY} for c in net.calls if not c["url"].endswith("/endpoints")))
    check("1 files: EN/TE raw + reply, 2 attempts lines, 3 spend lines with numbers only (no label), prompt file",
          all((out / f).exists() for f in ("EN_raw.json", "EN_reply.txt", "TE_raw.json", "TE_reply.txt", "prompt_sha256.txt"))
          and len((out / "attempts.jsonl").read_text(encoding="utf-8").splitlines()) == 2
          and [s["when"] for s in spend_lines(out)] == ["before", "after EN", "after TE"]
          and all("label" not in s for s in spend_lines(out))
          and spend_lines(out)[0]["free_model_daily_requests"] == {"used": 5, "limit": 1000, "remaining": 995})
    check("1 model entry removed from the runner's settings afterwards (3 models)",
          FC.MODEL not in rp.CFG["models"] and len(rp.CFG["models"]) == 3)
    check("1 no key or label text on screen or in any file", clean(out, screen))

    # 2. refusals before any request
    for name, argv in (("no args", ()), ("--run only", ("--run",)), ("extra arg", ("--run", "--i-approve", "--x"))):
        net = FakeNet([]); code, out, _, _ = go(net, argv=argv)
        check(f"2 refuses {name}: no request of any kind", refused(code, "REFUSED") and net.calls == [])
    for f in ("calls_log.jsonl", "FLINT_ALARM_STOP.json", "ALARM_STOP.json"):
        o = Path(tempfile.mkdtemp(prefix="flint_fake_")); (o / f).write_text("x", encoding="utf-8")
        net = FakeNet([]); code, _, _, _ = go(net, out=o)
        check(f"2 refuses when {f} exists: no request", refused(code, f) and net.calls == [])
    o = Path(tempfile.mkdtemp(prefix="flint_fake_")); (o / "run_stdout.txt").write_text("x", encoding="utf-8")
    net = FakeNet([ok_resp(), ok_resp()]); code, _, _, _ = go(net, out=o)
    check("2 run_stdout.txt existing does NOT block run() (rev1 fix): exit 0, 2 requests", code == 0 and len(bodies(net)) == 2)
    tmpf = Path(tempfile.mkdtemp(prefix="flint_fake_")) / "pin.txt"; tmpf.write_text("a", encoding="utf-8")
    net = FakeNet([]); code, _, _, _ = go(net, pinned={tmpf: "0" * 64})
    check("2 refuses when a pinned file hash differs: no request", refused(code, "pinned file hash differs") and net.calls == [])
    saved = FC.MODEL; FC.MODEL = "recursive/flint-v1.1"
    try:
        net = FakeNet([]); code, _, _, _ = go(net)
    finally:
        FC.MODEL = saved
    check("2 refuses a model id without ':free': no request", refused(code, ":free") and net.calls == [])

    # 3. endpoint list not as expected -> exit 2, only the endpoints GET
    bad_eps = {"2 endpoints": [EP, EP], "wrong provider": [{**EP, "provider_name": "Other"}],
               "price above 0": [{**EP, "pricing": {"prompt": "0.000001", "completion": "0"}}],
               "status not 0": [{**EP, "status": -1}], "max tokens lower": [{**EP, "max_completion_tokens": 100000}]}
    for name, eps in bad_eps.items():
        net = FakeNet([], endpoints=eps); code, out, _, _ = go(net)
        check(f"3 endpoints {name}: exit 2, only E, no key read, no files", code == 2 and net.order() == "E"
              and not (out / "calls_log.jsonl").exists())

    # 4. daily count
    now = time.time()
    def att_file(n):
        f = Path(tempfile.mkdtemp(prefix="flint_fake_")) / "attempts.jsonl"
        f.write_text("".join(json.dumps({"t": now - 100 - i, "model": "x/y:free"}) + "\n" for i in range(n))
                     + json.dumps({"t": now - 90000, "model": "x/y:free"}) + "\n"
                     + json.dumps({"t": now - 50, "model": "gemini-paid"}) + "\n", encoding="utf-8")
        return f
    net = FakeNet([]); code, out, _, screen = go(net, other=[att_file(991)])
    check("4 991 earlier ':free' attempts (+10 > 1000): exit 2, no key read, no model request",
          code == 2 and net.order() == "E" and "991 + 10 > 1000" in screen)
    net = FakeNet([ok_resp(), ok_resp()]); code, out, _, screen = go(net, other=[att_file(990)])
    check("4 990 earlier (+10 = 1000): allowed, runs; older than 24 h and non-free lines not counted",
          code == 0 and "990/1000" in screen)

    # 5. 429 handling
    net = FakeNet([e429("1"), ok_resp(), ok_resp()]); code, out, sleeps, _ = go(net)
    check("5 Retry-After 1 -> waits 20 s, then ok; TE still sent (3 requests)", code == 0 and sleeps == [20.0] and len(bodies(net)) == 3)
    net = FakeNet([e429("45"), e429(None), ok_resp(), ok_resp()]); code, out, sleeps, _ = go(net)
    L = log(out)
    check("5 Retry-After 45 then missing -> waits [45, 20]; success on 3rd attempt; attempts 1,2,3 logged",
          code == 0 and sleeps == [45.0, 20.0] and [r["attempt"] for r in L[:3]] == [1, 2, 3]
          and [r["wait_seconds"] for r in L[:2]] == [45.0, 20.0] and L[0]["error_body_full"]["http_status"] == 429)
    net = FakeNet([e429("300"), ok_resp(), ok_resp()]); code, _, sleeps, _ = go(net)
    check("5 Retry-After 300 -> waits 300 (allowed)", code == 0 and sleeps == [300.0])
    net = FakeNet([e429("301")]); code, out, sleeps, _ = go(net)
    L = log(out)
    check("5 Retry-After 301 -> no wait, stop retry_after_too_long, exit 1, 1 request, TE not sent",
          code == 1 and sleeps == [] and len(bodies(net)) == 1 and L[-1]["stop_reason"] == "retry_after_too_long"
          and L[-1]["retry_after_value"] == "301")
    net = FakeNet([e429("2") for _ in range(5)]); code, out, sleeps, _ = go(net)
    L = log(out)
    check("5 five 429s -> 5 requests, 4 waits of 20 s, stop rate_limited_after_5, exit 1, TE not sent",
          code == 1 and len(bodies(net)) == 5 and sleeps == [20.0] * 4 and L[-1]["stop_reason"] == "rate_limited_after_5"
          and all(r["lang"] == "EN" for r in L))
    net = FakeNet([ok_resp()] + [e429(None) for _ in range(5)]); code, out, sleeps, _ = go(net)
    check("5 worst case: EN ok + 5 TE 429s = 6 requests (cap 10 never reached), exit 1",
          code == 1 and len(bodies(net)) == 6 and len(sleeps) == 4)
    net = FakeNet([http_error(503, json.dumps({"error": {"message": "rate limit reached", "code": 503}}), {"Retry-After": "5"})])
    code, out, sleeps, _ = go(net)
    check("5 'rate limit' text under HTTP 503 is NOT a 429: stop not_a_429, no wait, 1 request",
          code == 1 and sleeps == [] and len(bodies(net)) == 1 and log(out)[-1]["stop_reason"] == "not_a_429")
    net = FakeNet([{"error": {"message": "slow down", "code": 429}}, ok_resp(), ok_resp()]); code, out, sleeps, _ = go(net)
    check("5 code 429 inside a 200 body counts as a 429: waits 20 s then ok", code == 0 and sleeps == [20.0])

    # 6. other failures
    net = FakeNet([http_error(500, json.dumps({"error": {"message": "boom", "code": 500}}))]); code, out, sleeps, _ = go(net)
    check("6 HTTP 500 -> stop, no retry, TE not sent, exit 1, spend after EN still read",
          code == 1 and len(bodies(net)) == 1 and sleeps == [] and net.order() == "EKPK" and log(out)[-1]["stop_reason"] == "not_a_429")
    net = FakeNet([ok_resp(content="   ")]); code, out, _, _ = go(net)
    check("6 empty reply -> status empty, stop, TE not sent", code == 1 and len(bodies(net)) == 1 and log(out)[-1]["status"] == "empty")
    net = FakeNet([ok_resp(provider="SomeoneElse")]); code, out, _, _ = go(net)
    check("6 wrong provider -> provider_mismatch, stop, TE not sent, exit 1",
          code == 1 and len(bodies(net)) == 1 and log(out)[-1]["status"] == "provider_mismatch"
          and log(out)[-1]["stop_reason"] == "provider_mismatch")
    net = FakeNet([ok_resp(), http_error(400, json.dumps({"error": {"message": "bad", "code": 400}}))]); code, out, _, _ = go(net)
    check("6 EN ok, TE HTTP 400 -> exit 1, statuses ok/failed", code == 1 and [r["status"] for r in log(out)] == ["ok", "failed"])

    # 7. spend alarm
    net = FakeNet([ok_resp(), ok_resp()], usages=[0, 0.01]); code, out, _, _ = go(net)
    check("7 spend 0.01 after EN -> FLINT_ALARM_STOP.json, exit 2, TE not sent, no ALARM_STOP.json",
          code == 2 and (out / "FLINT_ALARM_STOP.json").exists() and not (out / "ALARM_STOP.json").exists()
          and len(bodies(net)) == 1)
    net = FakeNet([], usages=[0.5]); code, out, _, _ = go(net)
    check("7 spend above 0 before -> alarm, exit 2, no model request", code == 2 and bodies(net) == [])

    # 8. key safety: the fake key in error bodies, headers, a reply field and the /key answer
    net = FakeNet([e429("1", FAKE_KEY, {"X-RateLimit-Note": FAKE_KEY}),
                   http_error(500, json.dumps({"error": {"message": "bad " + FAKE_KEY}}), {"X-RateLimit-K": FAKE_KEY})],
                  key_extra={"note": FAKE_KEY})
    code, out, _, screen = go(net)
    check("8 key in error bodies/headers/key info -> never on screen or in any file; label never saved",
          clean(out, screen) and "[REMOVED]" in (out / "calls_log.jsonl").read_text(encoding="utf-8"))
    net = FakeNet([ok_resp(extra=FAKE_KEY), ok_resp(content=REPLY + FAKE_KEY)]); code, out, _, screen = go(net)
    check("8 key inside an ok response and reply text -> removed from raw, reply, log and screen", clean(out, screen))
    o = Path(tempfile.mkdtemp(prefix="flint_fake_")) / ".env"
    o.write_text("GEMINI_API_KEY=AIzaFAKEFAKEFAKEFAKEFAKEFAKEFAKEFAKE00\nOPENROUTER_API_KEY=\"sk-or-v1-fromenvfile0000000000\"\n",
                 encoding="utf-8")
    import os
    saved_env = os.environ.pop("OPENROUTER_API_KEY", None)
    try:
        k = FC.load_openrouter_key(o)
    finally:
        if saved_env is not None:
            os.environ["OPENROUTER_API_KEY"] = saved_env
    check("8 load_openrouter_key keeps only OPENROUTER_API_KEY (fake .env in a temp folder)",
          k == {"OPENROUTER_API_KEY": "sk-or-v1-fromenvfile0000000000"})

    # 10. (rev1) the real entry point: main(["--run", "--i-approve"]) in a temp folder, fake client/key/clock
    o = Path(tempfile.mkdtemp(prefix="flint_main_fake_"))
    sleeps10 = []
    net = FakeNet([ok_resp(), ok_resp()])
    saved = (FC.HERE, FC.run.__defaults__, rp.http, urllib.request.urlopen, sys.stdout, sys.__stdout__)
    FC.HERE = o
    FC.run.__defaults__ = (KEYS, o, [], sleeps10.append, None)   # keys_fn, out_dir, other_attempts, sleeper, pinned
    rp.http, urllib.request.urlopen = net.http, blocked
    screen10 = io.StringIO()
    sys.__stdout__ = screen10
    try:
        try:
            code = FC.main(["--run", "--i-approve"])
        except SystemExit as e:
            code = e
    finally:
        tee = sys.stdout
        FC.HERE, FC.run.__defaults__, rp.http, urllib.request.urlopen, sys.stdout, sys.__stdout__ = saved
        if isinstance(tee, FC.Tee):
            tee.fh.close()
    L = log(o)
    stdout_txt = (o / "run_stdout.txt").read_text(encoding="utf-8") if (o / "run_stdout.txt").exists() else ""
    check("10 entry point main(--run --i-approve): exit 0, EN ok then TE ok, 2 requests, order E K P K P K, no sleeps",
          code == 0 and [(r["lang"], r["status"]) for r in L] == [("EN", "ok"), ("TE", "ok")]
          and len(bodies(net)) == 2 and net.order() == "EKPKPK" and sleeps10 == [])
    check("10 run_stdout.txt written in the temp folder with [start] and [end] ... exit 0; no key text",
          "[start]" in stdout_txt and "exit 0" in stdout_txt and clean(o, screen10.getvalue()))

    # 9. nothing outside the temp folders changed
    rp.http = real_http
    check_after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in check_folder.rglob("*") if p.is_file()}
    check("9 intellect_check_2026-12-20 unchanged (same files, same hashes)", check_after == check_before)
    check("9 flint_check_2026-12-20 folder: no new file written by the test", sorted(p.name for p in FC.HERE.iterdir()) == own_before)
    check("9 pinned files unchanged", {p: IC.sha(p) for p in FC.PINNED} == pinned_before)

    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed")
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
