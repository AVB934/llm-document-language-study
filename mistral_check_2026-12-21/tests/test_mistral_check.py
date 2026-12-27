"""Tests for mistral_check.py. FAKE keys, FAKE .env files, a FAKE server only. Real sockets are blocked for the whole
in-process test, and urllib's real urlopen is replaced by a tripwire. The real .env is never read: every test passes
its own env_file, and MISTRAL_API_KEY / OPENROUTER_API_KEY are removed from this test process's environment first.

Run from mistral_check_2026-12-21/:  python -I tests/test_mistral_check.py

The expected answers (screen lines, exit codes, request counts, log contents) were written into this file BEFORE
mistral_check.py existed.
"""
import ast, contextlib, io, json, os, re, socket, subprocess, sys, tempfile, urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
ROOT = HERE.parent
FLINT = ROOT / "flint_check_2026-12-20" / "flint_call.py"
FLINT_SHA = "3eec2445f2ae729d962d6425608ac877691756a440d0ab149a47379a8c67efdb"

os.environ.pop("MISTRAL_API_KEY", None)          # never let a real key in this process's environment reach a test
os.environ.pop("OPENROUTER_API_KEY", None)

# ---------------------------------------------------------------- block the network BEFORE importing the script
def _no_net(*a, **k):
    raise RuntimeError("NETWORK USED IN A TEST")
socket.socket = _no_net; socket.create_connection = _no_net; socket.getaddrinfo = _no_net
REAL_URLOPEN_CALLS = []
def _tripwire(*a, **k):
    REAL_URLOPEN_CALLS.append(1); raise RuntimeError("real urlopen used in a test")
urllib.request.urlopen = _tripwire

sys.path.insert(0, str(HERE))
import mistral_check as M        # noqa: E402

RESULTS = []
ALL_LINES = []
KEY = "Zq8Xw3Lp0Vb7Nn2Kd5Rt9Hs4Gm1Yc6Fj"          # fake, 32 characters
PIECES6 = [KEY[i:i + 6] for i in range(len(KEY) - 5)]
NANO = "ministral-nano-2512"                     # fake name used only in tests


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


def capture(fn, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            code = fn(*a, **k)
        except SystemExit as e:
            code = e.code
    lines = buf.getvalue().splitlines()
    ALL_LINES.extend(lines)
    return code, lines


# ================================================================ EXPECTED ANSWERS (written first)
P_DUP = "more than one MISTRAL_API_KEY line"
P_EMPTY = "empty value"
P_SPACE = "space before or after the key"
P_QUOTE = "quote marks"
P_BREAK = "line break inside the key (next line looks like the rest of it)"
P_INSIDE = "space inside the key"
P_NONASCII = "non-ASCII character"
P_OTHER = "characters other than letters, digits, - or _"
P_BOM = "file starts with a hidden BOM mark (the key line is not seen)"

A_PRESENT, A_MISSING = "[A] .env file: present", "[A] .env file: missing"
A_NO_OTHER = "[A] other .env-like files: none"
A_YES_FILE = "[A] MISTRAL_API_KEY found: yes (source: .env)"
A_YES_ENV = "[A] MISTRAL_API_KEY found: yes (source: environment)"
A_NO = "[A] MISTRAL_API_KEY found: no"
A_FINE = "[A] format: looks fine"
A_NOT_CHECKED = "[A] format: not checked (no key line)"
A_LOG = "[A] logged to check_A_log.jsonl"
prob = lambda *p: "[A] format problem: " + "; ".join(p)

# case: (.env text or None (no file), bytes?, environment value or None, extra file names,
#        expected lines, expected exit code, expected loaded value)
A_CASES = {
    "clean":            (f"MISTRAL_API_KEY={KEY}\n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, A_FINE, A_LOG], 0, KEY),
    "clean CRLF file":  (f"OTHER=1\r\nMISTRAL_API_KEY={KEY}\r\n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, A_FINE, A_LOG], 0, KEY),
    "export":           (f"export MISTRAL_API_KEY={KEY}\n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, A_FINE, A_LOG], 0, KEY),
    "spaces around =":  (f"MISTRAL_API_KEY = {KEY}\n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, A_FINE, A_LOG], 0, KEY),
    "comment + _OLD":   (f"# MISTRAL_API_KEY=old\nMISTRAL_API_KEY_OLD=x\nMISTRAL_API_KEY={KEY}\n", None, [],
                         [A_PRESENT, A_NO_OTHER, A_YES_FILE, A_FINE, A_LOG], 0, KEY),
    "no key line":      ("OTHER=1\n", None, [], [A_PRESENT, A_NO_OTHER, A_NO, A_NOT_CHECKED, A_LOG], 1, ""),
    "empty value":      ("MISTRAL_API_KEY=\n", None, [], [A_PRESENT, A_NO_OTHER, A_NO, prob(P_EMPTY), A_LOG], 1, ""),
    "trailing space":   (f"MISTRAL_API_KEY={KEY}  \n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, prob(P_SPACE), A_LOG], 1, KEY),
    "double quotes":    (f'MISTRAL_API_KEY="{KEY}"\n', None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, prob(P_QUOTE), A_LOG], 1, KEY),
    "single quotes":    (f"MISTRAL_API_KEY='{KEY}'\n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, prob(P_QUOTE), A_LOG], 1, KEY),
    "quotes + space":   (f'MISTRAL_API_KEY="{KEY}" \n', None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, prob(P_SPACE, P_QUOTE), A_LOG], 1, KEY),
    "line break":       (f"MISTRAL_API_KEY={KEY[:16]}\n{KEY[16:]}\n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, prob(P_BREAK), A_LOG], 1, KEY[:16]),
    "two key lines":    (f"MISTRAL_API_KEY={KEY}\nMISTRAL_API_KEY=other\n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, prob(P_DUP), A_LOG], 1, KEY),
    "space inside":     (f"MISTRAL_API_KEY={KEY[:16]} {KEY[16:]}\n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, prob(P_INSIDE), A_LOG], 1, f"{KEY[:16]} {KEY[16:]}"),
    "non-ASCII":        (f"MISTRAL_API_KEY={KEY[:-1]}\u00e9\n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, prob(P_NONASCII), A_LOG], 1, KEY[:-1] + "\u00e9"),
    "other characters": (f"MISTRAL_API_KEY={KEY}!\n", None, [], [A_PRESENT, A_NO_OTHER, A_YES_FILE, prob(P_OTHER), A_LOG], 1, KEY + "!"),
    "BOM first line":   ("\ufeff" + f"MISTRAL_API_KEY={KEY}\n", None, [], [A_PRESENT, A_NO_OTHER, A_NO, prob(P_BOM), A_LOG], 1, ""),
    "environment":      (None, KEY, [], [A_MISSING, A_NO_OTHER, A_YES_ENV, A_FINE, A_LOG], 0, KEY),
    "environment space": (None, KEY + " ", [], [A_MISSING, A_NO_OTHER, A_YES_ENV, prob(P_SPACE), A_LOG], 1, KEY + " "),
    "only .env.txt":    (None, None, [".env.txt"], [A_MISSING, "[A] other .env-like files: .env.txt", A_NO, A_NOT_CHECKED, A_LOG], 1, ""),
    "with .env.example": (f"MISTRAL_API_KEY={KEY}\n", None, [".env.example"],
                          [A_PRESENT, "[A] other .env-like files: .env.example", A_YES_FILE, A_FINE, A_LOG], 0, KEY),
}

B_REQ = "[B] request: GET https://api.mistral.ai/v1/models (no body)"
B_LOG = "[B] logged to check_B_log.jsonl"
B_STOP = "[B] STOP: check B failed; a rerun is allowed"
B_REFUSED = "[B] REFUSED: check B already succeeded (see check_B_log.jsonl); not sent again"
B_NO_KEY = "[B] STOP: MISTRAL_API_KEY not found; nothing sent"
B_LIST = {"object": "list", "data": [{"id": "mistral-large-latest"}, {"id": NANO}, {"id": "Mistral-Nano-Lite"},
                                     {"id": "codestral-latest"}, {"id": "x", "note": KEY}]}
B_OK_LINES = [B_REQ, "[B] HTTP status: 200", "[B] models in list: 5",
              '[B] names containing "nano": Mistral-Nano-Lite, ministral-nano-2512', B_LOG]
B_401_BODY = json.dumps({"message": "Unauthorized", "detail": f"bad key {KEY} / Bearer {KEY}"}).encode()
B_401_LINES = [B_REQ, "[B] HTTP status: 401",
               '[B] error (scrubbed): {"message": "Unauthorized", "detail": "bad key [REMOVED] / Bearer [REMOVED]"}', B_STOP, B_LOG]
B_TIMEOUT_LINES = [B_REQ, "[B] HTTP status: none (no response)", "[B] error (scrubbed): TimeoutError: timed out", B_STOP, B_LOG]
B_BADJSON_LINES = [B_REQ, "[B] HTTP status: 200", "[B] error (scrubbed): reply is not a readable model list", B_STOP, B_LOG]
B_NONANO_LINES = [B_REQ, "[B] HTTP status: 200", "[B] models in list: 2", '[B] names containing "nano": none', B_LOG]

C_MODEL = f"[C] model: {NANO} (in allowlist)"
C_REQ = "[C] request: POST https://api.mistral.ai/v1/chat/completions, max_tokens 500, one attempt, no retry"
C_LOG = "[C] logged to check_C_log.jsonl"
C_STOP = "[C] STOP: check C failed; no retry"
C_EMPTY = "[C] REFUSED: the allowlist is empty; nothing sent"
C_NOT_IN = "[C] REFUSED: {} is not in the allowlist; nothing sent"
C_NON_NANO = '[C] REFUSED: the allowlist has a name without "nano"; nothing sent'
C_TWICE = "[C] REFUSED: check_C_log.jsonl has an earlier run that may have reached the model; check C is not run again; nothing sent"
C_RERUN = "[C] note: rerun allowed: every earlier run was rejected before the model answered (HTTP 400 or above, no tokens, no reply)"
C_NO_KEY = "[C] STOP: MISTRAL_API_KEY not found; nothing sent"
C_OK_RESP = {"id": "c1", "model": NANO, "choices": [{"message": {"role": "assistant", "content": "ready"}, "finish_reason": "stop"}],
             "usage": {"prompt_tokens": 9, "completion_tokens": 2, "total_tokens": 11}}
C_OK_LINES = [C_MODEL, C_REQ, "[C] HTTP status: 200", f"[C] model returned: {NANO}", "[C] finish_reason: stop", "[C] tokens prompt/completion/total: 9/2/11",
              "SECONDS", "[C] reply: ready", "[C] cost: not in response", C_LOG]
C_BODY = {"model": NANO, "messages": [{"role": "user", "content": "Reply with the word ready"}], "max_tokens": 500}

FIXED = [re.compile(p) for p in (
    r"^\[A\] \.env file: (present|missing)$", r"^\[A\] other \.env-like files: .+$",
    r"^\[A\] MISTRAL_API_KEY found: (yes \(source: (\.env|environment)\)|no)$",
    r"^\[A\] format: (looks fine|not checked \(no key line\))$", r"^\[A\] format problem: .+$", r"^\[A\] logged to check_A_log\.jsonl$",
    r"^\[B\] request: GET https://api\.mistral\.ai/v1/models \(no body\)$", r"^\[B\] HTTP status: (\d{3}|none \(no response\))$",
    r"^\[B\] models in list: \d+$", r'^\[B\] names containing "nano": .+$', r"^\[B\] error \(scrubbed\): .*$",
    r"^\[B\] (STOP|REFUSED): .+$", r"^\[B\] logged to check_B_log\.jsonl$",
    r"^\[C\] model: .+ \(in allowlist\)$", r"^\[C\] request: POST https://api\.mistral\.ai/v1/chat/completions, max_tokens 500, one attempt, no retry$", r"^\[C\] finish_reason: .+$",
    r"^\[C\] HTTP status: (\d{3}|none \(no response\))$", r"^\[C\] model returned: .+$", r"^\[C\] note: model returned differs from the one requested$", r"^\[C\] note: rerun allowed: .+$",
    r"^\[C\] tokens prompt/completion/total: .+$", r"^\[C\] seconds: \d+\.\d\d$", r"^\[C\] reply: .*$", r"^\[C\] cost: .+$",
    r"^\[C\] error \(scrubbed\): .*$", r"^\[C\] (STOP|REFUSED): .+$", r"^\[C\] logged to check_C_log\.jsonl$",
    r"^REFUSED: .+$",
)]


# ================================================================ fake server
class FakeResp:
    def __init__(self, status, body):
        self.status, self._body = status, body
    def read(self):
        return self._body
    def getcode(self):
        return self.status
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False


class FakeServer:
    """answers: list of ("ok", status, body_bytes) | ("http", code, body_bytes) | ("timeout",)"""
    def __init__(self, *answers):
        self.answers, self.requests = list(answers), []
    def __call__(self, req, timeout=None):
        self.requests.append(dict(method=req.get_method(), url=req.full_url, data=req.data,
                                  headers=dict(req.header_items()), timeout=timeout))
        a = self.answers.pop(0)
        if a[0] == "ok":
            return FakeResp(a[1], a[2])
        if a[0] == "http":
            raise urllib.error.HTTPError(req.full_url, a[1], "error", None, io.BytesIO(a[2]))
        raise TimeoutError("timed out")


def jb(o):
    return json.dumps(o).encode()


def world(tmp, env_text=KEY, raw=None):
    """A fake folder with a fake .env (MISTRAL_API_KEY=<env_text>) and an empty out folder."""
    tmp = Path(tempfile.mkdtemp(dir=tmp)); out = tmp / "out"; out.mkdir()
    if raw is not None:
        (tmp / ".env").write_text(raw, encoding="utf-8")
    elif env_text is not None:
        (tmp / ".env").write_text(f"MISTRAL_API_KEY={env_text}\n", encoding="utf-8")
    return tmp / ".env", out


def log_lines(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()] if Path(p).is_file() else []


# ================================================================ tests
def main():
    tmp = Path(tempfile.mkdtemp(prefix="mistral_fake_"))

    # --- pins and constants
    check("allowlist in the script holds exactly mistral-5-nano", M.NANO_ALLOWLIST == ("mistral-5-nano",))
    check("URLs, max_tokens 500, prompt", M.MODELS_URL == "https://api.mistral.ai/v1/models"
          and M.CHAT_URL == "https://api.mistral.ai/v1/chat/completions" and M.MAX_TOKENS == 500 and M.PROMPT == "Reply with the word ready")
    check("Scrubber comes from pilot5 run_pilot.py (hash f4722ac7)", M.RUN_PILOT_SHA.startswith("f4722ac7") and issubclass(M.KeyScrub, M.rp.Scrubber))
    bad = tmp / "pin.txt"; bad.write_text("x", encoding="utf-8")
    try:
        M.check_pin(bad, "0" * 64); pin_ok = False
    except SystemExit as e:
        pin_ok = "hash" in str(e)
    check("check_pin refuses a file whose hash differs", pin_ok)

    # --- Scrubber
    s = M.KeyScrub([KEY])
    check("scrub: the full key", s.text(f"x {KEY} y") == "x [REMOVED] y")
    check("scrub: a 10-character piece", s.text(f"id={KEY[3:13]}") == "id=[REMOVED]")
    check("scrub: a 6-character piece", s.text(f"a {KEY[20:26]} b") == "a [REMOVED] b")
    check("scrub: a 5-character piece is kept (limit is 6)", s.text(f"a {KEY[20:25]} b") == f"a {KEY[20:25]} b")
    check("scrub: anything after 'Bearer '", s.text("Authorization: Bearer abc.DEF-123_x") == "Authorization: Bearer [REMOVED]")
    check("scrub: inside nested objects", s.obj({"a": [KEY, {"b": "k=" + KEY[:8]}]}) == {"a": ["[REMOVED]", {"b": "k=[REMOVED]"}]})
    check("scrub: the original OpenRouter pattern still works", s.text("sk-or-abcdefghijklmnop") == "[REMOVED]")
    check("scrub: plain text is left alone", s.text("[B] HTTP status: 200") == "[B] HTTP status: 200")

    # --- loader: same behaviour as the original flint loader (name changed only)
    check("flint_call.py unchanged (3eec2445)", M._sha(FLINT) == FLINT_SHA)
    tree = ast.parse(FLINT.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "load_openrouter_key")
    ns = {"os": os, "re": re, "Path": Path, "ROOT": tmp}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "flint_loader", "exec"), ns)
    same = True
    for i, body in enumerate([f"X={KEY}\nNAME={KEY}\n", f'NAME="{KEY}"\n', f"export NAME = '{KEY}'  \n", "NAME=\n", "OTHER=1\n",
                              f"NAME={KEY}\nNAME=second\n", f"  NAME={KEY}\r\n"]):
        po = tmp / f"or_{i}.env"; pm = tmp / f"mi_{i}.env"
        po.write_text(body.replace("NAME", "OPENROUTER_API_KEY"), encoding="utf-8")
        pm.write_text(body.replace("NAME", "MISTRAL_API_KEY"), encoding="utf-8")
        same &= ns["load_openrouter_key"](po)["OPENROUTER_API_KEY"] == M.load_mistral_key(pm)["MISTRAL_API_KEY"]
    check("load_mistral_key gives the same value as flint's loader on 7 fake files", same)
    check("load_mistral_key returns only MISTRAL_API_KEY", list(M.load_mistral_key(tmp / "mi_0.env")) == ["MISTRAL_API_KEY"])

    # --- check A
    for name, (text, envval, extra, want, want_code, want_val) in A_CASES.items():
        d = Path(tempfile.mkdtemp(dir=tmp)); env = d / ".env"; out = d / "out"; out.mkdir()
        if text is not None:
            env.write_bytes(text.encode("utf-8")) if "\r\n" in text else env.write_text(text, encoding="utf-8", newline="\n")
        for x in extra:
            (d / x).write_text("ignored", encoding="utf-8")
        if envval is not None:
            os.environ["MISTRAL_API_KEY"] = envval
        try:
            fake = FakeServer()
            code, lines = capture(M.run_a, env_file=env, out_dir=out)
            val = M.load_mistral_key(env)["MISTRAL_API_KEY"]
        finally:
            os.environ.pop("MISTRAL_API_KEY", None)
        ok = lines == want and code == want_code and val == want_val
        check(f"A {name}: lines, exit {want_code}, loaded value", ok)
        if not ok:
            print("   got", code, lines)
    d = Path(tempfile.mkdtemp(dir=tmp)); (d / "out").mkdir(); env = d / ".env"; env.write_text(f"MISTRAL_API_KEY={KEY}\n", encoding="utf-8")
    capture(M.run_a, env_file=env, out_dir=d / "out"); capture(M.run_a, env_file=env, out_dir=d / "out")
    recs = log_lines(d / "out" / "check_A_log.jsonl")
    check("A: can be rerun; log appends one record per run (2)", len(recs) == 2)
    check("A: log record fields only (no key, no length)",
          set(recs[0]) == {"t", "check", "env_file_present", "other_files", "found", "source", "format_problems"})

    # --- check B
    env, out = world(tmp)
    fake = FakeServer(("ok", 200, jb(B_LIST)))
    code, lines = capture(M.run_b, env_file=env, out_dir=out, opener=fake)
    check("B ok: lines exactly as expected, exit 0", lines == B_OK_LINES and code == 0)
    r = fake.requests[0] if fake.requests else {}
    check("B ok: one request, GET, models URL, no body, timeout 60",
          len(fake.requests) == 1 and r["method"] == "GET" and r["url"] == M.MODELS_URL and r["data"] is None and r["timeout"] == 60)
    check("B ok: the key is sent only in the Authorization header", r.get("headers", {}).get("Authorization") == f"Bearer {KEY}")
    check("B ok: large model names are not printed", not any("large" in l or "codestral" in l for l in lines))
    rec = log_lines(out / "check_B_log.jsonl")
    check("B ok: log has 1 record, outcome ok, nano names, no headers",
          len(rec) == 1 and rec[0]["outcome"] == "ok" and rec[0]["nano_names"] == ["Mistral-Nano-Lite", NANO]
          and "Authorization" not in json.dumps(rec) and "Bearer" not in json.dumps(rec))
    fake2 = FakeServer(("ok", 200, jb(B_LIST)))
    code, lines = capture(M.run_b, env_file=env, out_dir=out, opener=fake2)
    check("B rerun after success: REFUSED, exit 2, nothing sent, refusal logged",
          lines == [B_REFUSED, B_LOG] and code == 2 and not fake2.requests and log_lines(out / "check_B_log.jsonl")[-1]["outcome"] == "refused")

    env, out = world(tmp)
    fake = FakeServer(("http", 401, B_401_BODY))
    code, lines = capture(M.run_b, env_file=env, out_dir=out, opener=fake)
    check("B 401: status, scrubbed error (key and Bearer removed), STOP, exit 1", lines == B_401_LINES and code == 1)
    fake = FakeServer(("timeout",))
    code, lines = capture(M.run_b, env_file=env, out_dir=out, opener=fake)
    check("B rerun after 401 is allowed; timeout: no response, STOP, exit 1", lines == B_TIMEOUT_LINES and code == 1 and len(fake.requests) == 1)
    fake = FakeServer(("ok", 200, b"<html>not json</html>"))
    code, lines = capture(M.run_b, env_file=env, out_dir=out, opener=fake)
    check("B 200 but unreadable list: counts as failure, exit 1", lines == B_BADJSON_LINES and code == 1)
    fake = FakeServer(("ok", 200, jb({"data": [{"id": "mistral-small-latest"}, {"id": "codestral-latest"}]})))
    code, lines = capture(M.run_b, env_file=env, out_dir=out, opener=fake)
    check("B after 3 failures runs again; no nano name -> 'none', exit 0", lines == B_NONANO_LINES and code == 0)
    check("B log keeps every run (4 records: http_error, no_response, bad_json, ok)",
          [x["outcome"] for x in log_lines(out / "check_B_log.jsonl")] == ["http_error", "no_response", "bad_json", "ok"])

    env, out = world(tmp)
    fake = FakeServer(("http", 401, f"piece {KEY[3:13]} end".encode()))
    code, lines = capture(M.run_b, env_file=env, out_dir=out, opener=fake)
    check("B error with a 10-char key piece -> removed", "[B] error (scrubbed): piece [REMOVED] end" in lines)
    env, out = world(tmp)
    fake = FakeServer(("http", 500, b"a" * 1000))
    code, lines = capture(M.run_b, env_file=env, out_dir=out, opener=fake)
    check("B long error body cut to 300 characters", f"[B] error (scrubbed): {'a' * 300}" in lines)
    env, out = world(tmp, env_text=None, raw="OTHER=1\n")
    fake = FakeServer()
    code, lines = capture(M.run_b, env_file=env, out_dir=out, opener=fake)
    check("B no key: STOP, nothing sent, exit 1, logged no_key",
          lines == [B_NO_KEY, B_LOG] and code == 1 and not fake.requests and log_lines(out / "check_B_log.jsonl")[0]["outcome"] == "no_key")

    # --- check C
    env, out = world(tmp)
    fake = FakeServer(("ok", 200, jb(C_OK_RESP)))
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake)
    check("C with the script's own allowlist: another nano name (ministral-nano-2512) REFUSED, nothing sent, no log",
          lines == [C_NOT_IN.format(NANO)] and code == 2 and not fake.requests and not (out / "check_C_log.jsonl").exists())
    for bad in ("mistral-large-4", "mistral-5-0-nano", "mistral-small-latest"):
        code, lines = capture(M.run_c, bad, env_file=env, out_dir=out, opener=fake)
        check(f"C with the script's own allowlist: {bad} REFUSED, nothing sent",
              lines == [C_NOT_IN.format(bad)] and code == 2 and not fake.requests)
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake, allowlist=())
    check("C with an empty allowlist: REFUSED", lines == [C_EMPTY] and code == 2 and not fake.requests)
    code, lines = capture(M.run_c, "mistral-large-latest", env_file=env, out_dir=out, opener=fake, allowlist=(NANO,))
    check("C large model: REFUSED, nothing sent", lines == [C_NOT_IN.format("mistral-large-latest")] and code == 2 and not fake.requests)
    code, lines = capture(M.run_c, "other-nano-1", env_file=env, out_dir=out, opener=fake, allowlist=(NANO,))
    check("C a nano name not in the allowlist: REFUSED", lines == [C_NOT_IN.format("other-nano-1")] and code == 2 and not fake.requests)
    code, lines = capture(M.run_c, "mistral-small-latest", env_file=env, out_dir=out, opener=fake, allowlist=("mistral-small-latest",))
    check("C allowlist with a non-nano name: REFUSED", lines == [C_NON_NANO] and code == 2 and not fake.requests)
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake, allowlist=(NANO, "mistral-small-latest"))
    check("C allowlist mixing nano and non-nano: REFUSED even for the nano name", lines == [C_NON_NANO] and code == 2 and not fake.requests)
    check("C after all refusals: still no log file", not (out / "check_C_log.jsonl").exists())

    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake, allowlist=(NANO,))
    si = C_OK_LINES.index("SECONDS")
    sec_ok = len(lines) == len(C_OK_LINES) and re.fullmatch(r"\[C\] seconds: \d+\.\d\d", lines[si] if len(lines) > si else "")
    check("C ok: lines exactly as expected incl. finish_reason (seconds by pattern), exit 0",
          code == 0 and sec_ok and [l for i, l in enumerate(lines) if i != si] == [l for l in C_OK_LINES if l != "SECONDS"])
    r = fake.requests[0] if fake.requests else {}
    check("C ok: exactly one request, POST, chat URL, timeout 60", len(fake.requests) == 1 and r["method"] == "POST"
          and r["url"] == M.CHAT_URL and r["timeout"] == 60)
    check("C ok: body = nano model, the one prompt, max_tokens 500, NO temperature, NO reasoning_effort",
          json.loads(r["data"]) == C_BODY and "temperature" not in json.loads(r["data"]) and "reasoning_effort" not in json.loads(r["data"]))
    check("C ok: key only in the Authorization header", r["headers"].get("Authorization") == f"Bearer {KEY}"
          and KEY not in r["data"].decode())
    rec = log_lines(out / "check_C_log.jsonl")
    check("C ok: log = 'started' then 'result' (ok, status 200, tokens, reply, cost not in response)",
          [x["event"] for x in rec] == ["started", "result"] and rec[1]["outcome"] == "ok" and rec[1]["http_status"] == 200
          and rec[1]["usage"] == C_OK_RESP["usage"] and rec[1]["reply"] == "ready" and rec[1]["cost"] == "not in response")
    check("C ok: log has finish_reason 'stop' and reasoning_tokens 'not in response'",
          rec[1].get("finish_reason") == "stop" and rec[1].get("reasoning_tokens") == "not in response")
    check("C ok: log has no headers", "Authorization" not in json.dumps(rec) and "Bearer" not in json.dumps(rec))

    # --- the script's own allowlist: mistral-5-nano goes through (fake server), max_tokens 500
    env, out = world(tmp)
    real_resp = dict(C_OK_RESP, model="mistral-5-nano")
    fake = FakeServer(("ok", 200, jb(real_resp)))
    code, lines = capture(M.run_c, "mistral-5-nano", env_file=env, out_dir=out, opener=fake)
    body = json.loads(fake.requests[0]["data"]) if fake.requests else {}
    check("C with the script's own allowlist: mistral-5-nano sent once, model mistral-5-nano, max_tokens 500",
          code == 0 and len(fake.requests) == 1 and body.get("model") == "mistral-5-nano" and body.get("max_tokens") == 500
          and "[C] model: mistral-5-nano (in allowlist)" in lines and "[C] finish_reason: stop" in lines)
    # --- reasoning token count, in the two usual places; finish_reason missing or 'length'
    for label, usage_extra, want in (("usage.completion_tokens_details.reasoning_tokens", {"completion_tokens_details": {"reasoning_tokens": 123}}, 123),
                                     ("usage.reasoning_tokens", {"reasoning_tokens": 77}, 77)):
        env, out = world(tmp)
        resp = dict(C_OK_RESP, usage=dict(C_OK_RESP["usage"], **usage_extra))
        code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=FakeServer(("ok", 200, jb(resp))), allowlist=(NANO,))
        check(f"C reasoning tokens read from {label} -> logged {want}", code == 0 and log_lines(out / "check_C_log.jsonl")[1].get("reasoning_tokens") == want)
    env, out = world(tmp)
    resp = dict(C_OK_RESP, choices=[{"message": {"content": "ready"}}])
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=FakeServer(("ok", 200, jb(resp))), allowlist=(NANO,))
    check("C finish_reason missing -> 'not in response' on screen and in the log",
          "[C] finish_reason: not in response" in lines and log_lines(out / "check_C_log.jsonl")[1].get("finish_reason") == "not in response")
    env, out = world(tmp)
    resp = dict(C_OK_RESP, choices=[{"message": {"content": ""}, "finish_reason": "length"}])
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=FakeServer(("ok", 200, jb(resp))), allowlist=(NANO,))
    check("C finish_reason 'length' is printed and logged as given",
          "[C] finish_reason: length" in lines and log_lines(out / "check_C_log.jsonl")[1].get("finish_reason") == "length")
    fake2 = FakeServer(("ok", 200, jb(C_OK_RESP)))
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake2, allowlist=(NANO,))
    check("C second run: REFUSED, nothing sent, log unchanged (2 records)",
          lines == [C_TWICE] and code == 2 and not fake2.requests and len(log_lines(out / "check_C_log.jsonl")) == 2)

    for st in (429, 500):
        env, out = world(tmp)
        fake = FakeServer(("http", st, jb({"message": f"error for {KEY}"})), ("ok", 200, jb(C_OK_RESP)))
        code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake, allowlist=(NANO,))
        check(f"C {st}: one request only (no retry), scrubbed error, STOP, exit 1",
              len(fake.requests) == 1 and code == 1 and lines == [C_MODEL, C_REQ, f"[C] HTTP status: {st}",
              '[C] error (scrubbed): {"message": "error for [REMOVED]"}', C_STOP, C_LOG])
        fake2 = FakeServer(("ok", 200, jb(C_OK_RESP)))
        code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake2, allowlist=(NANO,))
        recs = log_lines(out / "check_C_log.jsonl")
        check(f"C after {st} with no tokens and no reply: rerun ALLOWED (rule changed 2026-12-21), note on screen and in the log",
              code == 0 and len(fake2.requests) == 1 and lines[0] == C_RERUN and lines[1] == C_MODEL
              and [x["event"] for x in recs] == ["started", "result", "rerun_allowed", "started", "result"]
              and "rejected before the model answered" in recs[2].get("note", ""))
        fake3 = FakeServer(("ok", 200, jb(C_OK_RESP)))
        code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake3, allowlist=(NANO,))
        check(f"C after {st} then a run WITH a reply: REFUSED", lines == [C_TWICE] and code == 2 and not fake3.requests)
    env, out = world(tmp)
    fake = FakeServer(("timeout",))
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake, allowlist=(NANO,))
    check("C timeout: no response, STOP, one request", code == 1 and len(fake.requests) == 1
          and lines == [C_MODEL, C_REQ, "[C] HTTP status: none (no response)", "[C] error (scrubbed): TimeoutError: timed out", C_STOP, C_LOG])
    fake2 = FakeServer(("ok", 200, jb(C_OK_RESP)))
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake2, allowlist=(NANO,))
    check("C after a timeout (no HTTP status, model may have run): rerun REFUSED", lines == [C_TWICE] and code == 2 and not fake2.requests)
    env, out = world(tmp)
    fake = FakeServer(("ok", 200, b"not json"))
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake, allowlist=(NANO,))
    check("C 200 but unreadable reply: STOP, exit 1", code == 1 and "[C] error (scrubbed): reply is not readable" in lines and C_STOP in lines)
    fake2 = FakeServer(("ok", 200, jb(C_OK_RESP)))
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake2, allowlist=(NANO,))
    check("C after a 200 with an unreadable reply: rerun REFUSED", lines == [C_TWICE] and code == 2 and not fake2.requests)

    # --- rerun rule on hand-made logs (shape of the real 400 record)
    REJ = [{"event": "started", "check": "C", "model": "mistral-5-nano", "max_tokens": 500},
           {"event": "result", "check": "C", "outcome": "http_error", "http_status": 400, "error": "temperature ...", "seconds": 0.5}]
    def guard_case(name, recs, allowed):
        env, out = world(tmp)
        with open(out / "check_C_log.jsonl", "w", encoding="utf-8") as fh:
            for x in recs:
                fh.write(json.dumps(x) + "\n")
        before = (out / "check_C_log.jsonl").read_bytes()
        fake = FakeServer(("ok", 200, jb(C_OK_RESP)))
        code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake, allowlist=(NANO,))
        if allowed:
            ok = code == 0 and len(fake.requests) == 1 and lines[0] == C_RERUN
            ok = ok and (out / "check_C_log.jsonl").read_bytes().startswith(before)        # old records kept, only appended
        else:
            ok = code == 2 and not fake.requests and lines == [C_TWICE] and (out / "check_C_log.jsonl").read_bytes() == before
        check(f"C rerun rule: {name} -> {'ALLOWED' if allowed else 'REFUSED'}", ok)
    guard_case("one run rejected with 400, no tokens, no reply (like the real log)", REJ, True)
    guard_case("two runs rejected (400, 429)", REJ + [dict(REJ[0]), dict(REJ[1], http_status=429)], True)
    guard_case("earlier rerun note + rejected runs", REJ + [{"event": "rerun_allowed", "note": "x"}] + REJ, True)
    guard_case("a 500 WITH token counts", [REJ[0], dict(REJ[1], http_status=500, usage={"prompt_tokens": 9, "completion_tokens": 3})], False)
    guard_case("a 400 WITH a reply", [REJ[0], dict(REJ[1], reply="ready")], False)
    guard_case("a 400 with reasoning tokens", [REJ[0], dict(REJ[1], reasoning_tokens=40)], False)
    guard_case("an ok run", [REJ[0], {"event": "result", "outcome": "ok", "http_status": 200, "usage": {"prompt_tokens": 9}, "reply": "ready"}], False)
    guard_case("a 399 status", [REJ[0], dict(REJ[1], http_status=399)], False)
    guard_case("no response (status none)", [REJ[0], dict(REJ[1], outcome="no_response", http_status=None)], False)
    guard_case("'started' with no result (crash mid-call)", [REJ[0]], False)
    guard_case("rejected run, then a run with a reply", REJ + [REJ[0], {"event": "result", "outcome": "ok", "http_status": 200, "reply": "ready"}], False)
    guard_case("an unknown record type", REJ + [{"event": "something"}], False)
    real_log = HERE / "check_C_log.jsonl"
    if real_log.is_file():
        h0 = M._sha(real_log)
        recs = [json.loads(l) for l in real_log.read_text(encoding="utf-8").splitlines() if l.strip()]
        check("the REAL check_C_log.jsonl (read only) would allow one rerun, and is not changed",
              M.c_rerun_allowed(recs) is True and M._sha(real_log) == h0)
    env, out = world(tmp)
    resp = dict(C_OK_RESP, usage=dict(C_OK_RESP["usage"], cost=0.00001))
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=FakeServer(("ok", 200, jb(resp))), allowlist=(NANO,))
    check("C cost given in usage -> printed as given (1e-05)", "[C] cost: 1e-05" in lines and code == 0)
    env, out = world(tmp)
    resp = dict(C_OK_RESP, model=NANO + "-v2")
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=FakeServer(("ok", 200, jb(resp))), allowlist=(NANO,))
    check("C model returned differs -> note line after it",
          f"[C] model returned: {NANO}-v2" in lines and lines[lines.index(f"[C] model returned: {NANO}-v2") + 1]
          == "[C] note: model returned differs from the one requested")
    env, out = world(tmp)
    resp = dict(C_OK_RESP, choices=[{"message": {"content": f"echo {KEY}"}}])
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=FakeServer(("ok", 200, jb(resp))), allowlist=(NANO,))
    check("C reply containing the key -> scrubbed", "[C] reply: echo [REMOVED]" in lines)
    env, out = world(tmp, env_text=None, raw="OTHER=1\n")
    fake = FakeServer()
    code, lines = capture(M.run_c, NANO, env_file=env, out_dir=out, opener=fake, allowlist=(NANO,))
    check("C no key: STOP, nothing sent, no log (a real run stays possible)",
          lines == [C_NO_KEY] and code == 1 and not fake.requests and not (out / "check_C_log.jsonl").exists())

    # --- command line
    env, out = world(tmp)
    code, lines = capture(M.main, ["--check", "A", "--model", NANO], env_file=env, out_dir=out)
    check("CLI: --model with check A -> REFUSED", code == 2 and lines == ["REFUSED: --model is only for check C"])
    code, lines = capture(M.main, ["--check", "C"], env_file=env, out_dir=out, opener=FakeServer())
    check("CLI: check C without --model -> REFUSED", code == 2 and lines == ["REFUSED: --model is required for check C"])
    code, lines = capture(M.main, ["--check", "A"], env_file=env, out_dir=out)
    check("CLI: check A runs", code == 0 and lines[-1] == A_LOG)
    code, lines = capture(M.main, ["--check", "C", "--model", NANO], env_file=env, out_dir=out, opener=FakeServer())
    check("CLI: check C uses the script's allowlist -> other name REFUSED", code == 2 and lines == [C_NOT_IN.format(NANO)])
    cp = subprocess.run([sys.executable, "-I", str(HERE / "mistral_check.py"), "--help"], capture_output=True, text=True, cwd=HERE)
    check("python -I mistral_check.py --help works (reads no key)", cp.returncode == 0 and "--check" in cp.stdout)

    # --- nothing secret anywhere
    check("every screen line in every test has one of the fixed formats",
          all(any(p.match(l) for p in FIXED) for l in ALL_LINES))
    check("no screen line holds the fake key or any 6-character piece of it",
          not any(p in l for l in ALL_LINES for p in PIECES6))
    check("the key length (32) is never printed", not any(re.search(r"\b32\b", l) for l in ALL_LINES))
    leaked = [str(p) for p in tmp.rglob("*") if p.is_file() and not p.name.endswith(".env")
              and any(x in p.read_bytes().decode("utf-8", "replace") for x in PIECES6)]
    check("no log or output file holds the key or any 6-character piece of it", not leaked)
    if leaked:
        print("   leaked in", leaked)
    check("the real urlopen was never used, no socket opened", not REAL_URLOPEN_CALLS)
    src = (HERE / "mistral_check.py").read_text(encoding="utf-8")
    check("source: only one print() (inside say), the key file path named exactly once, environment never written",
          src.count("print(") == 1 and src.count('ROOT / ".env"') == 1 and "os.environ[" not in src and "putenv" not in src)
    check("no __pycache__ in mistral_check_2026-12-21 or pilot5_english_free",
          not any(HERE.rglob("__pycache__")) and not (ROOT / "pilot5_english_free" / "__pycache__").exists())

    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed", flush=True)
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
