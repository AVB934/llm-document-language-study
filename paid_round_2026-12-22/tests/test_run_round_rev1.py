"""test_run_round_rev1.py: offline tests for run_round_rev1.py (PILOT round, rev1 2026-12-22). A copy of
test_run_round.py (kept unchanged; it still tests run_round.py) with the rev1 tests added BEFORE run_round_rev1.py was
written, with the expected answers.

rev1: (1) models in any order + round.lock (a second run is refused while it exists; removed at the end; a stale lock
is shown in --status); (2) HTTP 429 counted apart: still in the "3 in a row" stop, NOT in the 10-in-total limit, own
total rate_limited_total = 20; (3) --retry-rejected: up to 3 re-sends for ids refused only with 429, one re-send for
any other refusal. Reads the existing logs (a copy of the real Qwen log is tested).
Changed ON PURPOSE from the old file: target script and config name; temp folder tests/_tmp_rev1; the config check
(6 stop limits + re_sends); the two order-rule tests (now allowed); the "10 errors in total" test (uses HTTP 500,
since 429 no longer counts there); the "rejected twice is never sent a third time" test (uses HTTP 500, since a 429
now gets 3 re-sends); the FakeServer gains a "body429" behaviour (HTTP 200 with an error body, code 429).

No network (real sockets and urlopen blocked), no real key, no .env: a fake server (an opener function), fake keys in
tests/_tmp_rev1/<case>/fake_env.txt, key variables removed from this process. Every temporary file is inside tests/_tmp/
and removed at the end. Real inputs are only read; their hashes, the whole paid_test_2026-12-21/ folder and the
prompt_v3 files are checked before and after.

Run from paid_round_2026-12-22/:  python -I tests/test_run_round_rev1.py
"""
import sys
sys.dont_write_bytecode = True
import contextlib, hashlib, importlib.util, io, json, os, re, shutil, socket, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # paid_round_2026-12-22/
ROOT = HERE.parent
TMP = HERE / "tests" / "_tmp_rev1"


def _blocked(*a, **k):
    raise RuntimeError("NETWORK BLOCKED in tests")
socket.socket = _blocked
socket.create_connection = _blocked
urllib.request.urlopen = _blocked
for k in ("OPENROUTER_API_KEY", "MISTRAL_API_KEY", "GEMINI_API_KEY"):
    os.environ.pop(k, None)

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + ("" if cond else f"   <-- {str(detail)[:400]}"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


READ_ONLY = {
    "paid_test_2026-12-21/paid_test_rev1.py": "1eb21bd7e1c76ba10cf4017da689b168256181ea0c8ec65b944bb5d72af68a6d",
    "paid_test_2026-12-21/paid_test.py": "67f4f5134bafaec85ff497f0127e05f1a4093974c3975e1f76f4e94e62f9edfe",
    "prompt_v3_2026-12-21/prompt_v3.txt": "63e78840e659b2bb0673a3f4d4690ab408eaa0ea749bc9cfd32e9f2601f5d02e",
    "prompt_v3_2026-12-21/marking_scheme_v3.txt": "da719508b63a783f5fcfda5f8f11754431cf3729b261dca17bc90e767421eb7d",
    "prompt_v3_2026-12-21/schema_v3.json": "0864051f998197cf1cedee745bcf21eb38e235fda679a00ddcac4aa08c31f479",
    "prompt_v3_2026-12-21/settings_v3.json": "87f28e9a3c73d78c12ca149ff4dd51f004f3d5ad35447cf2797f3d1992cec695",
    "prompt_v3_2026-12-21/build_prompt_v3.py": "c278ab00a5910e2c0241cdd24f186783daf0a9123dc3cc09ed80f19c54875b37",
    "prompt_v3_2026-12-21/parse_reply_v3.py": "be0f14c78082300f8b653493dd4dcaa2d106e3eeb20cf4c88247469821f352c4",
    "prompt_v3_2026-12-21/judge_input_v3.py": "8240ce4649a1f0fccf58a0d229eeb518da796ac516ce919f0d663e7ed25c907e",
    "prompt_v3_2026-12-21/build_report_2026-12-21_rev1.txt": "ad06ff6475e0a834a63a20a7e08b2c3b2f18fba51c64136b7427d3c97a2928e7",
    "judge_2026-12-16/judge_inputs_2026-12-16.jsonl": "0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c",
    "parser_fix_2026-12-16/parse_reply_2026-12-16.py": "0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74",
    "mistral_check_2026-12-21/mistral_check.py": "570339bf293b0a5aa60e9b96984709168f002a3e32437db03c9c4276d7d2972f",
    "pilot5_english_free/run_pilot.py": "f4722ac72a1e764167fe136141a17b50cc2f928e74ccef3a662b217f4ef44d43",
}
for rel, h in READ_ONLY.items():
    if sha(ROOT / rel) != h:
        raise SystemExit(f"STOP: {rel} hash differs from the pinned value; nothing tested")


def tree_hashes(folder):
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(Path(folder).rglob("*")) if p.is_file()}


PAID_TEST_BEFORE = tree_hashes(ROOT / "paid_test_2026-12-21")
PROMPT_V3_BEFORE = tree_hashes(ROOT / "prompt_v3_2026-12-21")
FOLDER_BEFORE = sorted(p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file() and "_tmp_rev1" not in p.parts)
PYCACHE = [ROOT / "prompt_v3_2026-12-21/__pycache__", ROOT / "mistral_check_2026-12-21/__pycache__",
           ROOT / "parser_fix_2026-12-16/__pycache__", ROOT / "pilot5_english_free/__pycache__",
           ROOT / "paid_test_2026-12-21/__pycache__", HERE / "__pycache__"]
PYCACHE_BEFORE = {d: d.exists() for d in PYCACHE}

spec = importlib.util.spec_from_file_location("run_round_rev1", HERE / "run_round_rev1.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
T = S.T

QWEN, NANO, GEM, LITE = "qwen/qwen4-35b-a3b", "mistral-5-nano", "google/gemini-3.8-flash", "google/gemini-3.5-flash-lite"
FAKE_OR = "sk-or-v1-Qz7Xw2Lk9Pm4Rt8Vn3Hj6Bc5Df1Gs0Ay"
FAKE_MI = "Mq4Zr8Tx2Wv6Ny0Lp3Ks7Jh1Gf5Dc9Ba"
DOCS = tuple(f"DOC-{i:02d}" for i in range(1, 25))
PROVIDER = {QWEN: "Alibaba", GEM: "Google AI Studio", LITE: "Google AI Studio"}
REAL_CFG = json.loads((HERE / "round_config_rev1.json").read_text(encoding="utf-8"))
PROMPTS = {d: T.build_prompt(d) for d in DOCS}
PROMPT_DOC = {p: d for d, p in PROMPTS.items()}
DOC_TEXT = {d: T.doc_text(d) for d in DOCS}
NONE_SET = "limit: none set (our $10 round cap is the guard)"


def sentences(doc, n=2):
    out = []
    for ln in DOC_TEXT[doc].split("\n"):
        for s in re.findall(r"[A-Z][^.\n]{40,160}\.", ln):
            if " - " not in s and s not in out:
                out.append(s)
    return out[:n]


def reply_json(doc, kind="ok"):
    s1, s2 = sentences(doc)
    scores = {"company_and_products": 3, "target_market_and_customers": 3, "competition": 2,
              "strategy_and_growth_plans": 3, "financial_summary": 2}
    if kind == "changed":
        s1 = s1[:-1] + " indeed."
    if kind == "badscore":
        scores["competition"] = 5
    line1 = f"1. {s1} - This does not match the figures given later."
    if kind == "nosep":
        line1 = f"1. {s1} This does not match the figures given later."
    obj = dict(scores, flaw_description=line1 + f"\n2. \"{s2}\" - This clashes with another section.")
    return json.dumps(obj, ensure_ascii=False)


class FakeResp:
    def __init__(self, status, body):
        self.status, self._b = status, body

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


CHARGED = {"ok", "changed", "nosep", "badscore", "cut", "empty", "unreadable", "pin", "timeout", "crash"}


class FakeServer:
    """behave(n, model, doc) -> behaviour name for chat call n (1-based, counted on this server).
    Usage seen on /key = base + extra + the cost of every charged chat call except the last `lag` ones."""

    def __init__(self, behave=None, base=5.0, lag=0, lag_resolves_on_sleep=False, limit=15.0, free_tier=False,
                 key_fail=(), cost=None):
        self.behave = behave or (lambda n, m, d: "ok")
        self.base, self.lag, self.resolve = base, lag, lag_resolves_on_sleep
        self.limit, self.free_tier, self.key_fail = limit, free_tier, set(key_fail)
        self.cost = cost or {}
        self.extra = 0.0
        self.calls, self.chat_log, self.charges = [], [], []
        self.key_reads = 0

    def tick(self, seconds):
        if self.resolve:
            self.lag = 0

    def usage(self):
        shown = max(0, len(self.charges) - self.lag)
        return round(self.base + self.extra + sum(self.charges[:shown]), 12)

    def n_chat(self):
        return len(self.chat_log)

    def __call__(self, req, timeout=None):
        url = req.full_url
        body = json.loads(req.data.decode("utf-8")) if req.data else None
        self.calls.append(dict(url=url, method=req.get_method(), headers=dict(req.header_items()), body=body, timeout=timeout))
        if url.endswith("/key"):
            self.key_reads += 1
            if self.key_reads in self.key_fail:
                raise urllib.error.HTTPError(url, 500, "err", {}, io.BytesIO(b'{"error":"down"}'))
            u = self.usage()
            data = {"label": FAKE_OR[:14] + "..." + FAKE_OR[-3:], "usage": u, "usage_daily": u, "limit": self.limit,
                    "limit_remaining": None if self.limit is None else round(self.limit - u, 12), "is_free_tier": self.free_tier}
            return FakeResp(200, json.dumps({"data": data}).encode())
        if "/generation" in url:
            raise urllib.error.HTTPError(url, 404, "err", {}, io.BytesIO(b'{"error":{"message":"not found","code":404}}'))
        if url.endswith("/chat/completions"):
            model = body["model"]
            doc = PROMPT_DOC[body["messages"][0]["content"]]
            n = len(self.chat_log) + 1
            b = self.behave(n, model, doc)
            self.chat_log.append(dict(n=n, model=model, doc=doc, behave=b, body=body, headers=dict(req.header_items())))
            c = self.cost.get(model, 0.001)
            if b in CHARGED:
                self.charges.append(c)
            if b == "crash":
                raise KeyboardInterrupt("fake kill after the request was sent")
            if b == "timeout":
                raise socket.timeout("timed out")
            errs = {"429": (429, {"error": {"message": "Rate limit exceeded", "code": 429}}),
                    "500": (500, {"error": {"message": "Internal error", "code": 500}}),
                    "401": (401, {"error": {"message": f"Invalid key Bearer {FAKE_OR} (key {FAKE_OR[:12]}...{FAKE_OR[-8:]})", "code": 401}}),
                    "schema": (404, {"error": {"message": "No endpoints found that can handle the requested parameters.", "code": 404}})}
            if b == "body429":
                return FakeResp(200, json.dumps({"error": {"message": "Rate limit exceeded", "code": 429}}).encode())
            if b in errs:
                st, payload = errs[b]
                raise urllib.error.HTTPError(url, st, "err", {}, io.BytesIO(json.dumps(payload).encode()))
            kind = b if b in ("changed", "nosep", "badscore") else "ok"
            content, finish, ctok = reply_json(doc, kind), "stop", 3000
            if b == "cut":
                content, finish = reply_json(doc)[:-40], "length"
            if b == "empty":
                content = ""
            if b == "unreadable":
                content = "Sure, here is my review of the document."
            if model == NANO:
                parts = [{"type": "thinking", "thinking": [{"type": "text", "text": "Let me think."}]}]
                if content:
                    parts.append({"type": "text", "text": content})
                resp = {"id": f"mi-{n}", "model": "mistral-small-latest" if b == "pin" else NANO, "object": "chat.completion",
                        "choices": [{"index": 0, "finish_reason": finish, "message": {"role": "assistant", "content": parts}}],
                        "usage": {"prompt_tokens": 1900, "completion_tokens": 900, "total_tokens": 2800,
                                  "completion_tokens_details": {"reasoning_tokens": 600}}}
            else:
                resp = {"id": f"gen-{n}", "provider": "Venice" if b == "pin" else PROVIDER[model], "model": model,
                        "choices": [{"finish_reason": finish, "message": {"role": "assistant", "content": content}}],
                        "usage": {"prompt_tokens": 1900, "completion_tokens": ctok, "total_tokens": 1900 + ctok,
                                  "completion_tokens_details": {"reasoning_tokens": 2700}, "cost": c}}
            return FakeResp(200, json.dumps(resp, ensure_ascii=False).encode("utf-8"))
        raise AssertionError("unexpected URL " + url)


def at(ns, name, default="ok"):
    ns = set(ns)
    return lambda n, m, d: name if n in ns else default


CASE_N = [0]


def new_dir(closed=(), cfg=None, order=True):
    CASE_N[0] += 1
    d = TMP / f"case{CASE_N[0]:03d}"
    d.mkdir(parents=True)
    c = json.loads(json.dumps(REAL_CFG))
    for k, v in (cfg or {}).items():
        if isinstance(v, dict) and isinstance(c.get(k), dict):
            c[k].update(v)
        else:
            c[k] = v
    (d / "round_config_rev1.json").write_text(json.dumps(c, indent=2), encoding="utf-8")
    if order:
        (d / "run_order.json").write_text(json.dumps(S.make_order(c["seed"]), indent=1), encoding="utf-8")
    (d / "fake_env.txt").write_text(f"OPENROUTER_API_KEY={FAKE_OR}\nMISTRAL_API_KEY={FAKE_MI}\n", encoding="utf-8")
    (d / "logs").mkdir()
    for m in closed:
        with open(d / "logs" / (T.safe(m) + ".jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"event": "model_closed", "model": m, "t": "2026-12-22T00:00:00+00:00"}) + "\n")
    return d


BEFORE = {QWEN: (), NANO: (QWEN,), GEM: (QWEN, NANO), LITE: (QWEN, NANO, GEM)}


def main_(argv, d, srv=None, sleeper=None):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            code = S.main(argv, out_dir=d, env_file=d / "fake_env.txt", opener=srv if srv is not None else FakeServer(),
                          sleeper=sleeper or (lambda s: None))
        except KeyboardInterrupt:
            code = "crash"
    return code, out.getvalue()


def run(model, srv, d=None, extra=(), waits=None):
    d = d or new_dir(BEFORE[model])
    w = [] if waits is None else waits

    def sleeper(s):
        w.append(s)
        srv.tick(s)
    code, out = main_(["--run", "--model", model, "--i-approve", *extra], d, srv, sleeper)
    return code, out, d, w


def log(d, model):
    p = d / "logs" / (T.safe(model) + ".jsonl")
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.is_file() else []


def ev(d, model, e):
    return [r for r in log(d, model) if r.get("event") == e]


def started_ids(d, model):
    return [r["id"] for r in ev(d, model, "started")]


def order_of(d, model):
    return json.loads((d / "run_order.json").read_text(encoding="utf-8"))["orders"][model]


def leaks(text, key):
    return [key[i:i + 6] for i in range(len(key) - 5) if key[i:i + 6] in text]


def all_text(d, out=""):
    s = out
    for p in d.rglob("*"):
        if p.is_file() and p.name != "fake_env.txt":
            s += "\n" + p.read_bytes().decode("utf-8", "replace")
    return s


def states(d, model):
    return S.id_states(log(d, model))


if TMP.exists():
    shutil.rmtree(TMP)
TMP.mkdir(parents=True)

# ================================================================== 1. config, order, pins
print("\n== config, run order, pins")
check("real config: phase pilot, label says PILOT and not main-study data",
      REAL_CFG["phase"] == "pilot" and "PILOT" in REAL_CFG["label"] and "NOT main-study" in REAL_CFG["label"])
check("real config: caps Qwen $1, Nano $2, Gemini 3.8 Flash $6, Flash-Lite $1, round $10",
      REAL_CFG["caps_usd"] == {QWEN: 1.0, NANO: 2.0, GEM: 6.0, LITE: 1.0} and REAL_CFG["round_cap_usd"] == 10.0)
check("real config: balance every 10 calls, wait 60 s then 120 s, tolerance $0.001",
      REAL_CFG["balance_every_n_calls"] == 10 and REAL_CFG["recheck_wait_s"] == 60 and REAL_CFG["end_second_wait_s"] == 120
      and REAL_CFG["spend_tolerance_usd"] == 0.001)
check("real config rev1: stop limits 3 in a row / 10 total errors, 2 cut-offs, 3 empty, 5 unreadable, 20 x 429 in total",
      REAL_CFG["stop"] == {"no_answer_errors_in_a_row": 3, "no_answer_errors_total": 10, "cut_off_total": 2,
                           "empty_in_a_row": 3, "unreadable_json_in_a_row": 5, "rate_limited_total": 20})
check("real config rev1: re-sends 3 after a 429, 1 after any other refusal",
      REAL_CFG["re_sends"] == {"after_429": 3, "after_other_refusal": 1})
check("real config rev1 = old config + only those two additions", {k: v for k, v in REAL_CFG.items() if k != "re_sends"} ==
      dict(json.loads((HERE / "round_config.json").read_text(encoding="utf-8")),
           stop=dict(json.loads((HERE / "round_config.json").read_text(encoding="utf-8"))["stop"], rate_limited_total=20)))
check("real config: Flash-Lite role 'baseline', the other three 'study'",
      REAL_CFG["roles"] == {QWEN: "study", NANO: "study", GEM: "study", LITE: "baseline"})
check("load_config accepts the real config", S.load_config(HERE)[2] is None, S.load_config(HERE)[2])
o1, o2 = S.make_order(20261222), S.make_order(20261222)
ids_all = sorted(f"{d}|r{k}" for d in DOCS for k in range(1, 6))
check("make_order: same seed -> identical order (fixed seed)", o1 == o2)
check("make_order: 4 models x 120 ids, each (document, reply) exactly once",
      list(o1["orders"]) == [QWEN, NANO, GEM, LITE] and all(sorted(v) == ids_all for v in o1["orders"].values()))
check("make_order: shuffled (not file order) and different per model",
      o1["orders"][QWEN] != ids_all and len({tuple(v) for v in o1["orders"].values()}) == 4)
check("make_order: another seed -> another order", S.make_order(1)["orders"][QWEN] != o1["orders"][QWEN])
real_order = HERE / "run_order.json"
check("real run_order.json exists and equals make_order(seed 20261222)",
      real_order.is_file() and json.loads(real_order.read_text(encoding="utf-8")) == o1)
check("24 built prompt hashes pinned = build report rev1", all(
    S.PROMPT_SHA[d] == hashlib.sha256(PROMPTS[d].encode("utf-8")).hexdigest() for d in DOCS) and len(S.PROMPT_SHA) == 24
      and all(S.PROMPT_SHA[d] in (ROOT / "prompt_v3_2026-12-21/build_report_2026-12-21_rev1.txt").read_text(encoding="utf-8") for d in DOCS))
check("runner imports paid_test_rev1.py pinned by hash (1eb21bd7...)", S.TEST_SHA == READ_ONLY["paid_test_2026-12-21/paid_test_rev1.py"])
check("all inherited pins match", T.check_pins() == [])

d = new_dir(order=False)
code, out = main_(["--make-order"], d)
check("--make-order writes run_order.json = make_order(seed), exit 0",
      code == 0 and json.loads((d / "run_order.json").read_text(encoding="utf-8")) == S.make_order(REAL_CFG["seed"]), out)
code, out = main_(["--make-order"], d)
check("--make-order a second time -> REFUSED (never overwrites)", code == 2 and "REFUSED" in out)
d = new_dir(order=False)
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d)
check("--run without run_order.json -> REFUSED, nothing sent", code == 2 and srv.calls == [], out)
d = new_dir()
o = json.loads((d / "run_order.json").read_text(encoding="utf-8"))
o["orders"][QWEN][0], o["orders"][QWEN][1] = o["orders"][QWEN][1], o["orders"][QWEN][0]
(d / "run_order.json").write_text(json.dumps(o), encoding="utf-8")
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d)
check("--run with a changed run_order.json -> REFUSED, nothing sent", code == 2 and srv.calls == [] and "run_order" in out, out)
d = new_dir()
c = json.loads((d / "round_config_rev1.json").read_text(encoding="utf-8")); del c["caps_usd"][GEM]
(d / "round_config_rev1.json").write_text(json.dumps(c), encoding="utf-8")
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d)
check("config with a cap missing -> REFUSED, nothing sent", code == 2 and srv.calls == [], out)

# ================================================================== 2. a full model run (Flash-Lite, 120 calls)
print("\n== full run: Flash-Lite, 120 calls")
srv = FakeServer()
code, out, d, waits = run(LITE, srv)
L = log(d, LITE)
check("Flash-Lite full run: exit 0, 120 chat calls", code == 0 and srv.n_chat() == 120, (code, out[-500:]))
check("each document sent exactly 5 times", all(sum(c["doc"] == x for c in srv.chat_log) == 5 for x in DOCS))
check("calls sent in run_order.json order", started_ids(d, LITE) == order_of(d, LITE))
check("each request body = paid_test_rev1 build_body (strict schema, pin, no temperature), timeout 1800",
      all(c["body"] == T.build_body(LITE, PROMPTS[c["doc"]]) for c in srv.chat_log)
      and all(x["timeout"] == 1800 for x in srv.calls if x["url"].endswith("/chat/completions")))
check("Authorization uses the OpenRouter key only",
      all({k.lower(): v for k, v in c["headers"].items()}.get("authorization") == "Bearer " + FAKE_OR for c in srv.chat_log))
bal = ev(d, LITE, "balance")
check("balance read before, after every 10 calls (12x) and at the end = 14 reads, all printed",
      [b["when"] for b in bal] == ["before"] + ["every_10"] * 12 + ["end"] and out.count("OpenRouter balance") == 14,
      [b["when"] for b in bal])
check("every spend check matches (no lag), no wait", all(r["verdict"] == "match" for r in ev(d, LITE, "spend_check")) and waits == [])
check("every log record says phase 'pilot'", all(r.get("phase") == "pilot" for r in L if r.get("event") != "model_closed"))
check("run_start carries the PILOT label, config sha and runner sha",
      ev(d, LITE, "run_start") and "PILOT" in ev(d, LITE, "run_start")[0]["label"]
      and ev(d, LITE, "run_start")[0]["config_sha256"] == sha(d / "round_config_rev1.json")
      and ev(d, LITE, "run_start")[0]["runner_sha256"] == sha(HERE / "run_round_rev1.py"))
check("screen says PILOT", "PILOT" in out)
check("120 raw replies saved, one per call", len(list((d / "raw" / T.safe(LITE)).glob("*.json"))) == 120)
r0 = ev(d, LITE, "result")[0]
check("result records id, doc, reply, attempt, HTTP 200, outcome ok, category answered, cost, tokens, raw sha",
      r0["http_status"] == 200 and r0["outcome"] == "ok" and r0["category"] == "answered" and r0["cost_usd"] == 0.001
      and r0["attempt"] == 1 and re.fullmatch(r"DOC-\d\d\|r[1-5]", r0["id"]) and r0["prompt_tokens"] == 1900
      and r0["raw_sha256"] == sha(d / r0["raw_file"]), r0)
ck = ev(d, LITE, "checks")[0]
check("checks record: parse ok, scores, copied 2 of 2, no_separator 0, judge input built, same as v2",
      ck["parse"]["status"] == "ok" and ck["items"]["copied_found_n"] == 2 and ck["items"]["copied_total"] == 2
      and ck["items"]["no_separator_n"] == 0 and ck["items"]["judge_input_built"] and ck["items"]["v2_path_identical"], ck["items"])
check("model spent = 120 x $0.001", abs(S.model_spent(d, LITE) - 0.12) < 1e-9, S.model_spent(d, LITE))
check("screen never shows reply text (no copied sentence on screen)", all(sentences(x)[0] not in out for x in DOCS))
srv2 = FakeServer()
code2, out2, _, _ = run(LITE, srv2, d=d)
check("second run after all 120 are done: nothing to send, exit 0, no network at all", code2 == 0 and srv2.calls == [], out2[-300:])

# ================================================================== 3. kill and restart
print("\n== kill and restart (no call ever sent twice)")
srv = FakeServer(behave=at({7, 23, 58}, "crash"))
d = new_dir()
codes = []
for _ in range(8):
    code, out, d, _ = run(QWEN, srv, d=d)
    codes.append(code)
    if code != "crash":
        break
oq = order_of(d, QWEN)
st = states(d, QWEN)
check("killed 3 times, then the 4th session finishes (exit 0)", codes == ["crash", "crash", "crash", 0], codes)
check("server got exactly 120 chat calls over all sessions", srv.n_chat() == 120, srv.n_chat())
check("each document reached the server exactly 5 times (nothing sent twice)", all(sum(c["doc"] == x for c in srv.chat_log) == 5 for x in DOCS))
check("each id has exactly one 'started' record, in run order", started_ids(d, QWEN) == oq)
unclear = sorted(i for i, s in st.items() if s["state"] == "unclear")
check("the 3 killed calls are 'unclear' (sent, no recorded answer) = run-order positions 7, 23, 58",
      unclear == sorted([oq[6], oq[22], oq[57]]), unclear)
check("117 done, 3 unclear, 0 new", sum(s["state"] == "done" for s in st.values()) == 117 and sum(s["state"] == "new" for s in st.values()) == 0)
wq = T.worst_case(QWEN, PROMPTS["DOC-01"])
exp = 117 * 0.001 + sum(T.worst_case(QWEN, PROMPTS[i.split("|")[0]]) for i in unclear)
check("unclear calls counted at their worst case in the model spend", abs(S.model_spent(d, QWEN) - exp) < 1e-9, (S.model_spent(d, QWEN), exp))
check("no ALARM: the killed calls' real cost is covered by their worst case", not (d / "ALARM_STOP.json").exists())
srv2 = FakeServer()
code2, out2, _, _ = run(QWEN, srv2, d=d)
check("another run: unclear calls are NOT re-sent (0 chat calls)", srv2.n_chat() == 0, out2[-300:])
code3, out3, _, _ = run(QWEN, FakeServer(), d=d, extra=("--retry-rejected",))
check("--retry-rejected does not re-send unclear calls either", "nothing" in out3.lower() and code3 == 0, out3[-200:])
KILL_DIR = d
srv = FakeServer()
code, out, _, _ = run(NANO, srv, d=d, extra=("--max-calls", "1"))
check("order rule: Qwen has every id attempted (3 unclear) -> Nano allowed", code == 0 and srv.n_chat() == 1, out[-300:])

print("\n== recovery from a raw file (killed after the reply was saved)")
d = new_dir()
oq = order_of(d, QWEN)
x = oq[0]
xd, xr = x.split("|")
raw_body = json.dumps({"id": "gen-r", "provider": "Alibaba", "model": QWEN,
                       "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": reply_json(xd)}}],
                       "usage": {"prompt_tokens": 1900, "completion_tokens": 3000, "cost": 0.0013}}).encode("utf-8")
(d / "raw" / T.safe(QWEN)).mkdir(parents=True)
rawp = d / "raw" / T.safe(QWEN) / f"{xd}_{xr}_try1.json"
rawp.write_bytes(raw_body)
with open(d / "logs" / (T.safe(QWEN) + ".jsonl"), "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"event": "started", "id": x, "doc": xd, "reply": int(xr[1:]), "attempt": 1, "worst_case_usd": wq,
                         "model": QWEN, "phase": "pilot", "t": "2026-12-22T00:00:00+00:00"}) + "\n")
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d, extra=("--max-calls", "1"))
rec = [r for r in ev(d, QWEN, "result") if r["id"] == x]
check("recovery: result rebuilt from the raw file (recovered True, outcome ok, cost 0.0013), id not sent",
      len(rec) == 1 and rec[0].get("recovered") is True and rec[0]["outcome"] == "ok" and rec[0]["cost_usd"] == 0.0013
      and x not in started_ids(d, QWEN)[1:], rec)
check("recovery: the one new call is the next id in order", started_ids(d, QWEN) == [x, oq[1]] and srv.n_chat() == 1)
check("recovery: raw file unchanged", rawp.read_bytes() == raw_body)
d = new_dir()
oq = order_of(d, QWEN); x = oq[0]; xd, xr = x.split("|")
(d / "raw" / T.safe(QWEN)).mkdir(parents=True)
(d / "raw" / T.safe(QWEN) / f"{xd}_{xr}_try1.json").write_bytes(b'{"error":{"message":"Rate limit","code":429}}')
with open(d / "logs" / (T.safe(QWEN) + ".jsonl"), "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"event": "started", "id": x, "doc": xd, "reply": 1, "attempt": 1, "worst_case_usd": wq,
                         "model": QWEN, "phase": "pilot", "t": "2026-12-22T00:00:00+00:00"}) + "\n")
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d, extra=("--max-calls", "1"))
check("raw file with an error body (no answer): stays unclear, not re-sent", states(d, QWEN)[x]["state"] == "unclear"
      and started_ids(d, QWEN).count(x) == 1 and srv.n_chat() == 1)

# ================================================================== 4. --max-calls
print("\n== --max-calls")
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "10"))
check("--max-calls 10: exactly 10 calls = first 10 in order, exit 0", code == 0 and srv.n_chat() == 10
      and started_ids(d, QWEN) == order_of(d, QWEN)[:10], (code, out[-300:]))
check("--max-calls 10: balance before, at 10, at the end", [b["when"] for b in ev(d, QWEN, "balance")] == ["before", "every_10", "end"])
srv2 = FakeServer(base=5.0 + 0.01)
code, out, d, _ = run(QWEN, srv2, d=d, extra=("--max-calls", "10"))
check("second --max-calls 10: the next 10 in order, none repeated", code == 0 and srv2.n_chat() == 10
      and started_ids(d, QWEN) == order_of(d, QWEN)[:20], out[-300:])
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "0"))
check("--max-calls 0 -> REFUSED", code == 2 and srv.calls == [])

# ================================================================== 5. stop rules (copy check is recorded only)
print("\n== stop rules")


def stop_rule(d, model):
    s = ev(d, model, "stop")
    return s[-1]["rule"] if s else None


srv = FakeServer(behave=at({1}, "schema"))
code, out, d, _ = run(QWEN, srv)
x = order_of(d, QWEN)[0]
check("schema refused on call 1 -> STOP at once (exit 1), 1 call, rule schema_refused", code == 1 and srv.n_chat() == 1
      and stop_rule(d, QWEN) == "schema_refused", (code, out[-300:]))
check("schema refused: the id is 'rejected' (no answer, retry possible only with --retry-rejected)", states(d, QWEN)[x]["state"] == "rejected")
srv = FakeServer(behave=at({3}, "pin"))
code, out, d, _ = run(QWEN, srv)
check("provider mismatch on call 3 -> STOP (exit 1), 3 calls, rule pin_mismatch", code == 1 and srv.n_chat() == 3 and stop_rule(d, QWEN) == "pin_mismatch")
srv = FakeServer(behave=at({2}, "pin"))
code, out, d, _ = run(NANO, srv, d=new_dir((QWEN,)))
check("Nano: other model returned on call 2 -> STOP, rule pin_mismatch", code == 1 and srv.n_chat() == 2 and stop_rule(d, NANO) == "pin_mismatch")
srv = FakeServer(behave=at({2}, "401"))
code, out, d, _ = run(QWEN, srv)
check("HTTP 401 on call 2 -> STOP (exit 1), rule auth", code == 1 and srv.n_chat() == 2 and stop_rule(d, QWEN) == "auth")
check("HTTP 401 body echoing the key in use: no key piece anywhere on screen or in any file",
      not leaks(all_text(d, out), FAKE_OR), leaks(all_text(d, out), FAKE_OR)[:3])
srv = FakeServer(behave=at({2, 3, 4}, "429"))
code, out, d, _ = run(QWEN, srv)
check("3 no-answer errors in a row (429) -> STOP after call 4, rule no_answer_errors_in_a_row",
      code == 1 and srv.n_chat() == 4 and stop_rule(d, QWEN) == "no_answer_errors_in_a_row", (code, srv.n_chat()))
srv2 = FakeServer()
code2, out2, _, _ = run(QWEN, srv2, d=d, extra=("--max-calls", "2"))
oq = order_of(d, QWEN)
check("restart after that stop: continues with new ids, the 3 rejected ids are not re-sent",
      code2 == 0 and started_ids(d, QWEN) == oq[:6], started_ids(d, QWEN))
srv = FakeServer(behave=at({1, 3, 5}, "500"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "8"))
check("errors not in a row (1, 3, 5 of 8) -> no stop, exit 0, 8 calls", code == 0 and srv.n_chat() == 8, out[-200:])
srv = FakeServer(behave=at(set(range(1, 20, 2)), "500"))
code, out, d, _ = run(QWEN, srv)
check("10 no-answer errors (HTTP 500) in total (not in a row) -> STOP at the 10th (call 19), rule no_answer_errors_total",
      code == 1 and srv.n_chat() == 19 and stop_rule(d, QWEN) == "no_answer_errors_total", (code, srv.n_chat()))
srv2 = FakeServer()
code2, out2, _, _ = run(QWEN, srv2, d=d)
check("after 10 errors in total: a new run is REFUSED (exit 2), nothing sent", code2 == 2 and srv2.calls == [], out2[-200:])
srv = FakeServer(behave=at({2}, "cut"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "5"))
check("1 cut-off reply -> recorded, no stop (exit 0, 5 calls)", code == 0 and srv.n_chat() == 5
      and [r["category"] for r in ev(d, QWEN, "result")].count("cut_off") == 1)
srv = FakeServer(behave=at({2, 4}, "cut"))
code, out, d, _ = run(QWEN, srv)
check("2 cut-off replies in total -> STOP at call 4, rule cut_off_total", code == 1 and srv.n_chat() == 4 and stop_rule(d, QWEN) == "cut_off_total")
srv2 = FakeServer()
code2, out2, _, _ = run(QWEN, srv2, d=d)
check("after 2 cut-offs: a new run is REFUSED (exit 2), nothing sent", code2 == 2 and srv2.calls == [])
srv = FakeServer(behave=at({1, 2, 3}, "empty"))
code, out, d, _ = run(QWEN, srv)
check("3 empty replies in a row -> STOP at call 3, rule empty_in_a_row", code == 1 and srv.n_chat() == 3 and stop_rule(d, QWEN) == "empty_in_a_row")
srv = FakeServer(behave=at({1, 2}, "empty"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "5"))
check("2 empty then normal -> no stop (exit 0, 5 calls)", code == 0 and srv.n_chat() == 5)
srv = FakeServer(behave=at({1, 2, 3, 4, 5}, "unreadable"))
code, out, d, _ = run(QWEN, srv)
check("5 unreadable JSON replies in a row -> STOP at call 5, rule unreadable_json_in_a_row",
      code == 1 and srv.n_chat() == 5 and stop_rule(d, QWEN) == "unreadable_json_in_a_row")
srv = FakeServer(behave=at({1, 2, 3, 4}, "unreadable"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "6"))
check("4 unreadable then normal -> no stop (exit 0, 6 calls)", code == 0 and srv.n_chat() == 6)
srv = FakeServer(behave=lambda n, m, dd: {1: "changed", 2: "nosep", 3: "badscore"}.get(n, "ok"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "6"))
cks = ev(d, QWEN, "checks")
check("COPY CHECK ONLY RECORDED: changed sentence, missing ' - ', a score of 5 -> no stop (exit 0, 6 calls, no stop record)",
      code == 0 and srv.n_chat() == 6 and not ev(d, QWEN, "stop"), (code, out[-300:]))
check("recorded: call 1 copied_found 1 of 2, copied_all_found False", cks[0]["items"]["copied_found_n"] == 1
      and cks[0]["items"]["copied_all_found"] is False, cks[0]["items"])
check("recorded: call 2 no_separator_n 1", cks[1]["items"]["no_separator_n"] == 1, cks[1]["items"])
check("recorded: call 3 parse 'needs a look', category still answered", cks[2]["parse"]["status"] == "needs a look"
      and ev(d, QWEN, "result")[2]["category"] == "answered")
srv = FakeServer(behave=at({2}, "timeout"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "4"))
x = order_of(d, QWEN)[1]
check("timeout -> no-answer error, the run goes on (exit 0, 4 calls)", code == 0 and srv.n_chat() == 4)
check("timeout -> id 'unclear', counted at worst case", states(d, QWEN)[x]["state"] == "unclear"
      and abs(S.model_spent(d, QWEN) - (3 * 0.001 + T.worst_case(QWEN, PROMPTS[x.split("|")[0]]))) < 1e-9)
TIMEOUT_DIR = d

# ================================================================== 6. caps
print("\n== caps (model, round, OpenRouter limit remaining)")
srv = FakeServer(cost={QWEN: 0.1})
code, out, d, _ = run(QWEN, srv)
check("model cap $1 with $0.10 calls: 10 sent (0.9 + 0.047 fits; 1.0 + 0.047 does not) -> STOP, scope model",
      code == 1 and srv.n_chat() == 10 and ev(d, QWEN, "cap_stop") and ev(d, QWEN, "cap_stop")[-1]["scope"] == "model", (code, srv.n_chat()))
srv = FakeServer(cost={QWEN: 0.1})
code, out, d, _ = run(QWEN, srv, d=new_dir(cfg={"round_cap_usd": 0.5}))
check("round cap $0.50 with $0.10 calls: 5 sent -> STOP, scope round", code == 1 and srv.n_chat() == 5
      and ev(d, QWEN, "cap_stop")[-1]["scope"] == "round", (code, srv.n_chat()))
d = new_dir(cfg={"round_cap_usd": 0.5})
with open(d / "logs" / (T.safe(LITE) + ".jsonl"), "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"event": "started", "id": "DOC-01|r1", "attempt": 1, "worst_case_usd": 0.165, "model": LITE}) + "\n")
    fh.write(json.dumps({"event": "result", "id": "DOC-01|r1", "attempt": 1, "outcome": "ok", "cost_usd": 0.45,
                         "http_status": 200, "model": LITE}) + "\n")
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d)
check("round cap counts every model's log: $0.45 already spent -> 3 Qwen calls fit under $0.50", code == 1 and srv.n_chat() == 3, srv.n_chat())
srv = FakeServer(limit=5.0 + 0.2)
code, out, d, _ = run(GEM, srv)
check("OpenRouter limit remaining $0.20 < Gemini worst case $0.249 -> STOP before call 1, scope openrouter_limit",
      code == 1 and srv.n_chat() == 0 and ev(d, GEM, "cap_stop")[-1]["scope"] == "openrouter_limit", (code, out[-300:]))
srv = FakeServer(limit=5.0 + 0.3, lag=1, cost={GEM: 0.03})
code, out, d, _ = run(GEM, srv)
check("limit remaining minus costs not yet shown (lag): $0.30 -> 2 calls of $0.03, then STOP", code == 1 and srv.n_chat() == 2
      and ev(d, GEM, "cap_stop")[-1]["scope"] == "openrouter_limit", (code, srv.n_chat()))
srv = FakeServer(limit=0.0)
code, out, d, _ = run(NANO, srv, extra=("--max-calls", "2"))
check("Nano: no OpenRouter read at all, the OpenRouter limit does not apply (exit 0, 2 calls)",
      code == 0 and srv.n_chat() == 2 and all("openrouter" not in c["url"] for c in srv.calls))
check("Nano: request to Mistral, Mistral key, body = build_body, cost computed from tokens",
      all(c["body"] == T.build_body(NANO, PROMPTS[c["doc"]]) for c in srv.chat_log)
      and all({k.lower(): v for k, v in c["headers"].items()}.get("authorization") == "Bearer " + FAKE_MI for c in srv.chat_log)
      and abs(ev(d, NANO, "result")[0]["cost_usd"] - (1900 * 0.105e-6 + 900 * 0.30e-6)) < 1e-12)

# ================================================================== 7. balance reads and the usage lag
print("\n== balance every 10 calls; usage lag")
srv = FakeServer()
code, out, d, waits = run(QWEN, srv, extra=("--max-calls", "30"))
check("30 calls, no lag: reads before, at 10, 20, 30, end; all match; no wait",
      [b["when"] for b in ev(d, QWEN, "balance")] == ["before", "every_10", "every_10", "every_10", "end"]
      and all(r["verdict"] == "match" for r in ev(d, QWEN, "spend_check")) and waits == [], [b["when"] for b in ev(d, QWEN, "balance")])
srv = FakeServer(lag=1, lag_resolves_on_sleep=True, cost={QWEN: 0.01})
code, out, d, waits = run(QWEN, srv, extra=("--max-calls", "20"))
check("lag of 1 call: at 10 and 20 'smaller' -> note only, no wait; end: wait 60, re-read matches; exit 0",
      code == 0 and waits == [60] and [r["verdict"] for r in ev(d, QWEN, "spend_check")] == ["match", "smaller", "smaller", "smaller", "match"]
      and not (d / "ALARM_STOP.json").exists(), ([r["verdict"] for r in ev(d, QWEN, "spend_check")], waits))
srv = FakeServer(lag=1, cost={QWEN: 0.01})
code, out, d, waits = run(QWEN, srv, extra=("--max-calls", "10"))
check("lag that does not clear: end waits 60 then 120, note only, exit 0, no ALARM",
      code == 0 and waits == [60, 120] and ev(d, QWEN, "spend_check")[-1]["verdict"] == "smaller"
      and ev(d, QWEN, "spend_check")[-1].get("note") and not (d / "ALARM_STOP.json").exists(), (code, waits))
srv.lag = 0
code2, out2, _, waits2 = run(QWEN, srv, d=d, extra=("--max-calls", "10"))
check("next session after a lagging end: the lagged cost shows up, but no false 'bigger' (round-wide baseline)",
      code2 == 0 and waits2 == [] and [r["verdict"] for r in ev(d, QWEN, "spend_check")][-3:] == ["match", "match", "match"]
      and not (d / "ALARM_STOP.json").exists(), [r["verdict"] for r in ev(d, QWEN, "spend_check")])
check("round baseline written once (round_baseline.json) with the first usage read", json.loads(
    (d / "round_baseline.json").read_text(encoding="utf-8"))["usage"] == 5.0)


def extra_spend(n, m, dd):
    if n == 5:
        srv.extra += 0.05
    return "ok"


srv = FakeServer(behave=extra_spend)
code, out, d, waits = run(QWEN, srv)
check("someone else spends $0.05 on the key: at call 10 'bigger' -> wait 60 -> still bigger -> ALARM, exit 1",
      code == 1 and srv.n_chat() == 10 and waits == [60] and (d / "ALARM_STOP.json").is_file() and "ALARM" in out, (code, srv.n_chat(), waits))
code2, out2, _, _ = run(QWEN, FakeServer(), d=d)
code3, out3, _, _ = run(NANO, FakeServer(), d=d)
check("after an ALARM every later run (any model) is REFUSED", code2 == 2 and code3 == 2)
code4, out4 = main_(["--status"], d)
check("--status shows the ALARM", code4 == 0 and "ALARM" in out4)
srv = FakeServer(key_fail={2})
code, out, d, waits = run(QWEN, srv, extra=("--max-calls", "10"))
check("balance read fails once at call 10, the re-read works -> go on (exit 0), waits [60]", code == 0 and waits == [60]
      and not (d / "ALARM_STOP.json").exists(), (code, waits))
srv = FakeServer(key_fail={2, 3})
code, out, d, waits = run(QWEN, srv, extra=("--max-calls", "20"))
check("balance read fails twice at call 10 -> ALARM, exit 1, no more calls", code == 1 and srv.n_chat() == 10
      and (d / "ALARM_STOP.json").is_file(), (code, srv.n_chat()))
srv = FakeServer(key_fail={1})
code, out, d, waits = run(QWEN, srv)
check("balance read before the run fails -> STOP, nothing sent, no ALARM", code == 1 and srv.n_chat() == 0
      and not (d / "ALARM_STOP.json").exists())
srv = FakeServer(limit=None)
code, out, d, waits = run(QWEN, srv, extra=("--max-calls", "3"))
check(f"key with no limit: runs (exit 0) and prints '{NONE_SET}'", code == 0 and srv.n_chat() == 3 and NONE_SET in out, out[:400])

# ================================================================== 8. --retry-rejected
print("\n== --retry-rejected")
srv = FakeServer(behave=at({2}, "429"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "5"))
oq = order_of(d, QWEN); x = oq[1]
check("429 on call 2 of 5: exit 0, id is 'rejected'", code == 0 and states(d, QWEN)[x]["state"] == "rejected")
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d, extra=("--max-calls", "3"))
check("normal resume does not re-send the rejected id", started_ids(d, QWEN) == oq[:8] and started_ids(d, QWEN).count(x) == 1)
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d, extra=("--retry-rejected",))
check("--retry-rejected sends ONLY the rejected id, once, attempt 2, with a rerun_allowed note",
      code == 0 and srv.n_chat() == 1 and started_ids(d, QWEN).count(x) == 2
      and [r["attempt"] for r in ev(d, QWEN, "started") if r["id"] == x] == [1, 2]
      and any(r["id"] == x for r in ev(d, QWEN, "rerun_allowed")), (code, srv.n_chat(), out[-300:]))
check("after the retry the id is 'done'", states(d, QWEN)[x]["state"] == "done")
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d, extra=("--retry-rejected",))
check("--retry-rejected again: nothing to send", code == 0 and srv.n_chat() == 0)
srv = FakeServer(behave=at({2}, "500"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "3"))
x = order_of(d, QWEN)[1]
run(QWEN, FakeServer(behave=at({1}, "500")), d=d, extra=("--retry-rejected",))
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d, extra=("--retry-rejected",))
check("an id refused twice with HTTP 500 is never sent a third time (only ONE re-send after a non-429 refusal)", srv.n_chat() == 0 and started_ids(d, QWEN).count(x) == 2)
srv = FakeServer()
code, out, _, _ = run(QWEN, srv, d=TIMEOUT_DIR, extra=("--retry-rejected",))
check("a timed-out (unclear) id is never retried", srv.n_chat() == 0)
code, out = main_(["--dry-run", "--model", QWEN, "--retry-rejected"], new_dir())
check("--retry-rejected without --run -> REFUSED", code == 2)

# ================================================================== 9. --status, --dry-run, --balance, order rule, --close
print("\n== --status, --dry-run, --balance, order rule, --close")
orig_load = T.load_key
T.load_key = lambda *a, **k: (_ for _ in ()).throw(AssertionError("key read"))
srv = FakeServer()
before = tree_hashes(KILL_DIR)
code, out = main_(["--status"], KILL_DIR, srv)
T.load_key = orig_load
oq = order_of(KILL_DIR, QWEN)
check("--status: exit 0, no network, no key read, nothing written", code == 0 and srv.calls == [] and tree_hashes(KILL_DIR) == before, out[-300:])
check("--status: says PILOT; Qwen done 117, unclear 3, new 0", "PILOT" in out and re.search(r"qwen/qwen4-35b-a3b.*done 117", out)
      and re.search(r"qwen/qwen4-35b-a3b.*unclear 3", out) and re.search(r"qwen/qwen4-35b-a3b.*new 0", out), out)
check("--status: lists the 3 unclear ids", all(i in out for i in (oq[6], oq[22], oq[57])))
check("--status: Nano new 119, Flash-Lite role baseline, round cap $10", re.search(r"mistral-5-nano.*new 119", out)
      and "baseline" in out and "$10" in out, out)
d = new_dir()
T.load_key = lambda *a, **k: (_ for _ in ()).throw(AssertionError("key read"))
for m in (QWEN, NANO, GEM, LITE):
    srv = FakeServer()
    before = tree_hashes(d)
    code, out = main_(["--dry-run", "--model", m], d, srv)
    check(f"--dry-run {m}: exit 0, no network, no key read, nothing written", code == 0 and srv.calls == [] and tree_hashes(d) == before, out[-300:])
    check(f"--dry-run {m}: shows PILOT, max_tokens, worst case, the model cap, 120 left", "PILOT" in out
          and str(T.max_tokens(m)) in out and "worst case" in out and f"${REAL_CFG['caps_usd'][m]:g}" in out and "120" in out, out)
T.load_key = orig_load
srv = FakeServer(limit=None, free_tier=True)
before = tree_hashes(d)
code, out = main_(["--balance"], d, srv)
lines = out.splitlines()
check("--balance: 1 GET to /key, 4 lines, nothing written", code == 0 and len(srv.calls) == 1 and srv.calls[0]["url"].endswith("/key")
      and len(lines) == 4 and tree_hashes(d) == before, out)
check(f"--balance no-limit key: '{NONE_SET}', free-tier yes, no label, no key piece",
      lines[1] == "[balance] " + NONE_SET and lines[3] == "[balance] free-tier key: yes" and "label" not in out.lower()
      and not leaks(out, FAKE_OR), lines)
srv = FakeServer()
code, out, d, _ = run(NANO, srv, d=new_dir(), extra=("--max-calls", "1"))
check("ANY ORDER (rev1): Nano first in a fresh round -> allowed (exit 0, 1 call)", code == 0 and srv.n_chat() == 1, out[-300:])
code, out = main_(["--close", "--model", QWEN], d)
check("--close without --i-approve -> REFUSED", code == 2 and not ev(d, QWEN, "model_closed"))
code, out = main_(["--close", "--model", QWEN, "--i-approve"], d)
check("--close --i-approve: writes one model_closed record, exit 0", code == 0 and len(ev(d, QWEN, "model_closed")) == 1
      and ev(d, QWEN, "model_closed")[0]["phase"] == "pilot")
srv = FakeServer()
code, out, d, _ = run(NANO, srv, d=d, extra=("--max-calls", "1"))
check("after Qwen is closed, Nano is allowed", code == 0 and srv.n_chat() == 1, out[-300:])
srv = FakeServer()
code, out, d, _ = run(LITE, srv, d=new_dir(), extra=("--max-calls", "1"))
check("ANY ORDER (rev1): Flash-Lite first in a fresh round -> allowed", code == 0 and srv.n_chat() == 1, out[-300:])
code, out = main_(["--run", "--model", QWEN], new_dir())
check("--run without --i-approve -> REFUSED", code == 2)
code, out = main_(["--run", "--model", "qwen/qwen3.8-27b", "--i-approve"], new_dir())
check("a model not in the round -> REFUSED", code == 2)
d = new_dir()
(d / "fake_env.txt").write_text("MISTRAL_API_KEY=" + FAKE_MI + "\n", encoding="utf-8")
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d)
check("OpenRouter key missing -> STOP, nothing sent", code == 1 and srv.calls == [])


# ================================================================== 9b. rev1: round.lock, any order, 429 counted apart, re-sends
print("\n== rev1: round.lock")
LOCK = "round.lock"
d = new_dir()
seen = {}


def peek(n, m, dd):
    if n == 1:
        p = d / LOCK
        seen["exists"] = p.is_file()
        seen["model"] = json.loads(p.read_text(encoding="utf-8")).get("model") if p.is_file() else None
        seen["second"] = main_(["--run", "--model", NANO, "--i-approve", "--max-calls", "1"], d, FakeServer())
    return "ok"


srv = FakeServer(behave=peek)
code, out, d, _ = run(QWEN, srv, d=d, extra=("--max-calls", "2"))
check("lock: round.lock exists during the run and names the model", seen.get("exists") is True and seen.get("model") == QWEN, seen)
check("lock: a second run started while the first one runs is REFUSED (exit 2), nothing sent",
      seen["second"][0] == 2 and "round.lock" in seen["second"][1] and not ev(d, NANO, "started"), seen.get("second"))
check("lock: removed at the end of the run (exit 0)", code == 0 and not (d / LOCK).exists())
srv = FakeServer(behave=at({1}, "crash"))
code, out, d, _ = run(QWEN, srv)
check("lock: removed even when the run is killed by Ctrl-C (KeyboardInterrupt)", code == "crash" and not (d / LOCK).exists())
srv = FakeServer(behave=lambda n, m, dd: "429" if n <= 3 else "ok")
code, out, d, _ = run(QWEN, srv)
check("lock: removed after a stop rule (exit 1)", code == 1 and not (d / LOCK).exists())
d = new_dir()
(d / LOCK).write_text(json.dumps({"pid": 99999, "model": GEM, "t": "2026-12-22T10:00:00+00:00", "token": "old"}) + "\n", encoding="utf-8")
lock_bytes = (d / LOCK).read_bytes()
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d)
check("stale lock: --run REFUSED (exit 2), nothing sent, lock left as it was", code == 2 and srv.calls == []
      and (d / LOCK).read_bytes() == lock_bytes and "round.lock" in out, out)
code, out = main_(["--status"], d)
check("stale lock: --status shows it (LOCK, model, time) and says to remove it by hand", code == 0 and "LOCK" in out
      and GEM in out and "2026-12-22T10:00:00" in out and "by hand" in out, out)
code, out = main_(["--close", "--model", QWEN, "--i-approve"], d)
check("stale lock: --close REFUSED", code == 2 and not ev(d, QWEN, "model_closed"))
code, out = main_(["--dry-run", "--model", QWEN], d)
check("stale lock: --dry-run still works (read only) and mentions the lock", code == 0 and "round.lock" in out)
(d / LOCK).unlink()
srv = FakeServer()
code, out, d, _ = run(QWEN, srv, d=d, extra=("--max-calls", "1"))
check("after the stale lock is removed by hand: --run works", code == 0 and srv.n_chat() == 1)

print("\n== rev1: any order; baseline and round cap do not depend on the order")
d = new_dir()
srv = FakeServer()
code, out, d, _ = run(NANO, srv, d=d, extra=("--max-calls", "2"))
check("Nano first: runs, and writes NO balance baseline (Mistral route)", code == 0 and srv.n_chat() == 2 and not (d / "round_baseline.json").exists())
srv = FakeServer()  # Mistral charges never show in OpenRouter usage: a fresh fake for the OpenRouter models
code, out, d, _ = run(GEM, srv, d=d, extra=("--max-calls", "2"))
check("Gemini 3.8 Flash next: writes the baseline (model gemini, usage 5.0)", code == 0 and json.loads(
    (d / "round_baseline.json").read_text(encoding="utf-8"))["model"] == GEM and json.loads(
    (d / "round_baseline.json").read_text(encoding="utf-8"))["usage"] == 5.0)
code, out, d, waits = run(LITE, srv, d=d, extra=("--max-calls", "2"))
code2, out2, d, waits2 = run(QWEN, srv, d=d, extra=("--max-calls", "2"))
check("Flash-Lite then Qwen on the same key: every spend check matches, no ALARM",
      code == 0 and code2 == 0 and all(r["verdict"] == "match" for m in (GEM, LITE, QWEN) for r in ev(d, m, "spend_check"))
      and not (d / "ALARM_STOP.json").exists())
check("round spent counts all four logs whatever the order", abs(S.round_spent(d) - (6 * 0.001 + 2 * (1900 * 0.105e-6 + 900 * 0.30e-6))) < 1e-9,
      S.round_spent(d))
srv = FakeServer(cost={GEM: 0.1})
d2 = new_dir(cfg={"round_cap_usd": 0.5})
run(GEM, srv, d=d2, extra=("--max-calls", "3"))
srv = FakeServer(base=5.3, cost={QWEN: 0.05})
code, out, d2, _ = run(QWEN, srv, d=d2)
check("round cap with Gemini run first ($0.30 spent): Qwen at $0.05 a call sends 4 (0.45 + 0.047 fits, 0.50 + 0.047 not) -> STOP, scope round",
      code == 1 and srv.n_chat() == 4 and ev(d2, QWEN, "cap_stop")[-1]["scope"] == "round", (code, srv.n_chat(), S.round_spent(d2)))

print("\n== rev1: HTTP 429 counted apart")
srv = FakeServer(behave=lambda n, m, dd: {1: "429", 2: "500", 3: "429"}.get(n, "ok"))
code, out, d, _ = run(QWEN, srv)
check("429, 500, 429 in a row -> STOP at call 3, rule no_answer_errors_in_a_row (429 still in the row)",
      code == 1 and srv.n_chat() == 3 and ev(d, QWEN, "stop")[-1]["rule"] == "no_answer_errors_in_a_row")
srv = FakeServer(behave=at(set(range(1, 20, 2)), "429"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "20"))
cnt = S.counts(d, QWEN)
check("10 scattered 429s -> NO stop (not in the 10-in-total), exit 0, 20 calls", code == 0 and srv.n_chat() == 20, (code, srv.n_chat()))
check("counts: no-answer errors 0, rate-limited 10", cnt["no_answer_errors"] == 0 and cnt["rate_limited"] == 10, cnt)
code, out = main_(["--status"], d)
check("--status shows 'no-answer errors 0/10' and '429s 10/20' for Qwen",
      re.search(r"qwen/qwen4-35b-a3b.*no-answer errors 0/10", out) and re.search(r"qwen/qwen4-35b-a3b.*429s 10/20", out), out)
srv = FakeServer(behave=at(set(range(1, 40, 2)), "429"))
code, out, d, _ = run(QWEN, srv)
check("20 x 429 in total (scattered) -> STOP at the 20th (call 39), rule rate_limited_total",
      code == 1 and srv.n_chat() == 39 and ev(d, QWEN, "stop")[-1]["rule"] == "rate_limited_total", (code, srv.n_chat()))
srv2 = FakeServer()
code2, out2, _, _ = run(QWEN, srv2, d=d)
check("after 20 x 429 in total: a new run is REFUSED (exit 2), nothing sent", code2 == 2 and srv2.calls == [], out2[-200:])
srv = FakeServer(behave=lambda n, m, dd: {1: "500", 2: "429", 3: "ok", 4: "500", 5: "500"}.get(n, "ok"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "6"))
check("mixed: three 500s + one 429 -> no-answer errors 3, rate-limited 1", S.counts(d, QWEN)["no_answer_errors"] == 3
      and S.counts(d, QWEN)["rate_limited"] == 1, S.counts(d, QWEN))
srv = FakeServer(behave=at({1}, "body429"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "3"))
r1 = ev(d, QWEN, "result")[0]
check("HTTP 200 with an error body code 429: counted as rate-limited (not in the 10), category no_answer_error",
      r1["outcome"] == "api_error" and r1["category"] == "no_answer_error" and r1.get("rate_limited") is True
      and S.counts(d, QWEN) == {"no_answer_errors": 0, "cut_offs": 0, "rate_limited": 1}, (r1, S.counts(d, QWEN)))
check("HTTP 200 error body: NOT re-sendable (check C rule: only HTTP >= 400 counts as refused before an answer)",
      states(d, QWEN)[order_of(d, QWEN)[0]]["state"] == "done")

print("\n== rev1: re-sends (3 after a 429, 1 after any other refusal)")
srv = FakeServer(behave=at({1}, "429"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "1"))
x = order_of(d, QWEN)[0]
sends = []
for k in range(4):
    s = FakeServer(behave=lambda n, m, dd: "429")
    run(QWEN, s, d=d, extra=("--retry-rejected",))
    sends.append(s.n_chat())
check("an id refused with 429: re-sent 3 times (each refused again), then never again", sends == [1, 1, 1, 0]
      and started_ids(d, QWEN).count(x) == 4, sends)
check("each 429 re-send counts toward the 429 total (4)", S.counts(d, QWEN)["rate_limited"] == 4)
check("its attempts are 1, 2, 3, 4 and each re-send has a rerun_allowed note",
      [r["attempt"] for r in ev(d, QWEN, "started") if r["id"] == x] == [1, 2, 3, 4] and len([r for r in ev(d, QWEN, "rerun_allowed") if r["id"] == x]) == 3)
srv = FakeServer(behave=at({1}, "429"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "1"))
x = order_of(d, QWEN)[0]
run(QWEN, FakeServer(behave=lambda n, m, dd: "429"), d=d, extra=("--retry-rejected",))
s = FakeServer()
run(QWEN, s, d=d, extra=("--retry-rejected",))
check("429, 429, then answered on the 2nd re-send -> done, 3 attempts", s.n_chat() == 1 and states(d, QWEN)[x]["state"] == "done"
      and states(d, QWEN)[x]["attempts"] == 3)
srv = FakeServer(behave=at({1}, "429"))
code, out, d, _ = run(QWEN, srv, extra=("--max-calls", "1"))
x = order_of(d, QWEN)[0]
run(QWEN, FakeServer(behave=lambda n, m, dd: "500"), d=d, extra=("--retry-rejected",))
s = FakeServer()
run(QWEN, s, d=d, extra=("--retry-rejected",))
check("429 then 500 (a non-429 refusal) -> no further re-send (only ids refused ONLY with 429 get 3)", s.n_chat() == 0
      and started_ids(d, QWEN).count(x) == 2)
srv = FakeServer(behave=at({1}, "schema"))
code, out, d, _ = run(QWEN, srv)
x = order_of(d, QWEN)[0]
run(QWEN, FakeServer(behave=lambda n, m, dd: "schema"), d=d, extra=("--retry-rejected",))
s = FakeServer()
run(QWEN, s, d=d, extra=("--retry-rejected",))
check("schema refused twice -> no third send (one re-send)", s.n_chat() == 0 and started_ids(d, QWEN).count(x) == 2)

print("\n== rev1: a copy of the REAL current Qwen log carries over")
REAL_LOG = HERE / "logs" / "qwen_qwen4-35b-a3b.jsonl"
REAL_BASE = HERE / "round_baseline.json"
real_log_sha, real_base_sha = sha(REAL_LOG), sha(REAL_BASE)


def real_copy():
    d = new_dir()
    shutil.copyfile(REAL_LOG, d / "logs" / REAL_LOG.name)
    shutil.copyfile(REAL_BASE, d / "round_baseline.json")
    return d


d = real_copy()
oq = order_of(d, QWEN)
REJ = ["DOC-18|r1", "DOC-05|r2", "DOC-15|r2", "DOC-07|r2", "DOC-17|r4", "DOC-17|r2"]
check("real log: the 6 refused ids are the first 6 in run order", oq[:6] == REJ, oq[:6])
st = states(d, QWEN)
check("real log: those 6 are 'rejected' with 1 attempt each, all others new",
      all(st[i]["state"] == "rejected" and st[i]["attempts"] == 1 for i in REJ)
      and sum(s["state"] == "new" for s in S.full_states(d, QWEN, json.loads((d / "run_order.json").read_text(encoding="utf-8"))["orders"]).values()) == 114)
code, out = main_(["--status"], d)
check("real log --status: new 114, rejected 6 (re-send allowed 6), no-answer errors 0/10, 429s 6/20, spent $0",
      re.search(r"qwen/qwen4-35b-a3b.*new 114", out) and re.search(r"qwen/qwen4-35b-a3b.*rejected 6 \(re-send allowed 6\)", out)
      and re.search(r"qwen/qwen4-35b-a3b.*no-answer errors 0/10", out) and re.search(r"qwen/qwen4-35b-a3b.*429s 6/20", out)
      and "round spent $0.000000" in out, out)
srv = FakeServer(base=0.039526122)
code, out, d, waits = run(QWEN, srv, d=d, extra=("--max-calls", "2"))
new_started = started_ids(d, QWEN)[6:]
check("real log: a normal run sends the NEXT new ids (positions 7, 8), never the 6 refused ones",
      code == 0 and new_started == oq[6:8] and srv.n_chat() == 2, (code, new_started))
check("real log: the baseline carries over (first spend check of the session: match)",
      [r["verdict"] for r in ev(d, QWEN, "spend_check")][-3] == "match" and not (d / "ALARM_STOP.json").exists(),
      [r["verdict"] for r in ev(d, QWEN, "spend_check")])
s = FakeServer(base=0.039526122 + 0.002)
code, out, d, _ = run(QWEN, s, d=d, extra=("--retry-rejected",))
check("real log: --retry-rejected sends exactly the 6 refused ids, in run order, attempt 2, then all done",
      code == 0 and s.n_chat() == 6 and [r["id"] for r in ev(d, QWEN, "started")][-6:] == REJ
      and all(r["attempt"] == 2 for r in ev(d, QWEN, "started")[-6:]) and all(states(d, QWEN)[i]["state"] == "done" for i in REJ),
      (code, s.n_chat(), out[-300:]))
check("real log: costs carry over (8 calls x $0.001)", abs(S.model_spent(d, QWEN) - 0.008) < 1e-9, S.model_spent(d, QWEN))
d = real_copy()
s = FakeServer(base=0.039526122, behave=lambda n, m, dd: "429")
code, out, d, _ = run(QWEN, s, d=d, extra=("--retry-rejected",))
st = states(d, QWEN)
check("real log, Alibaba still limited: --retry-rejected stops after 3 x 429 in a row; those 3 keep 2 more re-sends",
      code == 1 and s.n_chat() == 3 and all(st[i]["attempts"] == 2 and st[i]["state"] == "rejected" for i in REJ[:3])
      and S.counts(d, QWEN)["rate_limited"] == 9, (code, s.n_chat(), S.counts(d, QWEN)))
check("real log and baseline files themselves unchanged (only copies used)", sha(REAL_LOG) == real_log_sha and sha(REAL_BASE) == real_base_sha)

# ================================================================== 10. safety
print("\n== safety")
src = (HERE / "run_round_rev1.py").read_text(encoding="utf-8")
for name, h in (("run_round.py", "37f05bba803803dc94ffcc99de8878d66915b717b160c46b6ee81bdcfad1eb42"),
                ("round_config.json", "52a9b2b6f85b0fce7c3d2656e3d7f42970c3f7cfa5bb71e5695a92e3988ee6aa"),
                ("run_order.json", "0fc5605aecbde80612c3ac8bc0d3c130af3e755753efcb64a85b0553d9aec903"),
                ("tests/test_run_round.py", "6860088aefa1b4ee74825897772cfe9bffe9c483bf73f3bb02ec6ea04afd8ac8")):
    check(f"safety: old {name} unchanged", sha(HERE / name) == h)
check("source: no temperature / reasoning / seed / top_p setting is sent",
      not re.search(r"""["'](temperature|reasoning_effort|reasoning|seed|top_p|top_k)["']\s*:""", src))
check("source: the key file path is named once", src.count('ROOT / ".env"') == 1)
check("source: no retry loop around sending", not re.search(r"for\s+\w+\s+in\s+range\([^)]*\)\s*:\s*\n[^\n]*send\(", src))
for rel, h in READ_ONLY.items():
    check(f"safety: {rel} unchanged", sha(ROOT / rel) == h)
check("safety: paid_test_2026-12-21/ folder unchanged (every file)", tree_hashes(ROOT / "paid_test_2026-12-21") == PAID_TEST_BEFORE)
check("safety: prompt_v3_2026-12-21/ folder unchanged (every file)", tree_hashes(ROOT / "prompt_v3_2026-12-21") == PROMPT_V3_BEFORE)
check("safety: no __pycache__ created", all(d_.exists() == PYCACHE_BEFORE[d_] for d_ in PYCACHE))
shutil.rmtree(TMP)
after = sorted(p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file())
check("safety: tests/_tmp removed; no other file created or removed", after == FOLDER_BEFORE, set(after) ^ set(FOLDER_BEFORE))

n_pass = sum(RESULTS)
print(f"\n{n_pass}/{len(RESULTS)} passed")
sys.exit(0 if n_pass == len(RESULTS) else 1)
