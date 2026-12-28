"""Offline tests: made-up key, made-up server, network blocked, .env guarded.   python -I -B -X utf8 tests/test_mistral_noformat.py"""
import sys
sys.dont_write_bytecode = True
import builtins, contextlib, hashlib, importlib.util, io, json, os, shutil, socket, urllib.error, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent; ROOT = HERE.parent; TMP = HERE / "tests/_tmp"
def blocked(*a, **k): raise RuntimeError("NETWORK BLOCKED")
socket.socket = blocked; socket.create_connection = blocked; urllib.request.urlopen = blocked
for k in ("OPENROUTER_API_KEY", "MISTRAL_API_KEY", "GEMINI_API_KEY"): os.environ.pop(k, None)
_open, _rt = io.open, Path.read_text
def guard(p):
    if Path(str(p)).name == ".env": raise RuntimeError("the real key file was touched")
Path.read_text = lambda self, *a, **k: (guard(self), _rt(self, *a, **k))[1]
builtins.open = lambda p, *a, **k: (guard(p), _open(p, *a, **k))[1]
s = importlib.util.spec_from_file_location("nf", HERE / "mistral_noformat_test.py"); X = importlib.util.module_from_spec(s); s.loader.exec_module(X)
R = []
def ck(name, c, info=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ") + name + ("" if c else f"  <-- {str(info)[:500]}"))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
snap = lambda: {p.as_posix(): sha(p) for p in HERE.rglob("*") if p.is_file() and "_tmp" not in p.parts}
before = snap(); shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir()
KEY = "fakeKEYfortests-QzXw73LmPv92RtYb"                       # made up
ENV = TMP / "fake_env.txt"; ENV.write_text(f"MISTRAL_API_KEY={KEY}\n", encoding="utf-8")
S5 = dict(company_and_products=3, target_market_and_customers=4, competition=3, strategy_and_growth_plans=3, financial_summary=2)
def J(fd): return json.dumps({**S5, "flaw_description": fd}, ensure_ascii=False)
GOOD = J('1. Revenue fell to 12. - It rose, see "Sales rose."\n2. We have no rivals. - The rivals part names two.')
LINE = J("1. Revenue fell to 12. - It rose, not fell. 2. We have no rivals. - The rivals part names two.")

# ---- request
p = X.G.build_prompt("DOC-14"); b = X.build_body(p); old = X.T.build_body(X.MODEL, p)
ck("request: earlier Mistral request minus response_format, limit 16,000, nothing else", {k: v for k, v in old.items() if k not in ("response_format", "max_tokens")} == {k: v for k, v in b.items() if k != "max_tokens"} and b["max_tokens"] == 16000, b.keys())
ck("request: only model, messages, max_tokens; one user message", set(b) == {"model", "messages", "max_tokens"} and [m["role"] for m in b["messages"]] == ["user"] and b["model"] == "zai-glm-5-4")
ck("worst case of 6 calls under $0.50", sum(X.worst_case(X.G.build_prompt(d)) for d in X.CALLS) < 0.5)
ck("prices $1.40 / $4.40", (round(X.PRICE_IN * 1e6, 6), round(X.PRICE_OUT * 1e6, 6)) == (1.4, 4.4))

# ---- rules on single answers (expected values by hand)
for name, t, fin, tok, A, B, n, q in [
    ("good, both kinds of backslash", GOOD, "stop", 900, True, True, 1, 2), ("one line, no backslash", LINE, "stop", 900, True, False, 0, 0),
    ("None", J("None"), "stop", 900, True, None, 0, 0), ("code fence", "```json\n" + GOOD + "\n```", "stop", 900, False, None, 1, 2),
    ("text before the JSON", "Here it is:\n" + GOOD, "stop", 900, False, None, 1, 2), ("text after the JSON", GOOD + "\nDone.", "stop", 900, False, None, 1, 2),
    ("real line break inside the text (not valid JSON)", GOOD.replace("\\n", "\n"), "stop", 900, False, None, 0, 2),
    ("closed early by a quote mark", J("1. X")[:-2] + '"\n\n}', "stop", 900, False, None, 0, 0), ("at the limit 16,000", GOOD, "stop", 16000, False, True, 1, 2),
    ("just below the limit", GOOD, "stop", 15999, True, True, 1, 2), ("finish length", GOOD, "length", 9000, False, True, 1, 2),
    ("empty", "", "stop", 900, False, None, 0, 0), ("double backslash n does not count", J("1. Revenue fell to 12.\\n2. We have no rivals."), "stop", 900, True, None, 0, 0)]:
    e = X.judge_reply(t, fin, tok); g = e["backslashes"]
    ck(f"rule: {name}", e["A"] == A and (e["B"] == B or "double" in name) and (g["newline"], g["quote"]) == (n, q), e)
ck("backslashes in an unusable non-JSON answer are 'cannot be judged'", "cannot be judged" in X.backslash_text(X.backslashes("```json\n" + GOOD + "\n```")))
def saved(f):
    c = json.loads((ROOT / f).read_text(encoding="utf-8"))["choices"][0]
    return X.T.read_parts(c["message"]["content"])[0], c["finish_reason"]
base = "paid_round2_2026-12-27/"
for f, A in ((base + "test_calls/raw/zai-glm-5-4/DOC-14_r1_try1.json", False), (base + "glm_32k_test/raw/zai-glm-5-4/DOC-14_r1_try1.json", False), (base + "glm_32k_test/raw/zai-glm-5-4/DOC-05_r1_try1.json", False),
             (base + "glm_32k_test/raw/zai-glm-5-4/DOC-18_r1_try1.json", True), *[(f"glm54_openrouter_test_2026-12-27/run/raw/{d}.json", True) for d in ("DOC-05", "DOC-14", "DOC-18")]):
    e = X.judge_reply(*saved(f), 900); g = e["backslashes"]
    ck(f"saved GLM reply {f.split('/')[-3]}/{f[-20:-5]}: A {A}, no backslash", e["A"] == A and g["newline"] + g["quote"] + g["other"] == 0, (e["A"], g))
f = sorted((ROOT / base / "raw/mistral-5-flash").glob("*.json"))[0]; e = X.judge_reply(*saved(f.relative_to(ROOT)), 900)
ck("saved Mistral 5 Flash reply: backslashes found", e["A"] and e["backslashes"]["newline"] > 0, e)

# ---- made-up server
class Resp:
    def __init__(self, raw): self.status, self.raw = 200, raw
    def read(self): return self.raw
    def __enter__(self): return self
    def __exit__(self, *a): return False
class Server:
    def __init__(self, replies): self.replies, self.posts = list(replies), []
    def __call__(self, req, timeout=None):
        self.posts.append((req.full_url, req.get_header("Authorization"), json.loads(req.data))); x = self.replies.pop(0)
        if isinstance(x, Exception): raise x
        return Resp(x if isinstance(x, bytes) else json.dumps(x).encode())
def ans(t, fin="stop", ti=1800, to=6500, model="zai-glm-5-4", parts=True):
    c = [{"type": "thinking", "thinking": [{"type": "text", "text": "thinking {\"a\": 1}"}]}, {"type": "text", "text": t}] if parts else t
    return {"id": "x1", "model": model, "choices": [{"finish_reason": fin, "message": {"role": "assistant", "content": c}}], "usage": {"prompt_tokens": ti, "completion_tokens": to, "completion_tokens_details": {"reasoning_tokens": 6000}}}
i = 0
def go(replies, env=ENV):
    global i
    i += 1; srv = Server(replies); out = TMP / f"run{i}"; buf = io.StringIO()
    with contextlib.redirect_stdout(buf): code = X.run(env, srv, out)
    files = "".join(f.read_text(encoding="utf-8") for f in out.rglob("*") if f.is_file()) if out.exists() else ""
    ck(f"run {i}: no part of the key on screen or in files", not any(KEY[j:j + 8] in buf.getvalue() + files for j in range(len(KEY) - 7)))
    return code, srv, out, buf.getvalue()
c, v, o, t = go([ans(GOOD)] * 6)
ck("6 good: PASSED, 6 calls in the fixed order, to Mistral", c == 0 and "TEST PASSED" in t and [x[2]["messages"][0]["content"] for x in v.posts] == [X.G.build_prompt(d) for d in X.CALLS] and {x[0] for x in v.posts} == {"https://api.mistral.ai/v1/chat/completions"}, t)
ck("6 good: no format setting was sent; key only in the header", all("response_format" not in q and KEY not in json.dumps(q) and a == "Bearer " + KEY for _, a, q in v.posts))
ck("6 good: saved request = sent request", all(json.loads((o / f"requests/{k}_{d}.json").read_text(encoding="utf-8")) == v.posts[k - 1][2] for k, d in enumerate(X.CALLS, 1)))
ck("6 good: B, backslashes, tokens and cost in the report", all(w in t for w in ("numbered line: yes", 'yes (\\n 1, \\" 2)', "output tokens: 6500, of them thinking: 6000", "Cost: $0.0311", "written correctly in 6 of 6", "Total cost: $0.1867")), t)
with contextlib.redirect_stdout(io.StringIO()) as q: c2 = X.run(ENV, v, o)
ck("second start refused, nothing sent", c2 == 2 and len(v.posts) == 6)
c, v, o, t = go([ans(LINE)] * 6); ck("B fails and no backslashes: still PASSED on rule A, both said clearly", c == 0 and "TEST PASSED" in t and "FAILED in reply 1 (DOC-14)" in t and "Correctly written backslashes: NO" in t and "not shown to be the cause" in t, t)
c, v, o, t = go([ans(GOOD, parts=False)] * 6); ck("reply as plain text also read", c == 0, t)
bad = ans("```json\n" + GOOD + "\n```")
c, v, o, t = go([ans(GOOD), bad] + [ans(GOOD)] * 4); ck("1 unusable: goes on, all 6 sent, NOT PASSED, nothing repaired", c == 1 and len(v.posts) == 6 and "Usable replies: 5 of 6 (6 sent). TEST NOT PASSED" in t, t)
c, v, o, t = go([bad, ans(GOOD), bad, ans(GOOD)]); ck("second unusable: stops after call 3", c == 1 and len(v.posts) == 3 and "second unusable reply" in t and "4. DOC-14: not sent" in t, t)
run_away = ans('{"company_and_products": 4, "flaw_description": "1. It says: "' + "\n" * 5000, "length", 1800, 16000)
c, v, o, t = go([run_away, ans(GOOD)]); ck("limit reached: stops at once, cost at the limit", c == 1 and len(v.posts) == 1 and "reached the output limit" in t and "longest run of blanks: 5000" in t and "Total cost: $0.0729" in t, t)
c, v, o, t = go([ans("")] * 2); ck("empty replies: unusable, stops at the second", c == 1 and len(v.posts) == 2, t)
H = lambda n: urllib.error.HTTPError("u", n, "x", {}, io.BytesIO(b'{"error":"busy ' + KEY.encode() + b'"}'))
nt = ans(GOOD); nt["usage"] = {}
for name, first, w, cost in (("HTTP 429", H(429), "HTTP 429", "$0.0000"), ("HTTP 500", H(500), "HTTP 500", "$0.0760"), ("redirect", H(307), "HTTP 307", "$0.0760"), ("timeout", TimeoutError("slow"), "TimeoutError", "$0.0760"),
        ("unreadable body", b"<html>", "no readable reply", "$0.0760"), ("another model", ans(GOOD, model="zai-glm-5-3"), "another model", "$0.0311"), ("no token counts", nt, "token counts are missing", "$0.0760")):
    c, v, o, t = go([first, ans(GOOD)]); ck(f"{name}: stops after 1 call, no retry, cost {cost}", c == 1 and len(v.posts) == 1 and w in t and "NOT PASSED" in t and "Total cost: " + cost in t, t)
c, v, o, t = go([], env=TMP / "none.txt"); ck("no key: nothing sent or written", c == 1 and not v.posts and not o.exists())
with contextlib.redirect_stdout(io.StringIO()) as q: c = X.main(["--run"])
ck("--run without --i-approve refused", c == 2 and "REFUSED" in q.getvalue())
shutil.rmtree(TMP)
ck("no other file here changed, no run/ made", snap() == before and not (HERE / "run").exists())
ck("reused original files unchanged", all(sha(ROOT / r) == h for r, h in X.FILES.values()))
print(f"\n{sum(R)}/{len(R)} passed"); sys.exit(not all(R))
