"""Offline tests for check_glm_listed.py: fake key, fake server, network blocked, the real .env guarded against opening."""
import builtins, contextlib, email.message, hashlib, importlib.util, io, json, os, socket, sys, tempfile, urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.pop("MISTRAL_API_KEY", None)                    # this test process only
HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "check_glm_listed.py"
ROOT = HERE.parent.parent.parent
REAL_ENV = os.path.normcase(str(ROOT / ".env"))
env_opened, net_tried = [], []


def guard(real):
    def f(file, *a, **k):
        if isinstance(file, (str, os.PathLike)) and os.path.normcase(os.path.abspath(file)) == REAL_ENV:
            env_opened.append(1); raise RuntimeError("real key file touched")
        return real(file, *a, **k)
    return f


def no_net(*a, **k):
    net_tried.append(1); raise OSError("network blocked")


builtins.open = guard(builtins.open); io.open = guard(io.open)
socket.socket.connect = no_net; socket.create_connection = no_net; socket.getaddrinfo = no_net

spec = importlib.util.spec_from_file_location("cgl", SCRIPT)
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)

KEY = "FAKEabcd1234EFGH5678ijkl9012MNOP"
ENV_LINE = f"OTHER=zzz\nMISTRAL_API_KEY={KEY}\n"
M = c.MODEL
results = []


def ok(name, cond):
    results.append(bool(cond)); print("PASS" if cond else "FAIL", name)


class Resp:
    def __init__(self, status, body): self.status, self.body = status, body
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return self.body


def lst(*entries):
    return json.dumps({"object": "list", "data": [e if isinstance(e, dict) else {"id": e} for e in entries]}).encode()


def go(folder, body=b"", status=200, exc=None, env=ENV_LINE):
    env_file = Path(folder) / "fake_env.txt"; env_file.write_text(env, encoding="utf-8")
    sent = []

    def opener(req, timeout=None):
        sent.append(req)
        if exc: raise exc
        if status >= 300:
            raise urllib.error.HTTPError(req.full_url, status, "x", email.message.Message(), io.BytesIO(body))
        return Resp(status, body)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = c.main(["--run"], env_file=env_file, out_dir=folder, opener=opener)
    p = Path(folder) / c.LOG
    log = p.read_text(encoding="utf-8") if p.is_file() else ""
    return code, buf.getvalue(), sent, log


def clean(*texts):
    return not any(KEY[i:i + 6] in t for t in texts for i in range(len(KEY) - 5))


def tmp(): return tempfile.TemporaryDirectory()


full = {"id": M, "capabilities": {"completion_chat": True, "vision": False, "odd": "text"}, "max_context_length": 1048576,
        "default_model_temperature": None, "deprecation": None, "description": "SECRETDESC"}
with tmp() as d:
    code, out, sent, log = go(d, lst("a", full, "b"))
    ok("listed: exit 0, yes, count 3", code == 0 and "listed (exact name): yes" in out and "models in list: 3" in out)
    ok("exactly one request: GET, right address, no body", len(sent) == 1 and sent[0].get_method() == "GET"
       and sent[0].full_url == "https://api.mistral.ai/v1/models" and sent[0].data is None)
    ok("facts shown: capabilities, context, empty values", "capability completion_chat: yes" in out and "capability vision: no" in out
       and "max_context_length: 1048576" in out and "deprecation: none given" in out)
    ok("other fields not shown or logged", "SECRETDESC" not in out + log and "odd" not in out)
    ok("log: one record, outcome listed", len(log.splitlines()) == 1 and json.loads(log)["outcome"] == "listed")
    ok("key and its pieces absent", clean(out, log))
    code, out, sent, log2 = go(d, lst(full))
    ok("second run refused after success, nothing sent, log unchanged", code == 2 and "REFUSED" in out and not sent and log2 == log)
with tmp() as d:
    code, out, sent, log = go(d, lst("zai-glm-5-3", M + "-x", M.upper(), " " + M, "zai-glm-5-4"))
    ok("near names do not count: exit 3, NO", code == 3 and "listed (exact name): NO" in out and json.loads(log)["outcome"] == "not_listed")
    code, out, sent, log = go(d, lst(M))
    ok("run allowed after 'not listed'; log appended; no facts is fine", code == 0 and len(log.splitlines()) == 2 and "no capability fields" in out)
for st in (401, 403, 429, 500):
    with tmp() as d:
        code, out, sent, log = go(d, f"bad key {KEY} and piece {KEY[3:15]}\nBearer {KEY}".encode(), status=st)
        ok(f"HTTP {st}: exit 1, one attempt, key hidden", code == 1 and len(sent) == 1 and f"HTTP status: {st}" in out and clean(out, log))
with tmp() as d:
    code, out, sent, log = go(d, exc=TimeoutError(f"timed out {KEY}"))
    ok("timeout: exit 1, one attempt, key hidden", code == 1 and len(sent) == 1 and "none (no response)" in out and clean(out, log))
    code, *_ = go(d, lst(M)); ok("run allowed after a failure", code == 0)
for name, body in (("not JSON", b"<html>"), ("no data", b"{}"), ("empty list", b'{"data": []}'), ("id not text", b'{"data": [{"id": 5}]}'), ("data not a list", b'{"data": "x"}')):
    with tmp() as d:
        code, out, sent, log = go(d, body)
        ok(f"unreadable list ({name}): exit 1", code == 1 and json.loads(log)["outcome"] == "bad_list")
with tmp() as d:
    code, out, sent, log = go(d, lst(M), env="OTHER=1\n")
    ok("no key: exit 1, nothing sent", code == 1 and not sent and json.loads(log)["outcome"] == "no_key")
with tmp() as d:
    code, out, sent, log = go(d, lst({"id": M, "deprecation": "x\n" + KEY + "\x1b[31m"}))
    ok("odd text in a field: key hidden, no control characters", code == 0 and clean(out, log) and "\x1b" not in out + log)
for args in ([], ["--ru"], ["--run", "--model", "x"]):
    try:
        with contextlib.redirect_stderr(io.StringIO()): c.main(args)
        r = None
    except SystemExit as e: r = e.code
    ok(f"arguments {args}: refused", r == 2)
req = urllib.request.Request(c.URL, headers={"Authorization": "Bearer " + KEY})
ok("redirect not followed", c.NoRedirect().redirect_request(req, None, 302, "x", {}, "https://elsewhere.invalid/") is None)
src = SCRIPT.read_text(encoding="utf-8")
ok("code has no generation address or POST", "chat/completions" not in src and "POST" not in src)
ok("network never tried", not net_tried)
ok("real key file never opened", not env_opened)
ok("no log written in the real folder", not (HERE.parent / c.LOG).exists())
print(f"\n{sum(results)}/{len(results)} passed | script sha256 {hashlib.sha256(SCRIPT.read_bytes()).hexdigest()}")
sys.exit(0 if all(results) else 1)
