"""test_round2.py (2026-12-27): offline tests of run_round2.py, parse_round2.py and run_judge_round2.py.
Fake key, fake server, no network, the real key file is guarded, every written file goes to tests/_tmp/ (removed at the end).
Three independent parts that may run at the same time: A = settings, test calls, stops; B = full run, parser, judge; C = caps, leak
word. Run from paid_round2_2026-12-27/:  python -I -B -X utf8 tests/test_round2.py A   (then B, C)
"""
import builtins, contextlib, email.message, hashlib, importlib.util, io, json, os, re, shutil, socket, sys, urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.pop("MISTRAL_API_KEY", None)
HERE = Path(__file__).resolve().parent.parent
ROOT = HERE.parent
PART = sys.argv[1] if len(sys.argv) == 2 and sys.argv[1] in ("A", "B", "C") else sys.exit("give one part: A, B or C")
TMP = HERE / "tests" / f"_tmp_{PART}"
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


def sha(b):
    return hashlib.sha256(b).hexdigest()


def snapshot():
    """Every existing file of the project (names and hashes), except the key file, this folder and the virtual environment."""
    out = {}
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in (".venv-pilot4", ".git", ".claude", HERE.name)]
        for f in files:
            p = Path(base) / f
            if p.name != ".env":
                out[str(p)] = sha(p.read_bytes())
    return out


BEFORE = snapshot()
OWN_BEFORE = {str(p): sha(p.read_bytes()) for p in HERE.rglob("*") if p.is_file() and "test_output" not in p.name and not any(x.startswith("_tmp_") for x in p.parts)}
if TMP.exists():
    sys.exit(f"STOP: tests/{TMP.name} already exists")
TMP.mkdir()
builtins.open = guard(builtins.open); io.open = guard(io.open)
socket.socket.connect = no_net; socket.create_connection = no_net; socket.getaddrinfo = no_net


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


PA = load("parse_round2")
N = PA.N                                          # the same run_round2 module the parser uses
JU = load("run_judge_round2")
R, Q, T = N.R, N.Q, N.T
FLASH, GLM = "mistral-5-flash", "zai-glm-5-4"
KEY = "FAKEabcd1234EFGH5678ijkl9012MNOP"
RESULTS = []


def ok(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print("PASS" if cond else "FAIL", name, "" if cond else f"   <-- {str(detail)[-600:]}", flush=True)


PROMPTS = {T.build_prompt(d): d for d in R.DOCS}


def reply(doc, extra=""):
    text = T.doc_text(doc)
    s = next(x for x in re.findall(r"[A-Z][^.\n]{40,160}\.", text) if " - " not in x)
    return json.dumps({"company_and_products": 3, "target_market_and_customers": 3, "competition": 2, "strategy_and_growth_plans": 3,
                       "financial_summary": 2, "flaw_description": f"1. {s} - This does not match the figures given later.{extra}"}, ensure_ascii=False)


class Resp:
    status = 200
    def __init__(self, b): self.b = b
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return self.b


def http_error(code, body="{}"):
    return urllib.error.HTTPError("https://api.mistral.ai/x", code, "x", email.message.Message(), io.BytesIO(body.encode()))


class Server:
    """behave(n, model, doc) -> 'ok', 'cut', 'pin', 'leak', 'timeout', 'crash', 'nothink' or an HTTP code."""
    def __init__(self, behave=None, out=10000):
        self.behave, self.out, self.reqs = behave or (lambda n, m, d: "ok"), out, []

    def __call__(self, req, timeout=None):
        body = json.loads(req.data)
        doc = PROMPTS[body["messages"][0]["content"]]
        self.reqs.append(dict(url=req.full_url, body=body, headers=dict(req.header_items()), timeout=timeout, doc=doc))
        b = self.behave(len(self.reqs), body["model"], doc)
        if isinstance(b, int):
            raise http_error(b, json.dumps({"message": f"refused, key {KEY}"}))
        if b == "timeout":
            raise TimeoutError("timed out")
        if b == "crash":
            raise KeyboardInterrupt
        text, fin = reply(doc, " GLM wrote this." if b == "leak" else ""), "stop"
        parts = [{"type": "thinking", "thinking": [{"type": "text", "text": "hm"}]}, {"type": "text", "text": text}]
        if b == "cut":
            parts, fin = parts[:1], "length"
        out = body["max_tokens"] if b == "cut" else self.out
        det = {} if b == "nothink" else {"completion_tokens_details": {"reasoning_tokens": out - 200}}
        return Resp(json.dumps({"id": "x", "model": "other-model" if b == "pin" else body["model"],
                                "choices": [{"finish_reason": fin, "message": {"role": "assistant", "content": parts}}],
                                "usage": {"prompt_tokens": 2200, "completion_tokens": out, "total_tokens": 2200 + out, **det}}).encode())


def folder(name, cfg=None):
    d = TMP / name
    (d / "test_calls").mkdir(parents=True)
    for f in ("round2_config.json", "run_order.json", "test_calls/round2_config.json", "test_calls/run_order.json"):
        (d / f).write_bytes((HERE / f).read_bytes())
    if cfg:
        c = json.loads((d / "round2_config.json").read_text(encoding="utf-8")); c.update(cfg)
        (d / "round2_config.json").write_text(json.dumps(c), encoding="utf-8")
    (d / "fake_env.txt").write_text(f"MISTRAL_API_KEY={KEY}\n", encoding="utf-8")
    return d


SCREEN = []


def go(mod, d, srv, *args, **kw):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            code = mod.main(list(args), out_dir=d, **kw)
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 2; print(e.code)
        except KeyboardInterrupt:
            code = "crash"
    SCREEN.append(buf.getvalue())
    return code, buf.getvalue()


def rnd(d, srv, *args):
    return go(N, d, srv, *args, env_file=d / "fake_env.txt", opener=srv, sleeper=lambda s: None)


def log(d, m):
    return [json.loads(x) for x in (d / "logs" / f"{m}.jsonl").read_text(encoding="utf-8").splitlines()]


RUN = lambda m, *x: ("--run", "--model", m, "--i-approve", *x)

if PART == "A":
    print("== settings")
    cfg = json.loads((HERE / "round2_config.json").read_text()); tcfg = json.loads((HERE / "test_calls/round2_config.json").read_text())
    ok("caps: GLM $10, Flash $3, tests $1.50 in all", cfg["caps_usd"] == {FLASH: 3.0, GLM: 10.0} and cfg["round_cap_usd"] == 13 and tcfg["round_cap_usd"] == 1.5)
    ok("max output 256,000 and 128,000; timeout 3,600 s", T.max_tokens(FLASH) == 256000 and T.max_tokens(GLM) == 128000 and T.TIMEOUT == 3600 and Q.T.TIMEOUT == 3600)
    ok("prices per token", abs(T.MODELS[GLM]["price_out"] - 4.4e-6) < 1e-15 and abs(T.MODELS[GLM]["price_in"] - 1.4e-6) < 1e-15 and abs(T.MODELS[FLASH]["price_out"] - .6e-6) < 1e-15 and abs(T.MODELS[FLASH]["price_in"] - .21e-6) < 1e-15)
    ok("run order: 120 different replies per model, 24 documents x 5; test order 2 per model",
       all(len(set(json.loads((HERE / "run_order.json").read_text())["orders"][m])) == 120 for m in N.ORDER) and all(sorted(json.loads((HERE / "test_calls/run_order.json").read_text())["orders"][m]) == ["DOC-08|r1", "DOC-14|r1"] for m in N.ORDER))
    worst = {m: 2 * max(Q.T.worst_case(m, Q.T.build_prompt(x)) for x in Q.DOCS) for m in N.ORDER}
    ok("the worst case of both test calls fits each test cap", all(worst[m] <= tcfg["caps_usd"][m] for m in N.ORDER) and sum(worst.values()) <= 1.5, worst)

    print("== the 4 test calls")
    d = folder("a"); s = Server()
    ok("dry runs work, send nothing, write nothing", rnd(d, s, "--test-dry-run")[0] == 0 and rnd(d, s, "--dry-run", "--model", GLM)[0] == 0 and not s.reqs and not (d / "logs").exists() and not (d / "test_calls/logs").exists())
    ok("refused without --i-approve", rnd(d, s, "--test-calls")[0] == 2 and not s.reqs)
    ok("a study run is refused before the test calls", rnd(d, s, *RUN(FLASH, "--max-calls", "5"))[0] == 2 and not s.reqs)
    code, out = rnd(d, s, "--test-calls", "--i-approve")
    ok("exactly 4 calls, Flash first, then GLM; exit 0", code == 0 and [r["body"]["model"] for r in s.reqs] == [FLASH, FLASH, GLM, GLM] and all({r["doc"] for r in s.reqs[i:i + 2]} == {"DOC-14", "DOC-08"} for i in (0, 2)), out)
    b = s.reqs[-1]
    ok("the request holds only model, messages, max_tokens, response_format (no thinking setting)", all(set(r["body"]) == {"model", "messages", "max_tokens", "response_format"} for r in s.reqs))
    ok("strict v3 schema, one user message, Mistral address, 3,600 s", b["body"]["response_format"]["json_schema"]["strict"] is True and b["body"]["response_format"]["json_schema"]["schema"] == T.SCHEMA and len(b["body"]["messages"]) == 1 and b["url"] == "https://api.mistral.ai/v1/chat/completions" and b["timeout"] == 3600)
    ok("the report shows tokens, thinking, finish and cost", "tokens in/out/thinking 2200/10000/9800" in out and "finish stop" in out and "usable 4 of 4" in out, out)
    ok("cost from tokens: 2 x (2,200 in + 10,000 out) per model", abs(Q.model_spent(d / "test_calls", GLM) - 2 * (2200 * 1.4e-6 + 10000 * 4.4e-6)) < 1e-9)
    n = len(s.reqs); code, out = rnd(d, s, "--test-calls", "--i-approve")
    ok("a second --test-calls sends nothing", len(s.reqs) == n and code == 0)
    ok("test calls are not counted as study replies", not (d / "logs").exists() and "new 120" in rnd(d, s, "--status")[1])

    for name, beh, want in (("cut", "cut", 2), ("wrong model", "pin", 2), ("HTTP 400", 400, 2), ("timeout", "timeout", 2)):
        d2 = folder("t_" + name.replace(" ", "")); s2 = Server(lambda n, m, x, beh=beh: beh)
        code, out = rnd(d2, s2, "--test-calls", "--i-approve")
        ok(f"test call problem ({name}): 1 call per model, exit 1, the study run stays refused", code == 1 and len(s2.reqs) == want and rnd(d2, s2, *RUN(GLM, "--max-calls", "1"))[0] == 2 and len(s2.reqs) == want, out)
    d2 = folder("t_auth"); s2 = Server(lambda n, m, x: 401); code, out = rnd(d2, s2, "--test-calls", "--i-approve")
    ok("key not accepted: one call only, then everything stops", code == 1 and len(s2.reqs) == 1, out)
    d2 = folder("t_one"); s2 = Server(lambda n, m, x: 400 if m == FLASH else "ok"); rnd(d2, s2, "--test-calls", "--i-approve")
    ok("Flash refused, GLM fine: GLM is still tested and only GLM may run", len(s2.reqs) == 3 and rnd(d2, s2, *RUN(FLASH, "--max-calls", "1"))[0] == 2 and rnd(d2, s2, *RUN(GLM, "--max-calls", "1"))[0] == 0)

    d2 = folder("t_429"); s2 = Server(lambda n, m, x: 429 if n <= 2 else "ok"); rnd(d2, s2, "--test-calls", "--i-approve"); k = len(s2.reqs)
    rnd(d2, s2, "--test-calls", "--i-approve", "--retry-rejected"); k2 = len(s2.reqs); code, out = rnd(d2, s2, "--test-calls", "--i-approve")
    ok("test calls refused with 429: re-sent only with --retry-rejected, then the unsent ones; all 4 usable", (k, k2, len(s2.reqs), code) == (2, 4, 6, 0) and "usable 4 of 4" in out, (k, k2, len(s2.reqs), code, out))
    print("== stops")
    d3 = folder("cuts"); rnd(d3, Server(), "--test-calls", "--i-approve"); s3 = Server(lambda n, m, x: "cut"); rnd(d3, s3, *RUN(GLM, "--max-calls", "10"))
    ok("2 cut-off replies stop the model, and it stays stopped", len(s3.reqs) == 2 and rnd(d3, s3, *RUN(GLM, "--max-calls", "1"))[0] == 2 and len(s3.reqs) == 2)
    d3 = folder("slow"); rnd(d3, Server(), "--test-calls", "--i-approve"); s3 = Server(lambda n, m, x: "timeout" if n == 1 else "ok"); rnd(d3, s3, *RUN(GLM, "--max-calls", "3"))
    first = json.loads((d3 / "run_order.json").read_text())["orders"][GLM][0]
    rnd(d3, s3, *RUN(GLM, "--max-calls", "5", "--retry-rejected"))
    ok("a timeout counts at its worst case and is never sent again", len(s3.reqs) == 3 and R.model_spent(d3, GLM) > 0.55 and R.full_states(d3, GLM, json.loads((d3 / "run_order.json").read_text())["orders"])[first]["state"] == "unclear")
    d3 = folder("crash"); rnd(d3, Server(), "--test-calls", "--i-approve"); s3 = Server(lambda n, m, x: "crash" if n == 1 else "ok"); c1 = rnd(d3, s3, *RUN(GLM, "--max-calls", "2"))[0]; rnd(d3, s3, *RUN(GLM, "--max-calls", "2"))
    ok("after a crash the lock is gone and that reply is not sent again", c1 == "crash" and not (d3 / "round.lock").exists() and len({(r["doc"]) + str(i) for i, r in enumerate(s3.reqs)}) == 3 and [r["id"] for r in log(d3, GLM) if r["event"] == "started"].count(first) == 1)
    d3 = folder("r429"); rnd(d3, Server(), "--test-calls", "--i-approve"); s3 = Server(lambda n, m, x: 429 if n <= 3 else "ok"); rnd(d3, s3, *RUN(FLASH, "--max-calls", "5")); k = len(s3.reqs); rnd(d3, s3, *RUN(FLASH, "--max-calls", "3", "--retry-rejected"))
    ok("3 x HTTP 429 in a row stop; they cost $0 and may be sent again", k == 3 and len(s3.reqs) == 6 and sum(r.get("category") == "answered" for r in log(d3, FLASH)) == 3)
    d3 = folder("lock"); rnd(d3, Server(), "--test-calls", "--i-approve"); (d3 / "round.lock").write_text("{}", encoding="utf-8"); s3 = Server()
    ok("a second run is refused while round.lock exists", rnd(d3, s3, *RUN(GLM, "--max-calls", "1"))[0] == 2 and not s3.reqs)
    d3 = folder("nothink"); rnd(d3, Server(), "--test-calls", "--i-approve"); out = rnd(d3, Server(lambda n, m, x: "nothink"), *RUN(GLM, "--max-calls", "2"))[1]
    ok("missing thinking counts are said, not hidden", "not reported for 2" in out, out)
    try:
        N.OPENER.__self__.error("http", urllib.request.Request("https://api.mistral.ai/a", headers={"Authorization": "Bearer " + KEY}), io.BytesIO(b""), 302, "Found", {"location": "https://elsewhere.example/"})
        red = False
    except urllib.error.HTTPError as e:
        red = e.code == 302
    except Exception as e:
        red = repr(e)
    ok("a redirect is refused (the key goes nowhere else)", red is True and not net_tried, red)

if PART == "B":
    d = folder("a"); s = Server(); rnd(d, s, "--test-calls", "--i-approve")
    print("== the study run")
    n = len(s.reqs)
    ok("the first session needs --max-calls 10 or less", rnd(d, s, *RUN(GLM))[0] == 2 and rnd(d, s, *RUN(GLM, "--max-calls", "11"))[0] == 2 and len(s.reqs) == n)
    ok("refused without --i-approve; other models refused", rnd(d, s, "--run", "--model", GLM, "--max-calls", "1")[0] == 2 and rnd(d, s, *RUN("mistral-5-nano", "--max-calls", "1"))[0] == 2 and rnd(d, s, *RUN("zai-glm-5-3-flash", "--max-calls", "1"))[0] == 2 and len(s.reqs) == n)
    rnd(d, s, *RUN(GLM, "--max-calls", "4"))
    ok("after 4 replies, 7 more are refused and 6 allowed", rnd(d, s, *RUN(GLM, "--max-calls", "7"))[0] == 2 and len(s.reqs) == n + 4)
    code, out = rnd(d, s, *RUN(GLM, "--max-calls", "6"))
    ok("then the projection is shown ($5.65 for 120 at 10,000 tokens, fits)", code == 0 and len(s.reqs) == n + 10 and "10 replies" in out and "$5.65" in out and " fits the cap $10" in out, out)
    code, out = rnd(d, s, *RUN(GLM))
    ids = [r["id"] for r in log(d, GLM) if r["event"] == "started"]
    ok("the rest: 120 replies in all, each once, in the fixed order", code == 0 and len(ids) == 120 and ids == json.loads((d / "run_order.json").read_text())["orders"][GLM])
    ok("the log names this script's hash and the pilot label", log(d, GLM)[0]["runner_sha256"] == sha((HERE / "run_round2.py").read_bytes()) and "PILOT" in log(d, GLM)[0]["label"])
    rnd(d, s, *RUN(FLASH, "--max-calls", "10")); code, _ = rnd(d, s, *RUN(FLASH))
    ok("Flash: 120 replies too", code == 0 and sum(r["event"] == "started" for r in log(d, FLASH)) == 120)

    print("== parsing")
    ok("parsing is refused before the logs are frozen, and without --i-approve", go(PA, d, None, "--parse", "--i-approve")[0] == 2 and go(PA, d, None, "--freeze-logs")[0] == 2)
    ok("freezing is refused while replies are missing", go(PA, folder("empty"), None, "--freeze-logs", "--i-approve")[0] == 2)
    ok("logs frozen after 2 x 120 answers", go(PA, d, None, "--freeze-logs", "--i-approve")[0] == 0)
    code, out = go(PA, d, None, "--parse", "--i-approve")
    ji = [json.loads(x) for x in (d / "judge_inputs/judge_inputs_round.jsonl").read_text(encoding="utf-8").splitlines()] if code == 0 else []
    ok("240 blind replies, codes Q-XXXX, all different", code == 0 and len(ji) == 240 and len({x["code"] for x in ji}) == 240 and all(re.fullmatch(r"Q-[2-9A-Z]{4}", x["code"]) for x in ji), out)
    ok("the judge's file names no model, reply id, score or total", all(set(x) == {"judge_order", "code", "doc", "n_problems", "problems", "user_sha256"} for x in ji) and not re.search(r"(?i)\bglm\b|mistral|zai", json.dumps(ji)))
    ok("parsing twice is refused", go(PA, d, None, "--parse", "--i-approve")[0] == 2)
    d4 = TMP / "changed"; shutil.copytree(d, d4); shutil.rmtree(d4 / "parsed"); shutil.rmtree(d4 / "judge_inputs")
    with open(d4 / "logs" / f"{GLM}.jsonl", "a", encoding="utf-8") as fh: fh.write("\n")
    ok("a log changed after freezing: STOP, nothing written", go(PA, d4, None, "--parse", "--i-approve")[0] == 2 and not (d4 / "parsed").exists())
    print("== judge")
    V = JU.V
    V.ENV_FILE = d / "fake_env.txt"; NOW = [2e9]; V.clock = lambda: NOW[0]; V.pause = lambda x: NOW.__setitem__(0, NOW[0] + x)
    MARK = "SEALEDMARK"
    JR = []


    def judge_server(events=(), usage=(1000, 700, 1700), model=None):
        ev = list(events)

        def f(req, timeout=None):
            JR.append(json.loads(req.data)); NOW[0] += 1
            e = ev.pop(0) if ev else None
            if isinstance(e, int): raise http_error(e)
            txt = json.dumps({"flaws": [{"id": f"F{i}", "L1": False, "L2": False, "L3": False, "problem_no": 0} for i in range(1, 5)]})
            return Resp(json.dumps({"model": model or V.MODEL, "choices": [{"finish_reason": "stop", "message": {"content": [{"type": "thinking", "thinking": MARK}, {"type": "text", "text": txt}]}}],
                                    "usage": dict(zip(("prompt_tokens", "completion_tokens", "total_tokens"), usage))}).encode())
        return f


    V.OPENER = judge_server()
    JRUN = ("--run", "--i-approve", "--model", "zai-glm-5-3-flash")
    old_cfg = json.loads((ROOT / "paid_round_2026-12-22/judge_v9/judge_config_v9.json").read_text(encoding="utf-8"))
    ok("same judge and settings as v9; only the cap differs ($1)", V.CFG["request"] == old_cfg["request"] and V.CFG["model"] == old_cfg["model"] == "zai-glm-5-3-flash" and V.CFG["url"] == old_cfg["url"] and {k: v for k, v in V.CFG.items() if k != "cap_units"} == {k: v for k, v in old_cfg.items() if k != "cap_units"} and V.CFG["cap_units"] == 1e8)
    ok("refused: no parsed replies; no dry run yet; wrong model; no --i-approve", go(JU, folder("nojudge"), None, "--dry-run")[0] == 2 and go(JU, d, None, *JRUN)[0] == 2 and go(JU, d, None, "--run", "--i-approve", "--model", GLM)[0] == 2 and go(JU, d, None, "--run", "--model", V.MODEL)[0] == 2 and not JR)
    code, out = go(JU, d, None, "--dry-run")
    ok("dry run: 240 messages, nothing sent", code == 0 and "240 built, leak check 0 hits" in out and not JR, out)
    code, out = go(JU, d, None, *JRUN, "--max-calls", "5")
    ok("5 judge calls with the frozen settings", code == 0 and len(JR) == 5 and all({k: v for k, v in r.items() if k not in ("model", "messages")} == old_cfg["request"] for r in JR), out)
    inst = (ROOT / "judge_2026-12-16/judge_instructions_v1.txt").read_text(encoding="utf-8")
    ok("the judge gets the same instructions, and no code or model name", all(r["messages"][0]["content"] == inst and not re.search(r"Q-[2-9A-Z]{4}|(?i:\bglm\b|mistral)", r["messages"][1]["content"]) for r in JR))
    code, out = go(JU, d, None, *JRUN)
    ok("the rest: 240 in all, none twice", code == 0 and len(JR) == 240 and len({r["messages"][1]["content"] for r in JR}) >= 24 and "usable 240/240" in out, out[-500:])
    ok("a further run sends nothing", go(JU, d, None, *JRUN)[0] == 0 and len(JR) == 240)
    d6 = TMP / "jstop"; shutil.copytree(d, d6); shutil.rmtree(d6 / "judge_runs"); go(JU, d6, None, "--dry-run"); JR.clear(); V.OPENER = judge_server([429] * 6)
    code, out = go(JU, d6, None, *JRUN)
    ok("3 failed replies in a row stop the judge (one retry each)", code == 3 and len(JR) == 6, out)
    V.OPENER = judge_server(); JR.clear(); code, out = go(JU, d6, None, *JRUN, "--retry-failed")
    ok("the later round sends only those 3", code == 0 and len(JR) == 3, out)
    V.OPENER = judge_server(usage=(1000, 65000, 66000)); JR.clear(); code, out = go(JU, d6, None, *JRUN); tot = sum(json.loads(x)["cost_units"] or 0 for x in (d6 / "judge_runs/round2/calls.jsonl").read_text(encoding="utf-8").splitlines() if json.loads(x).get("cost_units"))
    ok("the judge stops before it could pass $1", code == 3 and "spend cap" in out and tot <= 1e8, out[-400:])
    d7 = TMP / "jmodel"; shutil.copytree(d, d7); shutil.rmtree(d7 / "judge_runs"); go(JU, d7, None, "--dry-run"); V.OPENER = judge_server(model="zai-glm-5-4"); JR.clear()
    ok("another judge model answering: alarm after one call, later runs refused", go(JU, d7, None, *JRUN)[0] == 2 and len(JR) == 1 and go(JU, d7, None, *JRUN)[0] == 2 and len(JR) == 1)
    ok("no judge answer is ever shown", not any(MARK in x or '"L1"' in x for x in SCREEN))

if PART == "C":
    d3 = folder("cap"); s3 = Server(out=30000); rnd(d3, s3, "--test-calls", "--i-approve"); code, out = rnd(d3, s3, *RUN(GLM, "--max-calls", "10"))
    ok("projection warns when 120 replies would not fit", "DOES NOT FIT the cap $10" in out, out)
    code, out = rnd(d3, s3, *RUN(GLM)); spent = R.model_spent(d3, GLM); w = max(T.worst_case(GLM, p) for p in PROMPTS)
    ok("GLM stops BEFORE a call that could pass $10", code == 1 and spent <= 10 and spent + w > 10 - 0.01 and "would pass the model cap $10" in out, (spent, out))
    d5 = folder("leak"); s5 = Server(lambda n, m, x: "leak" if n == 7 else "ok"); rnd(d5, s5, "--test-calls", "--i-approve")
    for m in N.ORDER:
        rnd(d5, s5, *RUN(m, "--max-calls", "10")); rnd(d5, s5, *RUN(m))
    go(PA, d5, None, "--freeze-logs", "--i-approve"); code, out = go(PA, d5, None, "--parse", "--i-approve")
    ok("the word GLM in a reply: STOP and shown, nothing written", code == 2 and "'glm'" in out and not (d5 / "parsed").exists(), out)

print("== safety")
pieces = {KEY[i:i + 6] for i in range(len(KEY) - 5)}
files = [p.read_bytes().decode("utf-8", "replace") for p in TMP.rglob("*") if p.is_file() and p.name != "fake_env.txt"]
ok("the key, or any 6 characters of it, is in no screen line and no file", not any(k in t for t in SCREEN + files for k in pieces))
shutil.rmtree(TMP)
ok("the real key file was never opened", not env_opened)
ok("no network was tried", not net_tried)
ok("nothing was written outside the test folder", not outside, outside)
ok("no existing project file was changed, added or removed", snapshot() == BEFORE)
ok("this folder is unchanged too (no logs, no raw files)", {str(p): sha(p.read_bytes()) for p in HERE.rglob("*") if p.is_file() and "test_output" not in p.name and not any(x.startswith("_tmp_") for x in p.parts)} == OWN_BEFORE)
print(f"\npart {PART}: {sum(RESULTS)}/{len(RESULTS)} passed")
sys.exit(0 if all(RESULTS) else 1)
