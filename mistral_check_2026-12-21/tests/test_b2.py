"""Tests for check B2 (full list of model names) in mistral_check.py. FAKE keys, FAKE .env, FAKE server only.
Real sockets are blocked and urllib's real urlopen is a tripwire (both done by importing test_mistral_check).
Expected answers written BEFORE the B2 code existed.

Run from mistral_check_2026-12-21/:  python -I tests/test_b2.py

B2 rules (user, 2026-12-21): one GET to /v1/models; print ONLY the HTTP status, the model count and ALL model
names (the "id" of each entry = the name used to call the model), one per line, sorted. No other field. Scrubber on.
Log: count + names only, append only. Refuses a rerun after a success; a failure may be rerun. Never touches the
allowlist, never calls a model. Names are made safe for one line: control characters (line breaks, tabs, ...)
become '?', non-ASCII characters become \\x.. / \\u.. escapes, and a name is cut to 120 characters.
"""
import json, re, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_mistral_check as T            # noqa: E402  (blocks sockets + urlopen, imports mistral_check as T.M)

M = T.M
KEY, PIECES6 = T.KEY, T.PIECES6
RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, flush=True)


# ================================================================ EXPECTED ANSWERS (written first)
REQ = "[B2] request: GET https://api.mistral.ai/v1/models (no body)"
LOG = "[B2] logged to check_B2_log.jsonl"
STOP = "[B2] STOP: check B2 failed; a rerun is allowed"
REFUSED = "[B2] REFUSED: check B2 already succeeded (see check_B2_log.jsonl); not sent again"
NO_KEY = "[B2] STOP: MISTRAL_API_KEY not found; nothing sent"
MARK = "DONOTPRINT"                                     # put in every other field of the fake list
NAMES51 = [f"model-{i:02d}" for i in range(51, 0, -1)]  # given in reverse order
LINES51 = [REQ, "[B2] HTTP status: 200", "[B2] models in list: 51"] + [f"[B2] name: model-{i:02d}" for i in range(1, 52)] + [LOG]
LINES0 = [REQ, "[B2] HTTP status: 200", "[B2] models in list: 0", "[B2] names: none", LOG]
LINES401 = [REQ, "[B2] HTTP status: 401", '[B2] error (scrubbed): {"message": "bad key [REMOVED]"}', STOP, LOG]
LINES_TIMEOUT = [REQ, "[B2] HTTP status: none (no response)", "[B2] error (scrubbed): TimeoutError: timed out", STOP, LOG]
LINES_BAD = [REQ, "[B2] HTTP status: 200", "[B2] error (scrubbed): reply is not a readable model list", STOP, LOG]
ODD_IN = ["a\nb[B2] HTTP status: 999", "tab\there", "\u00fcn\u00efcode-model", "bell\x07x", "L" * 300, "dup", "dup"]
ODD_SAFE = sorted(["a?b[B2] HTTP status: 999", "tab?here", "\\xfcn\\xefcode-model", "bell?x", "L" * 120, "dup", "dup"])
LINES_ODD = [REQ, "[B2] HTTP status: 200", "[B2] models in list: 7"] + [f"[B2] name: {n}" for n in ODD_SAFE] + [LOG]
PIECE_NAME = "x-" + KEY[5:15]
LINES_PIECE = [REQ, "[B2] HTTP status: 200", "[B2] models in list: 2", "[B2] name: plain-model", "[B2] name: x-[REMOVED]", LOG]
LOG_KEYS = {"t", "check", "url", "outcome", "http_status", "n_models", "names", "seconds"}
FIXED_B2 = [re.compile(p) for p in (
    r"^\[B2\] request: GET https://api\.mistral\.ai/v1/models \(no body\)$", r"^\[B2\] HTTP status: (\d{3}|none \(no response\))$",
    r"^\[B2\] models in list: \d+$", r"^\[B2\] name: [ -~]+$", r"^\[B2\] names: none$", r"^\[B2\] error \(scrubbed\): .*$",
    r"^\[B2\] (STOP|REFUSED): .+$", r"^\[B2\] logged to check_B2_log\.jsonl$", r"^REFUSED: .+$")]


def full_list(ids):
    return T.jb({"object": "list", "data": [{"id": i, "object": "model", "created": 1, "owned_by": MARK, "name": MARK,
                                             "description": MARK, "aliases": [MARK], "capabilities": {"x": MARK}} for i in ids]})


def lines_ok(code, lines, want_lines, want_code):
    ok = code == want_code and lines == want_lines
    if not ok:
        print("   got", code, lines[:8], "..." if len(lines) > 8 else "")
    return ok


# ================================================================ tests
def main():
    tmp = Path(tempfile.mkdtemp(prefix="mistral_b2_fake_"))
    B2 = []                                                   # every B2 screen line

    def cap(*a, **k):
        code, lines = T.capture(*a, **k); B2.extend(lines); return code, lines

    check("B2 log name is check_B2_log.jsonl (separate from check B)", M.LOG_B2 == "check_B2_log.jsonl" and M.LOG_B2 != M.LOG_B)

    # --- 51 names
    env, out = T.world(tmp)
    fake = T.FakeServer(("ok", 200, full_list(NAMES51)))
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=fake)
    check("51 names: status, count, all 51 names sorted one per line, exit 0", lines_ok(code, lines, LINES51, 0))
    r = fake.requests[0] if fake.requests else {}
    check("51 names: exactly one request, GET, models URL, no body, timeout 60",
          len(fake.requests) == 1 and r["method"] == "GET" and r["url"] == M.MODELS_URL and r["data"] is None and r["timeout"] == 60)
    check("no other field of the list is printed", not any(MARK in l for l in lines))
    rec = T.log_lines(out / "check_B2_log.jsonl")
    check("log: one record, only count + names (+ run facts), names sorted, no other field, no headers",
          len(rec) == 1 and set(rec[0]) == LOG_KEYS and rec[0]["outcome"] == "ok" and rec[0]["n_models"] == 51
          and rec[0]["names"] == sorted(NAMES51) and MARK not in json.dumps(rec) and "Bearer" not in json.dumps(rec))
    fake2 = T.FakeServer(("ok", 200, full_list(NAMES51)))
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=fake2)
    check("rerun after success: REFUSED, exit 2, nothing sent, refusal logged",
          lines_ok(code, lines, [REFUSED, LOG], 2) and not fake2.requests and T.log_lines(out / "check_B2_log.jsonl")[-1]["outcome"] == "refused")

    # --- zero names
    env, out = T.world(tmp)
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list([]))))
    check("zero names: count 0, 'names: none', exit 0", lines_ok(code, lines, LINES0, 0))

    # --- 401, then timeout, then bad list, then success (failures may be rerun)
    env, out = T.world(tmp)
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=T.FakeServer(("http", 401, T.jb({"message": f"bad key {KEY}"}))))
    check("401: status, scrubbed error, STOP, exit 1", lines_ok(code, lines, LINES401, 1))
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=T.FakeServer(("timeout",)))
    check("rerun after 401 allowed; timeout: no response, STOP, exit 1", lines_ok(code, lines, LINES_TIMEOUT, 1))
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, T.jb({"data": [{"id": 5}]}))))
    check("200 with a non-text name: unreadable list, STOP, exit 1", lines_ok(code, lines, LINES_BAD, 1))
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list(["only-one"]))))
    check("after 3 failures a run is still allowed and succeeds",
          code == 0 and "[B2] name: only-one" in lines
          and [x["outcome"] for x in T.log_lines(out / "check_B2_log.jsonl")] == ["http_error", "no_response", "bad_json", "ok"])

    # --- odd characters
    env, out = T.world(tmp)
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list(ODD_IN))))
    check("odd names: line breaks/tabs/bell -> '?', non-ASCII escaped, cut to 120, duplicates kept, sorted", lines_ok(code, lines, LINES_ODD, 0))
    check("odd names: no printed line can pose as another line (each name stays on one '[B2] name:' line)",
          sum(l.startswith("[B2] HTTP status:") for l in lines) == 1 and len(lines) == len(LINES_ODD))
    check("odd names: log holds the same safe names", T.log_lines(out / "check_B2_log.jsonl")[0]["names"] == ODD_SAFE)

    # --- a name that looks like a key piece
    env, out = T.world(tmp)
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list([PIECE_NAME, "plain-model"]))))
    check("a name holding a 10-char key piece is scrubbed on screen", lines_ok(code, lines, LINES_PIECE, 0))
    check("... and in the log", T.log_lines(out / "check_B2_log.jsonl")[0]["names"] == ["plain-model", "x-[REMOVED]"])

    # --- no key
    env, out = T.world(tmp, env_text=None, raw="OTHER=1\n")
    fake = T.FakeServer()
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=fake)
    check("no key: STOP, nothing sent, exit 1", lines_ok(code, lines, [NO_KEY, LOG], 1) and not fake.requests)

    # --- separate from B; allowlist; no model call
    env, out = T.world(tmp)
    (out / "check_B_log.jsonl").write_text(json.dumps({"outcome": "ok"}) + "\n", encoding="utf-8")
    fake = T.FakeServer(("ok", 200, full_list(["m1"])))
    code, lines = cap(M.run_b2, env_file=env, out_dir=out, opener=fake)
    check("a successful check B does not block B2", code == 0 and len(fake.requests) == 1)
    check("B2 does not write to check B's log", T.log_lines(out / "check_B_log.jsonl") == [{"outcome": "ok"}])
    check("allowlist unchanged after all B2 runs (exactly mistral-5-nano)", M.NANO_ALLOWLIST == ("mistral-5-nano",))

    # --- command line
    env, out = T.world(tmp)
    fake = T.FakeServer(("ok", 200, full_list(["m1", "m0"])))
    code, lines = cap(M.main, ["--check", "B2"], env_file=env, out_dir=out, opener=fake)
    check("CLI --check B2 runs B2", code == 0 and lines[-3:] == ["[B2] name: m0", "[B2] name: m1", LOG])
    code, lines = cap(M.main, ["--check", "B2", "--model", "x"], env_file=env, out_dir=out, opener=T.FakeServer())
    check("CLI --model with B2 -> REFUSED", code == 2 and lines == ["REFUSED: --model is only for check C"])

    # --- nothing secret, only fixed formats, only the models URL ever requested
    check("every B2 screen line has one of the fixed B2 formats", all(any(p.match(l) for p in FIXED_B2) for l in B2))
    check("no B2 screen line holds the fake key or any 6-character piece of it", not any(p in l for l in B2 for p in PIECES6))
    leaked = [str(p) for p in tmp.rglob("*") if p.is_file() and not p.name.endswith(".env")
              and any(x in p.read_bytes().decode("utf-8", "replace") for x in PIECES6)]
    check("no B2 log or file holds the key or any 6-character piece of it", not leaked)
    check("the real urlopen was never used", not T.REAL_URLOPEN_CALLS)
    src = (T.HERE / "mistral_check.py").read_text(encoding="utf-8")
    check("source: still one print(), key file path named once, no chat URL inside run_b2",
          src.count("print(") == 1 and src.count('ROOT / ".env"') == 1
          and "CHAT_URL" not in src[src.find("def run_b2"):src.find("\ndef ", src.find("def run_b2") + 1)])

    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed", flush=True)
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
