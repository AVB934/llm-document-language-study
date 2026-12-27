"""test_judge_v9.py (2026-12-26): offline tests of run_judge_v9.py. Fake key, fake server, fake clock, network blocked, real .env guarded.
All test files go into judge_v9/tests/_tmp_judge_v9_<part>/ (inside the project, removed at the end). Real run folders are never made.
The kappa tests read only the 30 replies already open under seal.py (no --unseal); no answer or per-reply mark is printed.
Four independent parts, which may run at the same time. Run from judge_v9/:  python -I -X utf8 tests/test_judge_v9.py A   (then B, C, D)
"""
import builtins, collections, contextlib, email.message, hashlib, importlib.util, io, json, os, shutil, socket, sys, traceback, urllib.error
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.pop("MISTRAL_API_KEY", None)
V9DIR = Path(__file__).resolve().parent.parent
ROUND, ROOT = V9DIR.parent, V9DIR.parent.parent
PART = sys.argv[1] if len(sys.argv) == 2 and sys.argv[1] in ("A", "B", "C", "D") else sys.exit("give one part: A, B, C or D")
TMP = V9DIR / "tests" / f"_tmp_judge_v9_{PART}"
REAL_ENV = os.path.normcase(str(ROOT / ".env"))
env_opened, net_tried, outside = [], [], []


def guard(real):
    def f(file, mode="r", *a, **k):
        if isinstance(file, (str, os.PathLike)):
            p = os.path.normcase(os.path.abspath(file))
            if p == REAL_ENV:
                env_opened.append(1); raise RuntimeError("real key file touched")
            if any(c in mode for c in "wax+") and not p.startswith(os.path.normcase(str(TMP))):
                outside.append(p); raise RuntimeError("write outside the test folder")
        return real(file, mode, *a, **k)
    return f


def no_net(*a, **k):
    net_tried.append(1); raise OSError("network blocked")


sha = lambda b: hashlib.sha256(b).hexdigest()


def snapshot():
    out = {}
    for d in (ROUND / "judge", ROUND / "parsed", ROUND / "judge_inputs", ROOT / "judge_2026-12-16", ROOT / "judge_2026-12-17",
              ROOT / "mistral_check_2026-12-21", ROOT / "english_analysis_2026-12-19", ROOT / "prompt_v3_2026-12-21"):
        out.update({str(p): sha(p.read_bytes()) for p in d.rglob("*") if p.is_file()})
    return out


BEFORE = snapshot()
if TMP.exists():
    sys.exit(f"STOP: tests/{TMP.name} already exists")
TMP.mkdir()
builtins.open = guard(builtins.open); io.open = guard(io.open)
socket.socket.connect = no_net; socket.create_connection = no_net; socket.getaddrinfo = no_net

SCRIPT = V9DIR / "run_judge_v9.py"
spec = importlib.util.spec_from_file_location("v9", SCRIPT)
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
RESULTS = []


def ok(name, cond, detail=""):
    RESULTS.append(bool(cond)); print("PASS" if cond else "FAIL", name, "" if cond else f"({str(detail)[-700:]})", flush=True)


KEY = "FAKEabcd1234EFGH5678ijkl9012MNOP"
MARK = "SEALEDANSWERMARK"
M = v.MODEL
NOW = [2_000_000_000.0]
v.clock = lambda: NOW[0]
v.pause = lambda s: NOW.__setitem__(0, NOW[0] + s)
REAL_OPENER = v.OPENER


def judge_json(levels=(3, 1, 0, 2), pn=1, extra=""):
    return json.dumps({"flaws": [{"id": f"F{i}", "L1": x >= 1, "L2": x >= 2, "L3": x >= 3, "problem_no": pn if x else 0} for i, x in enumerate(levels, 1)]}) + extra


NONE = judge_json((0, 0, 0, 0))


def answer(text=NONE, shape="parts", model=M, finish="stop", usage=(1000, 2000, 3000), **kw):
    content = text if shape == "text" else [{"type": "thinking", "thinking": [{"type": "text", "text": MARK}]}, {"type": "text", "text": text}]
    u = None if usage is None else dict(zip(("prompt_tokens", "completion_tokens", "total_tokens"), usage))
    return json.dumps({"id": "x", "model": model, "usage": u, "choices": [{"index": 0, "finish_reason": finish, "message": {"role": "assistant", "content": content}}], **kw}).encode()


class Resp:
    def __init__(self, b): self.b = b
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return self.b


def http(code, retry_after=None, body=""):
    h = email.message.Message()
    if retry_after: h["Retry-After"] = retry_after
    return urllib.error.HTTPError(v.CFG["url"], code, "x", h, io.BytesIO(body.encode()))


class World:
    """A fresh run folder + a fake server that gives the listed events, then `default` for every later call."""
    n = 0

    def __init__(self, probe=True):
        World.n += 1
        self.d = TMP / f"w{World.n}"; self.d.mkdir()
        (self.d / "fake_env.txt").write_text(f"MISTRAL_API_KEY={KEY}\n", encoding="utf-8")
        self.reqs, self.at, self.events, self.default = [], [], [], answer()
        self.use()
        if probe:
            self.go("--dry-run", "--set", "probe"); self.go(*RUN, "--set", "probe")
            self.reqs.clear(); self.at.clear()

    def use(self):
        v.RUNS, v.ENV_FILE, v.OPENER = self.d / "runs", self.d / "fake_env.txt", self.server

    def server(self, req, timeout=None):
        self.reqs.append(req); self.at.append(NOW[0]); self.timeout = timeout
        e = self.events.pop(0) if self.events else self.default
        if callable(e): e = e(req)
        if isinstance(e, BaseException): raise e
        NOW[0] += 1
        return Resp(e)

    def go(self, *args):
        self.use(); buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try: code = v.main(list(args))
            except SystemExit as e:
                code = 2 if not isinstance(e.code, int) else e.code; print(e.code)
        self.out = buf.getvalue()
        return code

    def calls(self, s="check30"): return v.read_lines(self.d / "runs" / s / "calls.jsonl")
    def ledger(self): return v.Ledger()
    def spent(self): self.use(); return v.Ledger().total()
    def prep(self, s="check30"): return self.go("--dry-run", "--set", s)

    def seed_check30(self):
        """30 usable check answers without sending, to open the 480 step."""
        self.prep(); assert self.go(*RUN, "--set", "check30") == 0; self.reqs.clear(); self.at.clear()

    def text(self):
        return "".join(p.read_text(encoding="utf-8") for p in (self.d / "runs").rglob("*") if p.is_file())


RUN = ("--run", "--i-approve", "--model", M)
clean = lambda *t: not any(KEY[i:i + 6] in x for x in t for i in range(len(KEY) - 5))
P = 1000 * 15 + 2000 * 50                    # cost of one normal fake answer, in units


def check_jobs():
    return v.build_jobs("check30", v.v8.load_module("message_builder"), v.v8.load_flaws()[0])


def part_A():
    # ---- config, lock, arguments
    ok("config: prices $0.15 / $0.50, cap $2", v.CFG["price_units"]["input_per_token"] * 1e6 / 1e8 == 0.15 and v.CFG["price_units"]["output_per_token"] * 1e6 / 1e8 == 0.5 and v.CFG["cap_units"] == 2e8)
    ok("same instructions, scoring rule and inputs as v8 (11 hashes)", len(v.v8.CFG["inputs"]) == 11 and v.v8.CONFIG_SHA == v.CFG["files"]["judge_config_v8"]["sha256"])
    w = World(probe=False)
    ok("refused: run without --i-approve", w.go("--run", "--model", M, "--set", "probe") == 2 and "--i-approve" in w.out)
    for m in ("mistral-large-latest", "zai-glm-5-3", "zai-glm-5-3-flash-x", None):
        ok(f"refused: model {m}", w.go("--run", "--i-approve", "--set", "probe", *(["--model", m] if m else [])) == 2 and "the one judge" in w.out)
    ok("refused: unknown set, dry run with a model, short option", all(w.go(*x) == 2 for x in (("--dry-run", "--set", "all"), ("--dry-run", "--set", "probe", "--model", M), ("--dry", "--set", "probe"))))
    ok("refused: probe before its dry run", w.go(*RUN, "--set", "probe") == 2 and "dry run first" in w.out)
    ok("refused: check30 and round480 before the probe", w.go(*RUN, "--set", "check30") == 2 and w.go(*RUN, "--set", "round480") == 2 and "has not passed" in w.out)
    ok("nothing sent so far, no folder made", not w.reqs and not (w.d / "runs").exists())

    # ---- probe
    ok("dry run of the probe: nothing sent, key not loaded", w.go("--dry-run", "--set", "probe") == 0 and not w.reqs and "key not loaded" in w.out, w.out)
    ok("dry run never overwrites", w.go("--dry-run", "--set", "probe") == 2 and "never overwritten" in w.out)
    ok("probe passes", w.go(*RUN, "--set", "probe") == 0 and "[probe] PASSED" in w.out and "parts: thinking, text" in w.out, w.out)
    b = json.loads(w.reqs[0].data)
    ok("request: exact settings, nothing else", {k: b[k] for k in b if k != "messages"} == {"model": M, "temperature": 0, "response_format": {"type": "json_object"}, "reasoning_effort": "high", "max_tokens": 65536})
    ok("request: right address, POST, two messages, instructions unchanged", w.reqs[0].full_url == "https://api.mistral.ai/v1/chat/completions" and w.reqs[0].get_method() == "POST"
       and [x["role"] for x in b["messages"]] == ["system", "user"] and sha(b["messages"][0]["content"].encode()) == v.v8.CFG["inputs"]["instructions"]["sha256"])
    ok("probe is made up: no real changed sentence in it", not any(f["changed_sentence"] in b["messages"][1]["content"] for fs in v.v8.load_flaws()[0].values() for f in fs))
    ok("probe is not sent twice", w.go(*RUN, "--set", "probe") == 0 and len(w.reqs) == 1)
    w = World(probe=False); w.go("--dry-run", "--set", "probe"); w.events = [http(400, body=f"temperature not allowed {KEY}")]
    ok("setting refused (400): stop, one attempt, reason shown, key hidden", w.go(*RUN, "--set", "probe") == 3 and len(w.reqs) == 1 and "temperature not allowed" in w.out and clean(w.out, w.text()), w.out)
    ok("setting refused: $0, no record, next step stays closed", w.spent() == 0 and not w.calls("probe") and w.go(*RUN, "--set", "check30") == 2)
    w.events = [http(429)]
    ok("probe 429: no retry, may be run again later", w.go(*RUN, "--set", "probe") == 0 and len(w.reqs) == 2 and w.go(*RUN, "--set", "probe") == 0 and len(w.reqs) == 3 and "PASSED" in w.out, w.out)
    w = World(probe=False); w.go("--dry-run", "--set", "probe"); w.events = [answer(usage=None)]
    w.go(*RUN, "--set", "probe")
    ok("probe without token counts does not open the next step; worst case charged", w.go(*RUN, "--set", "check30") == 2 and w.spent() == v.worst_units(v.build_jobs("probe", v.v8.load_module("message_builder"), None)[0]))

    # ---- check30
    w = World(); ok("check30 dry run: 30 messages equal to those GLM-5.3 was sent", w.prep() == 0 and "30 built, leak check 0 hits, all equal" in w.out, w.out)
    w.events = [answer(judge_json((0, 0, 0, 0))), answer(NONE, shape="text")]
    ok("--max-calls 2: two sent, exit 0", w.go(*RUN, "--set", "check30", "--max-calls", "2") == 0 and len(w.reqs) == 2)
    ok("text and parts answers both usable; thinking not in the answer", [r["status"] for r in w.calls()] == ["ok", "ok"] and not any(MARK in r["reply"] for r in w.calls()))
    ok("round480 closed at 2 of 30", w.go(*RUN, "--set", "round480") == 2 and "2 of the 30" in w.out)
    ok("rest sent, none twice", w.go(*RUN, "--set", "check30") == 0 and len(w.reqs) == 30 and len({r["code"] for r in w.calls()}) == 30 and collections.Counter(r["part"] for r in w.calls()) == {"practice20": 20, "later10": 10})
    ok("bodies sent are 30 different messages", len({r.data for r in w.reqs}) == 30)
    ok("spend = probe + 30 answers, exact", w.spent() == 31 * P and v.usd(31 * P) in w.out, (w.spent(), w.out))
    ok("screen and files: key absent; answers and thinking not on screen", clean(w.out, w.text()) and MARK not in w.out and '"L1"' not in w.out and "R-" not in w.out)
    ok("at most 18 calls in any 60 s", max(sum(1 for y in w.at if x <= y < x + 60) for x in w.at) <= 18)

    # ---- the 480
    ok("round480 dry run: file equal to the saved v8 one", w.prep("round480") == 0 and sha((w.d / "runs/round480/messages.jsonl").read_bytes()) == "863a8b2d41b7de8f6e59affa421bcde8ede054905537db7971fc9a545999475f")
    w.reqs.clear()
    ok("round480: first 10 then the remaining 470, none twice", w.go(*RUN, "--set", "round480", "--max-calls", "10") == 0 and len(w.reqs) == 10 and w.go(*RUN, "--set", "round480") == 0 and len(w.reqs) == 480 and len({r["code"] for r in w.calls("round480")}) == 480)
    codes = [r["code"] for r in w.calls("round480")]
    ok("sealed: no blind code, answer or thinking on screen; codes never sent", not any(c in w.out for c in codes) and MARK not in w.out and "usable 480/480" in w.out
       and not any(c.encode() in w.reqs[i].data for i, c in enumerate(codes)))


def part_B():
    # ---- unusable answers: recorded, never re-sent
    w = World(); w.prep()
    w.events = [answer("not json"), answer(NONE + " extra"), answer(""), answer(NONE, finish="length"), answer(NONE, finish="error"), b"<html>", answer(judge_json((3, 0, 0, 0), pn=99)), answer("```json\n" + NONE + "\n```")]
    w.go(*RUN, "--set", "check30", "--max-calls", "8")
    ok("unusable kinds named", [r["status"] for r in w.calls()] == ["invalid_json", "invalid_json", "empty", "cut_off", "not_finished", "unreadable", "invalid_json", "invalid_json"], [r["status"] for r in w.calls()])
    ok("unusable: one attempt each", len(w.reqs) == 8)
    ok("unusable: not re-sent by the main or the later round", w.go(*RUN, "--set", "check30") == 0 and len(w.reqs) == 30 and w.go(*RUN, "--set", "check30", "--retry-failed") == 0 and len(w.reqs) == 30)
    ok("round480 stays closed with 22 usable", w.go(*RUN, "--set", "round480") == 2 and "22 of the 30" in w.out)

    # ---- retries and the later round
    w = World(); w.prep(); t0 = NOW[0]
    w.events = [http(429, "7"), answer(), http(503), answer(), TimeoutError("timed out"), answer(), urllib.error.URLError(TimeoutError("x")), answer()]
    w.go(*RUN, "--set", "check30", "--max-calls", "4")
    ok("429, 5xx and timeouts: one retry, then usable", [r["status"] for r in w.calls()] == ["ok"] * 4 and len(w.reqs) == 8 and [r["tries"] for r in w.calls()] == [2] * 4)
    ok("waits: Retry-After for 429, 20 s otherwise", w.at[1] - w.at[0] == 7 and w.at[3] - w.at[2] == 20 and w.at[5] - w.at[4] == 20)
    W = [r["worst_units"] for r in w.calls()]
    ok("429 costs $0; 5xx and timeouts cost their worst case", w.spent() == 5 * P + W[1] + W[2] + W[3])
    w = World(); w.prep(); w.events = [http(429), http(500), answer(), TimeoutError(), http(429), answer(), ConnectionResetError("reset"), http(429)]
    w.go(*RUN, "--set", "check30"); st = collections.Counter(r["status"] for r in w.calls())
    ok("technical failures recorded as failed", st == {"ok": 27, "failed": 3}, st)
    n = len(w.reqs); w.events = [http(429)]
    w.go(*RUN, "--set", "check30", "--retry-failed")
    ok("later round: 429/5xx/timeout and dropped-connection replies, one attempt each", len(w.reqs) == n + 3 and [r.get("round") for r in w.calls()[-3:]] == ["retry1"] * 3, len(w.reqs) - n)
    n = len(w.reqs); w.go(*RUN, "--set", "check30", "--retry-failed")
    ok("later round happens once per reply", len(w.reqs) == n)
    w = World(); w.prep(); w.default = http(429)
    w.events = [lambda r: (_ for _ in ()).throw(http(429))] * 60
    ok("3 failed in a row: stop, exit 3, 6 attempts", w.go(*RUN, "--set", "check30") == 3 and len(w.reqs) == 6 and "3 replies failed in a row" in w.out, w.out)
    w = World(); w.prep(); w.events = [http(429), http(429), http(429), http(429), answer(), http(429), http(429), answer()]
    ok("a usable answer resets the row", w.go(*RUN, "--set", "check30", "--max-calls", "5") == 0 and len(w.calls()) == 5)
    for c in (302, 400, 401, 402, 403, 404, 418, 422):
        w = World(); w.prep(); w.events = [http(c, body=f"no {KEY}")]
        ok(f"HTTP {c}: stop at once, no retry, $0, reply stays unsent, key hidden", w.go(*RUN, "--set", "check30") == 3 and len(w.reqs) == 1 and not w.calls() and w.spent() == P and clean(w.out, w.text()))
    ok("redirects not followed by the real opener", v.NoRedirect().redirect_request(None, None, 302, "x", {}, "https://elsewhere.invalid/") is None and any(isinstance(h, v.NoRedirect) for h in REAL_OPENER.__self__.handlers))

    # ---- another model
    w = World(); w.prep(); w.events = [answer(model="mistral-large-4")]
    ok("another model named: alarm, exit 2, stop for good", w.go(*RUN, "--set", "check30") == 2 and len(w.reqs) == 1 and w.calls()[0]["status"] == "model_mismatch" and w.go(*RUN, "--set", "check30") == 2 and "ALARM_STOP" in w.out and len(w.reqs) == 1)


def part_C():
    # ---- cap
    w = World(); w.prep(); jobs = check_jobs(); w1 = v.worst_units(jobs[0])
    real_cap = v.CFG["cap_units"]
    try:
        v.CFG["cap_units"] = P + w1 - 1
        ok("cap: one unit short, nothing sent", w.go(*RUN, "--set", "check30", "--max-calls", "1") == 3 and not w.reqs and "spend cap" in w.out)
        v.CFG["cap_units"] = P + w1
        ok("cap: exactly enough, sent", w.go(*RUN, "--set", "check30", "--max-calls", "1") == 0 and len(w.reqs) == 1)
        w = World(); w.prep(); v.CFG["cap_units"] = P + w1 + 10; w.events = [TimeoutError()]
        ok("cap: no room for the retry, stop", w.go(*RUN, "--set", "check30") == 3 and len(w.reqs) == 1 and w.spent() <= v.CFG["cap_units"])
        v.CFG["cap_units"] = real_cap; w = World(); w.seed_check30(); w.prep("round480")
        w.default = answer(usage=(1200, 30000, 31200))
        code = w.go(*RUN, "--set", "round480")
        ok("real cap $2 with heavy thinking: stops early, never above $2", code == 3 and len(w.reqs) < 480 and 2e8 - 4e6 < w.spent() <= 2e8, (code, len(w.reqs), w.spent()))
        n = len(w.reqs); ok("cap holds after a restart", w.go(*RUN, "--set", "round480") == 3 and len(w.reqs) == n)
    finally:
        v.CFG["cap_units"] = real_cap
    ok("worst case per call about $0.034", all(0.0328 < v.worst_units(j) / 1e8 < 0.0350 for j in jobs))
    U = v.usage_units
    ok("cost sums: cached input at full price, thinking outside completion charged, odd counts refused",
       U({"prompt_tokens": 10, "completion_tokens": 4, "total_tokens": 14, "prompt_tokens_details": {"cached_tokens": 9}}) == 350 and U({"prompt_tokens": 10, "completion_tokens": 4, "total_tokens": 30}) == 1150
       and all(U(x) is None for x in (None, {}, {"prompt_tokens": 10}, {"prompt_tokens": 0, "completion_tokens": 4}, {"prompt_tokens": 1, "completion_tokens": 0}, {"prompt_tokens": "9", "completion_tokens": 4}, {"prompt_tokens": True, "completion_tokens": 4})))
    w = World(); w.prep(); w.events = [answer(usage=None)]; w.go(*RUN, "--set", "check30", "--max-calls", "1")
    ok("no token counts: answer kept, worst case charged", w.calls()[0]["status"] == "ok" and w.spent() == P + w1)
    w.events = [answer(usage=(1000, 70000, 71000))]
    ok("cost above the worst case: alarm", w.go(*RUN, "--set", "check30", "--max-calls", "1") == 2 and "cannot be trusted" in w.out)

    # ---- crash, lock, spend log
    w = World(); w.prep(); w.events = [answer(), KeyboardInterrupt()]
    with contextlib.redirect_stdout(io.StringIO()):
        try: w.go(*RUN, "--set", "check30"); hit = False
        except KeyboardInterrupt: hit = True
    ok("crash in a call: worst case already in the total", hit and w.spent() > 2 * P + 3.2e6)
    s1, n = w.spent(), len(w.reqs); w.go(*RUN, "--set", "check30", "--max-calls", "1")
    ok("restart: interrupted reply recorded as failed, not re-sent, total kept", w.calls()[1]["failed_attempts"] == [{"kind": "interrupted"}] and len(w.reqs) == n + 1 and w.spent() == s1 + P and w.reqs[-1].data != w.reqs[-2].data and not w.calls()[1].get("round"))

    def crash(w, *more):
        with contextlib.redirect_stdout(io.StringIO()):
            try: w.go(*RUN, "--set", "check30", *more)
            except KeyboardInterrupt: return True
        return False
    n = len(w.reqs); w.go(*RUN, "--set", "check30", "--retry-failed")
    ok("interrupted reply: re-sent once in the later round, worst case still charged", len(w.reqs) == n + 1 and w.reqs[-1].data == w.reqs[1].data and w.calls()[-1]["status"] == "ok" and w.calls()[-1]["round"] == "retry1" and w.spent() == s1 + 2 * P)
    x = World(); x.prep(); x.events = [KeyboardInterrupt()]; h1 = crash(x); s0 = x.spent()
    x.go(*RUN, "--set", "check30", "--retry-failed")
    ok("crash, then straight to the later round: that one reply sent once", h1 and len(x.reqs) == 2 and x.reqs[0].data == x.reqs[1].data and x.spent() == s0 + P)
    x = World(); x.prep(); x.events = [ConnectionResetError("reset"), ConnectionResetError("reset"), KeyboardInterrupt()]
    x.go(*RUN, "--set", "check30", "--max-calls", "1"); wj = x.calls()[0]["request"] and x.spent() - P
    ok("dropped connection: both attempts charged at the worst case", wj == 2 * v.worst_units(check_jobs()[0]))
    h2 = crash(x, "--retry-failed"); n = len(x.reqs)
    x.go(*RUN, "--set", "check30", "--max-calls", "1"); m = len(x.reqs); x.go(*RUN, "--set", "check30", "--retry-failed")
    ok("crash inside the later round: no second later round, even after a main session", h2 and n == 3 and m == 4 and len(x.reqs) == 4 and x.reqs[3].data != x.reqs[0].data)
    w.use(); (w.d / "runs/run.lock").write_text("x", encoding="utf-8"); n = len(w.reqs)
    ok("second run at the same time refused; lock left alone", w.go(*RUN, "--set", "check30") == 2 and "run.lock" in w.out and len(w.reqs) == n and (w.d / "runs/run.lock").exists())
    (w.d / "runs/run.lock").unlink(); L = w.d / "runs/spend_log.jsonl"; keep = L.read_text(encoding="utf-8")
    L.write_text(keep + "{bad\n", encoding="utf-8"); a1 = w.go(*RUN, "--set", "check30"); o1 = w.out
    L.unlink(); a2 = w.go(*RUN, "--set", "check30")
    ok("damaged or missing spend log: nothing sent", a1 == a2 == 2 and "unreadable line" in o1 and "total is not known" in w.out and len(w.reqs) == n)
    w = World(); w.prep(); p = w.d / "runs/check30/messages.jsonl"; p.write_bytes(p.read_bytes() + b"\n")
    ok("changed saved messages: refused", w.go(*RUN, "--set", "check30") == 2 and not w.reqs)
    w = World(); w.prep(); (w.d / "fake_env.txt").write_text("OTHER=1\n", encoding="utf-8")
    ok("no key: nothing sent, lock removed", w.go(*RUN, "--set", "check30") == 2 and "not found" in w.out and not w.reqs and not (w.d / "runs/run.lock").exists())


def part_D():
    # ---- compare.py: known kappas, and v9's file format
    jobs = check_jobs()
    sys.path.insert(0, str(ROOT / "english_analysis_2026-12-19"))
    import compare as cmp, common as C
    cfg = {"compare.py": "9dbd1448", "seal.py": "680da9c2", "common.py": "f320c07a"}
    ok("compare.py, seal.py, common.py are the known files", all(C.sha_file(C.HERE / f).startswith(h) for f, h in cfg.items()))
    hands = {"practice20": C.PRACTICE_LEVELS, "later10": C.HERE / "inputs/handmarks_check10_levels.csv"}

    def kappa(run_dir, hand, *more):
        with contextlib.redirect_stdout(io.StringIO()):
            r = cmp.run(["--run-dir", str(run_dir), "--hand", str(hand), *more], out_root=TMP / "cmp")
        return next(s[9] for s in r["summary"] if s[:2] == ["pooled", "L2"]), len(r["left"])
    ok("known kappa 0.971 (practice 20, GLM-5.3)", kappa(C.JUDGE_DIR / "practice_run_4", hands["practice20"]) == (0.971, 0))
    ok("known kappa 0.867 (later 10, GLM-5.3)", kappa(C.JUDGE_DIR / "judge_pilot_run1", hands["later10"]) == (0.867, 0))
    with contextlib.redirect_stdout(io.StringIO()): ins = C.real_inputs()
    key, fbd = C.load_key(ins), C.flaws_by_doc(ins)
    import csv
    marks = {}
    for f in hands.values():
        with open(f, encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh): marks.setdefault(r["reply_code"], {})[r["flaw_id"]] = (r["doc"], int(r["mark"]))
    w = World(); w.prep()
    w.events = []
    for j in jobs:
        doc = next(iter(marks[j["code"]].values()))[0]
        w.events.append(answer(judge_json([marks[j["code"]][i][1] for i in fbd[doc]])))
    w.go(*RUN, "--set", "check30")
    ok("compare.py reads v9's file: a fake judge that copies the hand marks gets 1.0 in each set, none left out",
       [kappa(w.d / "runs/check30", h, "--model", M, "--out", "fake_" + k) for k, h in hands.items()] == [(1.0, 0)] * 2)

    # ---- source
    src = SCRIPT.read_text(encoding="utf-8")
    ok("no unseal, compare or open-answers option in v9", "--unseal" not in src and "--compare" not in src)


try:
    globals()["part_" + PART]()
except Exception:
    ok("tests ran to the end", False, traceback.format_exc())
finally:
    ok("network never tried", not net_tried)
    ok("real key file never opened", not env_opened)
    ok("no write outside the test folder", not outside, outside)
    shutil.rmtree(TMP)
    ok("test folder removed; no real run folder made", not TMP.exists() and not (V9DIR / "runs").exists())
    ok("old files unchanged", snapshot() == BEFORE)
    print(f"\npart {PART}: {sum(RESULTS)}/{len(RESULTS)} passed | run_judge_v9.py sha256 {sha(SCRIPT.read_bytes())}")
sys.exit(0 if all(RESULTS) else 1)
