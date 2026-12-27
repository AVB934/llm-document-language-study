"""Offline tests of glm_32k_test.py: fake key and server, network blocked, files only in tests/_tmp_glm32k/ (removed at the end)."""
import contextlib, importlib.util, io, json, os, shutil, socket, sys, urllib.error
from pathlib import Path
sys.dont_write_bytecode = True
os.environ.pop("MISTRAL_API_KEY", None)
def no_net(*a, **k): raise OSError("network blocked")
socket.socket.connect = no_net; socket.create_connection = no_net; socket.getaddrinfo = no_net
H = Path(__file__).resolve().parent.parent; TMP = H / "tests" / "_tmp_glm32k"; TMP.mkdir()
s = importlib.util.spec_from_file_location("g", H / "glm_32k_test.py"); g = importlib.util.module_from_spec(s); s.loader.exec_module(g)
KEY = "FAKEabcd1234EFGH5678ijkl9012MNOP"; RES = []; OUT = []
def ok(n, c, d=""): RES.append(bool(c)); print("PASS" if c else "FAIL", n, "" if c else str(d)[-900:])
GOOD = json.dumps({"company_and_products": 3, "target_market_and_customers": 3, "competition": 2, "strategy_and_growth_plans": 3, "financial_summary": 2, "flaw_description": "1. A copied sentence. - A reason."})
class Resp:
    status = 200
    def __init__(s, b): s.b = b
    def __enter__(s): return s
    def __exit__(s, *a): return False
    def read(s): return s.b
def case(name, plan, cfg=None):
    d = TMP / name; d.mkdir(); reqs = []
    for f in ("round2_config.json", "run_order.json"): (d / f).write_bytes((H / "glm_32k_test" / f).read_bytes())
    (d / "env.txt").write_text(f"MISTRAL_API_KEY={KEY}\n")
    def srv(req, timeout=None):
        b = json.loads(req.data); reqs.append(b); e = plan[len(reqs) - 1]
        if isinstance(e, int): raise urllib.error.HTTPError(req.full_url, e, "x", {}, io.BytesIO(b'{"message":"no"}'))
        if e == "timeout": raise TimeoutError("timed out")
        text, fin, out = {"ok": (GOOD, "stop", 9000), "run": ('{\n"flaw_description": "1. it says: "' + "\n" * 5000, "length", 32000), "bad": ("not json", "stop", 500)}[e]
        return Resp(json.dumps({"id": "x", "model": b["model"], "choices": [{"finish_reason": fin, "message": {"content": [{"type": "text", "text": text}]}}],
                                "usage": {"prompt_tokens": 2000, "completion_tokens": out, "completion_tokens_details": {"reasoning_tokens": 400}}}).encode())
    def go():
        o = io.StringIO()
        with contextlib.redirect_stdout(o): c = g.run(d, H / "test_calls", d / "env.txt", srv, lambda x: None)
        OUT.append(o.getvalue()); return c, o.getvalue()
    return go, reqs, d
go, rq, d = case("ok", ["ok"] * 5); c, o = go()
ok("5 good replies: 5 calls, 5 different documents, exit 0", c == 0 and len(rq) == 5 and len({r["messages"][0]["content"] for r in rq}) == 5 and "failed 0" in o, o)
want = g.N.T.build_body(g.GLM, "X"); ok("request equals the earlier one except max_tokens 32,000", all({**r, "messages": 0, "max_tokens": 0} == {**want, "messages": 0, "max_tokens": 0} and r["max_tokens"] == 32000 for r in rq) and want["max_tokens"] == 128000)
c, o = go(); ok("a second start is refused", c == 2 and len(rq) == 5)
for n, plan, k in (("two runaways", ["run", "run"], 2), ("mixed failures", ["bad", "ok", "run"], 3)):
    go, rq, d = case(n.replace(" ", ""), plan + ["ok"] * 5); c, o = go(); ok(f"{n}: stops after the 2nd failure", c == 1 and len(rq) == k and "2 failed" in o and "runaway YES" in o, o)
go, rq, d = case("one", ["ok", "run", "ok", "ok", "ok"]); c, o = go(); ok("one failure: all 5 are sent", len(rq) == 5 and "failed 1" in o, o)
for e in (429, 400, 401, 500, "timeout"):
    go, rq, d = case(f"p{e}", [e] + ["ok"] * 5); c, o = go(); ok(f"other problem ({e}): stops at once", c == 1 and len(rq) == 1, o)
spent = g.N.Q.round_spent(H / "test_calls"); w = max(g.G.T.worst_case(g.GLM, g.G.T.build_prompt(x)) for x in g.DOCS)
ok("worst case of everything stays under $1.50", spent + 5 * w <= 1.5 and spent + .92 <= 1.5, (spent, w))
T = "".join(OUT) + "".join(p.read_text(encoding="utf-8", errors="replace") for p in TMP.rglob("*") if p.is_file() and p.name != "env.txt")
ok("no piece of the key on screen or in files", not any(KEY[i:i + 6] in T for i in range(len(KEY) - 5)))
shutil.rmtree(TMP); print(f"{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
