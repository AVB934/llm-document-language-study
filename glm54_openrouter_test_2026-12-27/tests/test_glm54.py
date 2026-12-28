"""Offline tests for glm54_test.py. Made-up key, made-up server, real network blocked, .env never read (the script gets a made-up key file).
Temporary files only in tests/_tmp/, removed at the end. Run from the folder above:  python -I -B -X utf8 tests/test_glm54.py"""
import sys
sys.dont_write_bytecode = True
import contextlib, hashlib, importlib.util, io, json, os, shutil, socket, urllib.error, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent; ROOT = HERE.parent; TMP = HERE / "tests/_tmp"


def blocked(*a, **k):
    raise RuntimeError("NETWORK BLOCKED")
socket.socket = blocked; socket.create_connection = blocked; urllib.request.urlopen = blocked
for k in ("OPENROUTER_API_KEY", "MISTRAL_API_KEY", "GEMINI_API_KEY"):
    os.environ.pop(k, None)
_open, _rt = io.open, Path.read_text
def guard(p):
    if Path(str(p)).name == ".env": raise RuntimeError("the real key file was touched")
Path.read_text = lambda self, *a, **k: (guard(self), _rt(self, *a, **k))[1]
import builtins
builtins.open = lambda p, *a, **k: (guard(p), _open(p, *a, **k))[1]

s = importlib.util.spec_from_file_location("glm54", HERE / "glm54_test.py"); G = importlib.util.module_from_spec(s); s.loader.exec_module(G)
R = []
def ck(name, c, info=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ") + name + ("" if c else f"  <-- {str(info)[:300]}"))
snap = lambda: {p.relative_to(HERE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.rglob("*") if p.is_file() and "_tmp" not in p.parts}
PINNED = [G.PAID_TEST] + [ROOT / r for r in G.T.PINS]
before, pins = snap(), {p: G.T._sha(p) for p in PINNED}
shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir()
KEY = "fakeKEYfortests-QzXw73LmPv92RtYb"                       # made up
ENV = TMP / "fake_env.txt"; ENV.write_text(f"OPENROUTER_API_KEY={KEY}\n", encoding="utf-8")

S5 = dict(company_and_products=3, target_market_and_customers=4, competition=3, strategy_and_growth_plans=3, financial_summary=2)
def J(fd, **k): return json.dumps({**S5, "flaw_description": fd, **k})
GOOD = "1. Revenue fell to 12. - It rose, not fell.\n2. We have no rivals. - Contradicts the rivals part."
LINE = "1. Revenue fell to 12. - It rose, not fell. 2. We have no rivals. - Contradicts the rivals part."

# ---- rule A and B, expected answers worked out by hand
E = G.evaluate
for name, text, fin, tok, A, B, n in [
    ("good list", J(GOOD), "stop", 900, True, True, 2), ("None", J("None"), "stop", 900, True, None, 0),
    ("two problems on one line", J(LINE), "stop", 900, True, False, 2), ("list without numbers", J("Revenue fell but it rose."), "stop", 900, True, False, 0),
    ("wrong numbering", J("1. One thing is wrong here.\n3. Another thing is wrong."), "stop", 900, True, False, 2),
    ("empty second item", J("1. One thing is wrong here.\n2. -"), "stop", 900, True, False, 2),
    ("only '1. '", J("1. "), "stop", 900, False, None, 0), ("cut off", J(GOOD), "length", 32000, False, True, 2),
    ("at the output limit", J(GOOD), "stop", 32000, False, True, 2), ("JSON not closed", J(GOOD)[:-9] + "   " * 900, "length", 32000, False, None, 0),
    ("score missing", json.dumps({k: v for k, v in {**S5, "flaw_description": GOOD}.items() if k != "competition"}), "stop", 900, False, True, 2),
    ("score 5", J(GOOD, competition=5), "stop", 900, False, True, 2), ("score as text", J(GOOD, competition="3"), "stop", 900, False, True, 2),
    ("list missing", json.dumps(S5), "stop", 900, False, None, 0), ("empty reply", "", "stop", 900, False, None, 0),
    ("code fence", "```json\n" + J(GOOD) + "\n```", "stop", 900, False, None, 0), ("no finish reason", J(GOOD), None, 900, False, True, 2)]:
    e = E(text, fin, tok); ck(f"rule: {name}: A {A}, B {B}, {n} problems", (e["A"], e["B"], e["n_problems"]) == (A, B, n), e)
def saved(f):
    c = json.loads(f.read_text(encoding="utf-8"))["choices"][0]; m = c["message"]["content"]
    return (m if isinstance(m, str) else "".join(x.get("text", "") for x in m if x.get("type") == "text")), c["finish_reason"]
r2 = ROOT / "paid_round2_2026-12-27"
for f, A, B in (("test_calls/raw/zai-glm-5-4/DOC-14_r1_try1.json", False, None), ("glm_32k_test/raw/zai-glm-5-4/DOC-18_r1_try1.json", True, False),
                ("glm_32k_test/raw/zai-glm-5-4/DOC-05_r1_try1.json", False, None), ("glm_32k_test/raw/zai-glm-5-4/DOC-14_r1_try1.json", False, None)):
    e = E(*saved(r2 / f)); ck(f"rule on the saved GLM reply {f[:12]} {f.split('/')[-1][:6]}: A {A}, B {B}", (e["A"], e["B"]) == (A, B), e)

# ---- request
p = G.build_prompt("DOC-14"); b = G.build_body(p); old = G.T.build_body(G.T.QWEN, p)
ck("request: same keys as the paid study models on OpenRouter", set(b) == set(old), set(b) ^ set(old))
ck("request: messages, JSON format and usage identical to theirs", all(b[k] == old[k] for k in ("messages", "response_format", "usage")))
ck("request: Z.ai only, no fallback", b["provider"] == {"order": ["z-ai"], "allow_fallbacks": False, "require_parameters": True} and b["model"] == "z-ai/glm-5.4")
ck("request: limit 32,000; no thinking, temperature, seed, top_p", b["max_tokens"] == 32000 and not {"temperature", "seed", "top_p", "top_k", "reasoning", "reasoning_effort"} & set(b))
ck("request: one user message, no system message", [m["role"] for m in b["messages"]] == ["user"])
ck("worst case of the 3 calls is under $0.50", sum(G.worst_case(G.build_prompt(d)) for d in G.DOCS) < 0.5)


# ---- made-up server
class Resp:
    def __init__(self, raw): self.status, self.raw = 200, raw
    def read(self): return self.raw
    def __enter__(self): return self
    def __exit__(self, *a): return False
class Server:
    def __init__(self, replies, ep=None, left=12.0, rise=None):
        self.replies, self.ep, self.left, self.rise, self.posts, self.gets, self.usage = list(replies), ep or {}, left, rise, [], [], 1.0
    def __call__(self, req, timeout=None):
        u = req.full_url; auth = req.get_header("Authorization")
        if u.endswith("/endpoints"):
            self.gets.append((u, auth))
            z = dict(provider_name="Z.AI", tag="z-ai/fp8", status=0, pricing=dict(prompt="0.0000014", completion="0.0000044"), max_completion_tokens=131072,
                     supported_parameters=["response_format", "structured_outputs", "max_tokens"]); z.update(self.ep)
            return Resp(json.dumps({"data": {"endpoints": [dict(z, provider_name="Other", tag="other/fp4"), z]}}).encode())
        if u.endswith("/key"):
            return Resp(json.dumps({"data": dict(label="hidden-label", usage=self.usage, usage_daily=0, limit=15, limit_remaining=self.left)}).encode())
        self.posts.append((u, auth, json.loads(req.data), timeout)); x = self.replies.pop(0)
        if isinstance(x, Exception): raise x
        self.usage += self.rise if self.rise is not None else ((x.get("usage") or {}).get("cost") or 0)
        return Resp(json.dumps(x).encode())
def ans(text, fin="stop", cost=0.03, ti=1800, to=6500, prov="Z.AI", model="z-ai/glm-5.4-20261202", **k):
    return {"id": "gen-1", "provider": prov, "model": model, "choices": [{"finish_reason": fin, "message": {"content": text}}],
            "usage": {"prompt_tokens": ti, "completion_tokens": to, "cost": cost, "completion_tokens_details": {"reasoning_tokens": 6000}}, **k}
i = 0
def go(replies, env=ENV, **k):
    global i
    i += 1; srv = Server(replies, **k); out = TMP / f"run{i}"; buf = io.StringIO(); naps = []
    with contextlib.redirect_stdout(buf):
        code = G.run(env, srv, out, naps.append)
    files = "".join(f.read_text(encoding="utf-8") for f in out.rglob("*") if f.is_file()) if out.exists() else ""
    ck(f"run {i}: no part of the key or its label on screen or in files", not any(KEY[j:j + 8] in buf.getvalue() + files for j in range(len(KEY) - 7)) and "hidden-label" not in buf.getvalue() + files)
    return code, srv, out, buf.getvalue(), naps

c, v, o, t, naps = go([ans(J(GOOD))] * 3)
ck("all good: passed, 3 calls in order, each once", c == 0 and "TEST PASSED" in t and "no failure found" in t and [x[2]["messages"][0]["content"] for x in v.posts] == [G.build_prompt(d) for d in G.DOCS], t)
ck("all good: key only in the header, provider list read without it", all(a == "Bearer " + KEY and KEY not in json.dumps(q) for _, a, q, _ in v.posts) and v.gets[0][1] is None)
ck("all good: full request saved = request sent", all(json.loads((o / f"requests/{d}.json").read_text(encoding="utf-8")) == v.posts[n][2] for n, d in enumerate(G.DOCS)))
ck("all good: report has finish reason, tokens, cost, provider", all(x in t for x in ("Finish reason: stop", "output tokens: 6500, of them thinking: 6000", "Cost: $0.0300", "provider: Z.AI", "Total cost: $0.0900", "matches the counted cost")), t)
with contextlib.redirect_stdout(io.StringIO()) as q: c2 = G.run(ENV, v, o, naps.append)
ck("a second start is refused, nothing sent", c2 == 2 and len(v.posts) == 3 and "REFUSED" in q.getvalue())
c, v, o, t, _ = go([ans(J(GOOD)), ans(J(LINE)), ans(J("None"))])
ck("one-line list: test passes on A, B failure said clearly", c == 0 and "TEST PASSED" in t and "FAILED in 1 reply/replies: DOC-18" in t, t)
c, v, o, t, _ = go([ans(J(GOOD)[:-9] + " " * 5000, "length", 0.1433, 1800, 32000), ans(J("1. ")), ans(J(GOOD))])
ck("unusable replies: all 3 still sent, NOT PASSED, 1 of 3 usable", c == 1 and len(v.posts) == 3 and "Usable replies: 1 of 3. TEST NOT PASSED" in t, t)
c, v, o, t, _ = go([ans(J(GOOD), "length", 0.1433, 1800, 32000)] * 3)
ck("three replies at the limit stay under the cap", len(v.posts) == 3 and "Total cost: $0.4299 of $0.50" in t, t)
H = lambda n: urllib.error.HTTPError("u", n, "x", {}, io.BytesIO(b'{"error":"busy ' + KEY.encode() + b'"}'))
for name, first, words_, cost in (("HTTP 429", H(429), "HTTP 429", "$0.0000"), ("HTTP 500", H(500), "HTTP 500", "$0.1464"), ("redirect 307", H(307), "HTTP 307", "$0.1464"),
        ("timeout", TimeoutError("timed out"), "TimeoutError", "$0.1464"), ("error body", {"error": {"code": 502, "message": "bad"}}, "error in the body", "$0.1464"),
        ("another provider", ans(J(GOOD), prov="DeepInfra"), "another provider", "$0.0300"), ("another model", ans(J(GOOD), model="z-ai/glm-5.3"), "another model", "$0.0300"),
        ("cost too high", ans(J(GOOD), cost=0.09), "unexpected cost", "$0.0900")):
    c, v, o, t, _ = go([first, ans(J(GOOD)), ans(J(GOOD))])
    ck(f"{name}: stops after 1 call, no retry, NOT PASSED, cost counted {cost}", c == 1 and len(v.posts) == 1 and words_ in t and "NOT PASSED" in t and "Total cost: " + cost in t and "DOC-18: not sent" in t, t)
x = ans(J(GOOD)); del x["usage"]["cost"]
c, v, o, t, _ = go([x] * 3, rise=0.0311); ck("no cost given: worked out from the tokens", c == 0 and "Cost: $0.0311 (worked out from tokens)" in t, t)
c, v, o, t, naps = go([ans(J(GOOD))] * 3, rise=0.05); ck("the key was charged more: waits 60 s, reads again, says so", naps == [60] and "MORE than the counted cost" in t, t)
c, v, o, t, naps = go([ans(J(GOOD))] * 3, rise=0.0); ck("balance lags: a note only", naps == [60] and "can lag" in t and c == 0, t)
for name, ep in (("status -2", dict(status=-2)), ("no strict JSON", dict(supported_parameters=["response_format", "max_tokens"])), ("higher price", dict(pricing=dict(prompt="0.0000014", completion="0.0000050"))),
                 ("limit too low", dict(max_completion_tokens=16000)), ("Z.ai not listed", dict(tag="someone/fp8"))):
    c, v, o, t, _ = go([], ep=ep); ck(f"provider list, {name}: nothing sent, nothing written", c == 1 and not v.posts and not o.exists() and "Nothing sent" in t, t)
c, v, o, t, _ = go([], left=0.2); ck("too little left on the key: nothing sent", c == 1 and not v.posts and not o.exists(), t)
c, v, o, t, _ = go([], env=TMP / "no_file.txt"); ck("no key: nothing sent", c == 1 and not v.posts and "not found" in t, t)
with contextlib.redirect_stdout(io.StringIO()) as q: c = G.main(["--run"])
ck("--run without --i-approve is refused", c == 2 and "REFUSED" in q.getvalue())
ck("redirects are never followed", G.NoRedirect().redirect_request() is None and any(isinstance(h, G.NoRedirect) for h in G.default_opener().__self__.handlers))

shutil.rmtree(TMP)
ck("no other file in this folder changed, no run/ made", snap() == before and not (HERE / "run").exists())
ck("the reused original files are unchanged", pins == {p: G.T._sha(p) for p in PINNED})
print(f"{sum(R)}/{len(R)} passed"); raise SystemExit(0 if all(R) else 1)
