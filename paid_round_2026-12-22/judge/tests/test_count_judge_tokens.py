"""Offline tests of count_judge_tokens.py on made-up logs in a temporary folder. The real calls.jsonl is never opened."""
import contextlib, hashlib, importlib.util, io, json, os, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).resolve().parent.parent / "count_judge_tokens.py"
spec = importlib.util.spec_from_file_location("cjt", SCRIPT)
cjt = importlib.util.module_from_spec(spec); spec.loader.exec_module(cjt)
SECRET, CODE = "FAKE-ANSWER-NEVER-PRINT", "FAKECODE"
opened, bad_events, watching = [], [], [False]


def hook(event, args):
    if watching[0]:
        if event == "open":
            opened.append((str(args[0]), args[1]))
        elif event.startswith(("socket.", "subprocess.", "urllib.", "os.remove", "os.rename", "os.mkdir")):
            bad_events.append(event)


sys.addaudithook(hook)
results = []


def ok(name, cond):
    results.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)


def rec(k, status="ok", i=None, o=None, t=None, **kw):
    return {"model": "m", "code": f"{CODE}{k}", "status": status, "tokens_in": i, "tokens_out": o, "tokens_reasoning": t,
            "finish_reason": "stop", "reply": SECRET, "user_message": SECRET, "raw_response": {"x": SECRET}, **kw}


def empty(i, o):
    return {"kind": "empty", "body": {"usage": {"prompt_tokens": i, "completion_tokens": o}, "x": SECRET}}


tmp = Path(tempfile.mkdtemp(prefix="cjt_"))
n_file = 0


def run(content):
    """Runs main() in this process on a made-up log; returns (exit code, screen)."""
    global n_file
    n_file += 1
    p = tmp / f"log{n_file}.jsonl"
    p.write_bytes(content if isinstance(content, bytes) else
                  "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in content).encode("utf-8"))
    before, out, err = p.read_bytes(), io.StringIO(), io.StringIO()
    watching[0] = True
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cjt.main([str(p)])
    watching[0] = False
    ok(f"  log {n_file}: file unchanged, nothing on stderr", p.read_bytes() == before and err.getvalue() == "")
    screens.append(out.getvalue())
    return rc, out.getvalue()


screens = []
http429 = {"kind": "http_error", "http_status": 429, "body": SECRET}
GOOD = [rec(1, i=1000, o=500, t=400),
        rec(2, i=2000, o=700, t=None),                                              # thinking missing
        rec(3, "failed", failed_attempts=[http429, empty(900, 50)]),                # failed first, answered in the retry round
        rec(3, i=3000, o=900, t=600, round="retry1"),
        rec(4, "invalid_json", i=4000, o=100, t=0, finish_reason="length", failed_attempts=[empty(800, None)]),
        rec(5, "failed", failed_attempts=[http429, http429]),
        rec(6, "provider_mismatch", i=99999, o=99999, t=1),
        rec(7, i=None, o=300, t=100, reply=SECRET + "\u2028\u0085 line signs inside an answer")]
rc, text = run(GOOD)
print("\n--- screen for the made-up log ---\n" + text + "--- end ---\n")
row = {ln[:24].strip(): ln[24:].split() for ln in text.splitlines() if len(ln) > 24}
ok("exit 0", rc == 0)
# expected figures worked out by hand
ok("input", row["input"] == ["4", "1", "2500.0", "2500.0", "4000", "4000", "10000"])
ok("output (all)", row["output (all)"] == ["5", "0", "500.0", "500.0", "900", "900", "2500"])
ok("thinking", row["of which thinking"] == ["4", "1", "275.0", "250.0", "600", "600", "1100"])
ok("output without thinking", row["output without thinking"] == ["4", "1", "175.0", "150.0", "300", "300", "700"])
ok("records line", "records 8: ok 4, invalid JSON 1, failed 2, wrong provider 1" in text)
ok("replies line (retried reply counted once)", "replies 7: answered 5, without a usable answer 2" in text)
ok("stopped at the limit", "output limit: 1" in text)
ok("empty attempts apart", "(not in the table): 2, input tokens 1700, output tokens 50, without full token numbers 1" in text)

rc, text = run([rec(k, i=k, o=k * 10, t=0) for k in range(1, 21)])
ok("90th percentile of 1..20 is 18, median 10.5", rc == 0 and text.split("input")[1].split()[2:6] == ["10.5", "10.5", "18", "20"])
rc, text = run(b"")
ok("empty log: no crash", rc == 0 and "answered 0" in text)
rc, text = run([rec(1, "failed", failed_attempts=[http429])])
ok("only failures: dashes, not zeros", rc == 0 and text.count("-") >= 20)

good1 = json.dumps(rec(1, i=1, o=1, t=0)).encode() + b"\n"
for name, content, want in [
        ("broken JSON", good1 + b'{"code": "' + CODE.encode() + b'2", "reply": "' + SECRET.encode(), "JSONDecodeError line 2"),
        ("broken UTF-8", good1 + good1.replace(b"FAKE-", b"\xff\xfe"), "UnicodeDecodeError line 2"),
        ("line is not a record", good1 + b'["' + SECRET.encode() + b'"]\n', "AttributeError line 2"),
        ("same reply answered twice", [rec(1, i=1, o=1, t=0), rec(2, i=1, o=1, t=0), rec(1, i=1, o=1, t=0)], "DuplicateReply line 3"),
        ("thinking above output", [rec(1, i=1, o=5, t=6)], "ThinkingAboveOutput line 1"),
        ("token number is text", [rec(1, i=SECRET, o=5, t=0)], "BadTokenNumber line 1"),
        ("token number negative", [rec(1, i=-1, o=5, t=0)], "BadTokenNumber line 1"),
        ("token number true/false", [rec(1, i=True, o=5, t=0)], "BadTokenNumber line 1"),
        ("unknown status", [rec(1, SECRET)], "UnknownStatus line 1"),
        ("no code", [{**rec(1), "code": None}], "MissingCode line 1")]:
    rc, text = run(content)
    ok(f"{name}: only '{want}'", rc == 1 and text == f"ERROR {want}\n")

real_read, calls = Path.read_bytes, []
def changing(self):
    calls.append(1)
    return real_read(self) + (b" " if len(calls) == 2 else b"")
p = tmp / "changing.jsonl"; p.write_bytes(good1)
Path.read_bytes = changing
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = cjt.main([str(p)])
Path.read_bytes = real_read
screens.append(buf.getvalue())
ok("log changed while reading", rc == 1 and buf.getvalue() == "ERROR LogChanged line 0\n")


def cli(*args):
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT), *args], capture_output=True, text=True, encoding="utf-8")
    screens.append(r.stdout + r.stderr)
    return r.returncode, r.stdout, r.stderr


ok("command line: missing file", cli(str(tmp / (SECRET + ".jsonl"))) == (1, "ERROR FileNotFoundError line 0\n", ""))
ok("command line: no path", cli() == (1, "ERROR NeedsOnePath line 0\n", ""))
ok("command line: two paths", cli("a", "b") == (1, "ERROR NeedsOnePath line 0\n", ""))
rc, out, err = cli(str(tmp / "log1.jsonl"))
ok("command line gives the same screen as in-process", rc == 0 and err == "" and out == screens[0])

ok("no answer text and no code on any screen", not any(SECRET in s or CODE in s for s in screens))
ok("only the made-up logs were opened, for reading only", opened and all(Path(f).parent == tmp and m in ("r", "rb") for f, m in opened))
ok("no network, no program started, no file changed", not bad_events)
src = SCRIPT.read_text(encoding="utf-8").split('"""', 2)[2]
ok("code has no .env, key, environment or network use", not any(w in src for w in (".env", "environ", "urllib", "socket", "http", "API_KEY")))

for f in tmp.iterdir():
    f.unlink()
tmp.rmdir()
print(f"\n{sum(results)}/{len(results)} passed | script sha256 {hashlib.sha256(SCRIPT.read_bytes()).hexdigest()}")
sys.exit(0 if all(results) else 1)
