"""Offline tests: made-up key, made-up server, network blocked, .env guarded.   python -I -B -X utf8 tests/test_run_glm54_mistral_rev1.py"""
import sys
sys.dont_write_bytecode = True
import builtins, contextlib, hashlib, importlib.util, io, json, os, shutil, socket, urllib.error, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent; ROOT = HERE.parent; TMP = HERE / "tests/_tmp"
def blocked(*a, **k): raise RuntimeError("NETWORK BLOCKED")
socket.socket = blocked; socket.create_connection = blocked; urllib.request.urlopen = blocked
os.fsync = lambda fd: None                                    # tests only: no forced disk writes, for speed
for k in ("OPENROUTER_API_KEY", "MISTRAL_API_KEY", "GEMINI_API_KEY"): os.environ.pop(k, None)
_open, _rt = io.open, Path.read_text
def guard(p):
    if Path(str(p)).name == ".env": raise RuntimeError("the real key file was touched")
Path.read_text = lambda self, *a, **k: (guard(self), _rt(self, *a, **k))[1]
builtins.open = lambda p, *a, **k: (guard(p), _open(p, *a, **k))[1]
s = importlib.util.spec_from_file_location("run", HERE / "run_glm54_mistral_rev1.py"); X = importlib.util.module_from_spec(s); s.loader.exec_module(X)
R = []
def ck(name, c, info=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ") + name + ("" if c else f"  <-- {str(info)[-900:]}"))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
snap = lambda: {p.as_posix(): sha(p) for p in HERE.rglob("*") if p.is_file() and "_tmp" not in p.parts}
before = snap(); shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir()
KEY = "fakeKEYfortests-QzXw73LmPv92RtYb"                       # made up
ENV = TMP / "fake_env.txt"; ENV.write_text(f"MISTRAL_API_KEY={KEY}\n", encoding="utf-8")
S5 = dict(company_and_products=3, target_market_and_customers=4, competition=3, strategy_and_growth_plans=3, financial_summary=2)
def J(fd, **k): return json.dumps({**S5, **k, "flaw_description": fd}, ensure_ascii=False)
GOOD = J('1. Revenue fell to 12. - It rose, see "Sales rose."\n2. We have no rivals. - The rivals part names two.')
LINE = J("1. Revenue fell to 12. - It rose, not fell. 2. We have no rivals. - The rivals part names two.")
FENCE = "```json\n" + GOOD + "\n```"
class Resp:
    def __init__(self, raw): self.status, self.raw = 200, raw
    def read(self): return self.raw
    def __enter__(self): return self
    def __exit__(self, *a): return False
def ans(t, fin="stop", ti=1800, to=6500, model="zai-glm-5-4", **k):
    return {"id": "x1", "model": model, "choices": [{"finish_reason": fin, "message": {"role": "assistant", "content": [{"type": "thinking", "thinking": []}, {"type": "text", "text": t}]}}],
            "usage": {"prompt_tokens": ti, "completion_tokens": to, "completion_tokens_details": {"reasoning_tokens": 6000}}, **k}
OK = ans(GOOD); CUT = ans('{"company_and_products": 4, "flaw_description": "1. It says: "' + "\n" * 3000, "length", 1800, 32000)
class Server:                                                   # answers from the list, then good answers
    def __init__(self, replies=()): self.replies, self.posts = list(replies), []
    def __call__(self, req, timeout=None):
        self.posts.append((req.full_url, req.get_header("Authorization"), json.loads(req.data), timeout)); x = self.replies.pop(0) if self.replies else OK
        if isinstance(x, BaseException): raise x
        return Resp(x if isinstance(x, bytes) else json.dumps(x).encode())
D = lambda n: TMP / n
def go(name, replies=(), *extra, srv=None, env=ENV):
    srv = srv or Server(replies); D(name).mkdir(exist_ok=True); buf = io.StringIO(); code = None
    with contextlib.redirect_stdout(buf):
        try: code = X.main(["--run", "--i-approve", *extra], D(name), env, srv, lambda s: None)
        except KeyboardInterrupt: code = "killed"
    files = "".join(f.read_text(encoding="utf-8") for f in D(name).rglob("*") if f.is_file())
    ck(f"{name}: no part of the key on screen or in files", not any(KEY[j:j + 8] in buf.getvalue() + files for j in range(len(KEY) - 7)))
    return code, srv, buf.getvalue()
def recs(name): return X.M.read_log(X.R.log_path(D(name), X.MODEL))
def started(name): return [r["id"] for r in recs(name) if r["event"] == "started"]
H = lambda n, b=b'{"error":"busy"}': urllib.error.HTTPError("u", n, "x", {}, io.BytesIO(b))

# ---- request, order, settings
t6 = json.loads((ROOT / "glm54_format_check_2026-12-28/run/requests/1_DOC-14.json").read_text(encoding="utf-8")); b = X.X.build_body(X.T.build_prompt("DOC-14"))
ck("request = the one really sent in the passed test, only the limit differs (16,000 -> 32,000)", {**t6, "max_tokens": 32000} == b and "response_format" not in b and set(b) == {"model", "messages", "max_tokens"}, b.keys())
ck("120 different calls, 24 documents x 5", len(set(X.IDS)) == 120 and all(sum(i.startswith(d) for i in X.IDS) == 5 for d in X.R.DOCS))
cfg = json.loads((ROOT / "paid_round_2026-12-22/round_config_rev1.json").read_text(encoding="utf-8"))
ck("stop limits and re-send limits = the other paid study models", X.STOP == cfg["stop"] and X.RESEND["re_sends"] == cfg["re_sends"])
ck("prices $1.40 / $4.40, cap $8", (round(X.T.MODELS[X.MODEL]["price_in"] * 1e6, 6), round(X.T.MODELS[X.MODEL]["price_out"] * 1e6, 6), X.CAP) == (1.4, 4.4, 8.0))

# ---- full run
c, v, t = go("full"); one = (1800 * 1.4 + 6500 * 4.4) / 1e6
ck("full run: 120 calls, each once, in the fixed order, exit 0", c == 0 and len(v.posts) == 120 and started("full") == X.IDS, t)
ck("full run: right prompt for every call, sent to Mistral, key only in the header", all(q["messages"][0]["content"] == X.T.build_prompt(i[:6]) and u == "https://api.mistral.ai/v1/chat/completions" and a == "Bearer " + KEY and KEY not in json.dumps(q) for i, (u, a, q, _) in zip(X.IDS, v.posts)))
ck("full run: 120 usable, 240 problems, cost added up", "Usable: 120 | not usable: 0 | problems counted (new split): 240" in t and f"${one * 120:.4f} of $8" in t, t)
ck("full run: 120 raw files, 24 saved requests, lock gone", len(list(D("full").glob("raw/*/*.json"))) == 120 and len(list(D("full").glob("requests/*.json"))) == 24 and not (D("full") / "round.lock").exists())
c, v, t = go("full"); ck("started again when finished: nothing sent", c == 0 and not v.posts)

# ---- safe restart
c, v, t = go("stop1", (), "--max-calls", "7"); c2, v2, t2 = go("stop1")
ck("restart after 7: sends the other 113, none twice", len(v.posts) == 7 and len(v2.posts) == 113 and started("stop1") == X.IDS, t2)
c, v, t = go("kill", [OK, OK, KeyboardInterrupt()]); st = X.R.full_states(D("kill"), X.MODEL, X.ORDERS)
ck("killed during call 3: call 3 is unclear, lock gone, counted at worst case", c == "killed" and st[X.IDS[2]]["state"] == "unclear" and not (D("kill") / "round.lock").exists() and abs(X.R.model_spent(D("kill"), X.MODEL) - 2 * one - X.T.worst_case(X.MODEL, X.T.build_prompt(X.IDS[2][:6]))) < 1e-9, t)
c, v, t = go("kill"); ck("restart after the kill: call 3 is NOT sent again, the other 117 are", len(v.posts) == 117 and started("kill").count(X.IDS[2]) == 1 and "unclear 1" in t, t)
c, v, t = go("raw", (), "--max-calls", "3"); lp = X.R.log_path(D("raw"), X.MODEL); L = lp.read_text(encoding="utf-8").splitlines()
k = max(i for i, x in enumerate(L) if '"event": "started"' in x); lp.write_text("\n".join(L[:k + 1]) + "\n", encoding="utf-8")   # as if killed after the raw file was saved
c, v, t = go("raw", (), "--max-calls", "1"); ck("killed after the answer was saved: read from the raw file, not sent again", "result read from its raw file" in t and len(v.posts) == 1 and started("raw") == X.IDS[:4] and "answered 4 of 120" in t, t)
lp.write_text(lp.read_text(encoding="utf-8") + '{"t": "2026', encoding="utf-8"); c, v, t = go("raw"); ck("broken last log line: refused, nothing sent", c == 2 and not v.posts and "REFUSED" in t, t)
D("lock").mkdir(); (D("lock") / "round.lock").write_text("{}", encoding="utf-8"); c, v, t = go("lock"); ck("a second run at the same time is refused", c == 2 and not v.posts, t)
c, v, t = go("tmo", [TimeoutError("slow")], "--max-calls", "2"); c, v, t = go("tmo", (), "--retry-refused"); ck("timeout: never sent again, not even with --retry-refused", not v.posts and started("tmo").count(X.IDS[0]) == 1, t)

# ---- refused calls
c, v, t = go("r429", [H(429)], "--max-calls", "2"); ck("429: goes on with the next call, not sent again by itself", len(v.posts) == 2 and started("r429") == X.IDS[:2], t)
c, v, t = go("r429", [H(429)], "--retry-refused"); c, v, t = go("r429", [H(429)], "--retry-refused"); c, v, t = go("r429", [H(429)], "--retry-refused"); c, v, t = go("r429", (), "--retry-refused")
ck("429: at most 3 re-sends", started("r429").count(X.IDS[0]) == 4 and not v.posts, t)
c, v, t = go("r500", [H(500)], "--max-calls", "1"); go("r500", [H(500)], "--retry-refused"); c, v, t = go("r500", (), "--retry-refused"); ck("other refusal: at most 1 re-send", started("r500").count(X.IDS[0]) == 2 and not v.posts, t)
c, v, t = go("three", [H(503)] * 3); ck("3 in a row without an answer: stops", c == 1 and len(v.posts) == 3 and "3 calls in a row" in t, t)
c, v, t = go("ten", [x for _ in range(10) for x in (H(503), OK)]); ck("10 in total without an answer: stops", c == 1 and len(v.posts) == 19 and "10 calls without an answer" in t, t)
c, v, t = go("ten"); ck("... and a restart is refused", c == 2 and not v.posts, t)
c, v, t = go("t429", [x for _ in range(20) for x in (H(429), OK)]); ck("20 times 429: stops", c == 1 and len(v.posts) == 39 and "too many requests" in t, t)
c, v, t = go("auth", [H(401, b'{"m":"bad key ' + KEY.encode() + b'"}')]); ck("key refused: stops at once", c == 1 and len(v.posts) == 1, t)
c, v, t = go("redir", [H(307)] * 3); ck("redirects are not followed", len(v.posts) == 3 and c == 1 and X.X.G.NoRedirect().redirect_request() is None, t)

# ---- REV1: every call without an answer: cost towards the cap, sent again or not, how it is reported
W = X.T.worst_case(X.MODEL, X.T.build_prompt(X.IDS[0][:6])); near = lambda a, b: abs(a - b) < 1e-9
E200 = {"object": "error", "message": "overloaded"}
for name, x, cost, again, timeout in (
        ("own waiting time over", TimeoutError("timed out"), W, 0, True), ("read timeout wrapped", urllib.error.URLError(TimeoutError("timed out")), W, 0, True),
        ("connection lost", ConnectionResetError("reset"), W, 0, False), ("HTTP 408", H(408), W, 0, True), ("HTTP 504", H(504), W, 0, True),
        ("HTTP 500", H(500), W, 1, False), ("HTTP 502", H(502), W, 1, False), ("HTTP 503", H(503), W, 1, False), ("HTTP 524", H(524), W, 1, False), ("HTTP 307", H(307), W, 0, False),
        ("HTTP 200 with an error", {"error": E200}, W, 0, False), ("HTTP 200 unreadable", b"<html>", W, 0, False), ("HTTP 200 without choices", E200, W, 0, False),
        ("HTTP 429", H(429), 0.0, 3, False), ("HTTP 400", H(400), 0.0, 1, False), ("HTTP 404", H(404), 0.0, 1, False)):
    d = "na " + name; c, v, t = go(d, [x], "--max-calls", "1"); sp = X.R.model_spent(D(d), X.MODEL)
    ck(f"{name}: counts ${cost:.4f} towards the cap", near(sp, cost), sp)
    ck(f"{name}: not 'answered', timeout {'yes' if timeout else 'no'}", "answered 0 of 120" in t and f"of them timeouts: {int(timeout)}" in t and (f"TIMEOUT {X.IDS[0]}" in t) == timeout and "Usable: 0 | not usable: 0" in t, t)
    c, v, t = go(d, (), "--max-calls", "1"); ck(f"{name}: a restart does not send it again", started(d) == X.IDS[:2], started(d))
    for _ in range(5): go(d, [H(int(name[-3:])) if again else OK], "--retry-refused")
    n = started(d).count(X.IDS[0]); ck(f"{name}: sent again at most {again} time(s) on request, every attempt counted", n == 1 + again and near(X.R.model_spent(D(d), X.MODEL), cost * n + one), (n, X.R.model_spent(D(d), X.MODEL)))
big0 = ans(GOOD, to=31999); c, v, t = go("cap504", [x for _ in range(9) for x in (H(504), big0)] + [big0] * 120)
sp = X.R.model_spent(D("cap504"), X.MODEL); ck("cap: 9 server timeouts are counted and the total still stays within $8", c == 1 and sp <= 8 and sp + 0.1468 > 8 and "spending cap" in t and "of them timeouts: 9" in t, (sp, t))
c, v, t = go("r500ok", [H(500)], "--max-calls", "1"); c, v, t = go("r500ok", (), "--retry-refused"); ck("server error, then answered on the re-send: usable, both attempts counted", "Usable: 1" in t and near(X.R.model_spent(D("r500ok"), X.MODEL), W + one) and "answered 1 of 120" in t, t)
c, v, t = go("t3", [H(504)] * 3); ck("3 timeouts in a row: stops", c == 1 and len(v.posts) == 3 and "3 calls in a row" in t and "of them timeouts: 3" in t, t)
so = importlib.util.spec_from_file_location("old", HERE / "run_glm54_mistral.py"); O = importlib.util.module_from_spec(so); so.loader.exec_module(O)
import inspect
ck("old version unchanged", sha(HERE / "run_glm54_mistral.py") == "e71cdb7649b4385ce280e3f1cc25793bb93e636fee257dc8bd8da673029dcf4f")
ck("same order, limits, cap, prices, waiting time and pinned files as the old version", all(getattr(X, k) == getattr(O, k) for k in ("IDS", "LIMIT", "CAP", "SEED", "STOP", "RESEND", "FILES", "MODEL")) and X.T.MODELS == O.T.MODELS and X.T.TIMEOUT == O.T.TIMEOUT)
ck("same request for all 24 documents", all(X.X.build_body(X.T.build_prompt(d)) == O.X.build_body(O.T.build_prompt(d)) for d in X.R.DOCS))
ck("same code for usable, session, checks before the run, dry run and main", all(inspect.getsource(getattr(X, f)) == inspect.getsource(getattr(O, f)) for f in ("usable", "alarm_reason", "session", "prechecks", "dry_run", "main")))

# ---- unusable replies: kept, counted, not sent again, not repaired
c, v, t = go("fence", [ans(FENCE), OK, ans("Here:\n" + GOOD)]); i0 = X.IDS[0]
ck("code fence and extra text: not usable, run goes on, all 120 sent once", c == 0 and len(v.posts) == 120 and "Usable: 118 | not usable: 2" in t and f"NOT USABLE {i0}: unreadable_json" in t, t)
raw0 = json.loads((D("fence") / X.R.raw_rel(X.MODEL, i0, 1)).read_text(encoding="utf-8")); ck("the unusable reply is saved as it came", raw0["choices"][0]["message"]["content"][1]["text"] == FENCE)
c, v, t = go("fence", (), "--retry-refused"); ck("an unusable reply is never sent again", not v.posts, t)
for name, r, w in (("score 5", ans(J("None", competition=5)), "whole number"), ("no numbers in the list", ans(J("Revenue fell but it rose.")), "numbered"), ("item without real text", ans(J("1. -")), "no real text"), ("missing key", ans(json.dumps(S5)), "missing key")):
    c, v, t = go("u " + name, [r], "--max-calls", "2"); ck(f"{name}: not usable, reason given, goes on", c == 0 and "Usable: 1 | not usable: 1" in t and w in t and len(v.posts) == 2, t)
c, v, t = go("cut", [CUT, OK, CUT]); ck("2 cut-off replies in total: stops", c == 1 and len(v.posts) == 3 and "2 cut-off replies" in t, t)
c, v, t = go("cut"); ck("... and a restart is refused", c == 2 and not v.posts, t)
c, v, t = go("empty", [ans("")] * 3); ck("3 empty replies in a row: stops", c == 1 and len(v.posts) == 3 and "3 empty" in t, t)
c, v, t = go("json", [ans(FENCE)] * 4 + [OK] + [ans(FENCE)] * 5); ck("5 non-JSON replies in a row: stops (4 do not)", c == 1 and len(v.posts) == 10 and "5 replies in a row" in t, t)

# ---- new counting and warnings
c, v, t = go("count", [ans(LINE), ans(J("1. It may need to be “rose”.”}XXX")), ans(J("None"))], "--max-calls", "3")
ck("one-line list counted as 2 and listed; stray ending listed; both usable", "Usable: 3 | not usable: 0 | problems counted (new split): 3" in t and "1 counted before, 2 now" in t and "Warnings: 1" in t and "stray ending" in t, t)

# ---- at once
nt = ans(GOOD); nt["usage"] = {}
for name, r, w in (("another model", ans(GOOD, model="zai-glm-5-3"), "another model answered: zai-glm-5-3"), ("no token counts", nt, "token counts are missing")):
    c, v, t = go(name, [r]); ck(f"{name}: stops at once, not counted as usable", c == 1 and len(v.posts) == 1 and w in t and "Usable: 0" in t, t)
    c, v, t = go(name); ck(f"{name}: later runs refused until the user decides", c == 2 and not v.posts, t)

# ---- money
big = ans(GOOD, to=31999); c, v, t = go("cap", [big] * 120); sp = X.R.model_spent(D("cap"), X.MODEL)
ck("cap: stops before the call that could pass $8", c == 1 and 40 < len(v.posts) < 120 and sp <= 8 and sp + 0.1464 > 8 and "spending cap" in t, (len(v.posts), sp))
c, v, t = go("cap"); ck("cap: a restart sends nothing", c == 1 and not v.posts, t)
c, v, t = go("nokey", env=TMP / "none.txt"); ck("no key: nothing sent", c == 1 and not v.posts)
for a in (["--run"], ["--report", "--i-approve"], ["--dry-run", "--max-calls", "3"], ["--run", "--i-approve", "--max-calls", "0"]):
    with contextlib.redirect_stdout(io.StringIO()) as q: c = X.main(a, D("nokey"))
    ck(f"refused: {' '.join(a)}", c == 2 and "REFUSED" in q.getvalue())
shutil.rmtree(TMP)
ck("no other file here changed, no logs/ made", snap() == before and not (HERE / "logs").exists())
ck("reused original files unchanged", all(sha(ROOT / r) == h for r, h in X.FILES.values()) and not X.T.check_pins())
print(f"\n{sum(R)}/{len(R)} passed"); sys.exit(not all(R))
