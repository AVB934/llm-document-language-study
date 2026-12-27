"""Tests for check B3 (nano names + what changed since B2) in mistral_check.py. FAKE keys, FAKE .env, FAKE server.
Real sockets are blocked and urllib's real urlopen is a tripwire (both done by importing test_mistral_check).
Expected answers written BEFORE the B3 code existed.

Run from mistral_check_2026-12-21/:  python -I tests/test_b3.py

B3 rules (user, 2026-12-21): one GET to /v1/models (like B2). Print ONLY: HTTP status, model count, every name
containing "nano" (sorted, one per line), the count of names NOT in the B2 log and those new names (sorted, one per
line). If there is no successful B2 record: say so, no comparison. Own log check_B3_log.jsonl (append only); refused
after a success, a failure may be rerun. B2's guard and log untouched; allowlist untouched; no model call.
Names: same safe-name handling as B2 (scrubbed, control characters -> '?', non-ASCII escaped, cut to 120).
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
REQ = "[B3] request: GET https://api.mistral.ai/v1/models (no body)"
LOG = "[B3] logged to check_B3_log.jsonl"
STOP = "[B3] STOP: check B3 failed; a rerun is allowed"
REFUSED = "[B3] REFUSED: check B3 already succeeded (see check_B3_log.jsonl); not sent again"
NO_KEY = "[B3] STOP: MISTRAL_API_KEY not found; nothing sent"
NO_B2 = "[B3] B2 log: not found (no successful B2 run); no comparison"
MARK = "DONOTPRINT"
B2_NAMES = ["m1", "m2"]
LIST_NANO = ["m2", "m1", "mistral-5-nano", "mistral-5-0-nano", "m3"]
LINES_NANO = [REQ, "[B3] HTTP status: 200", "[B3] models in list: 5",
              "[B3] nano name: mistral-5-0-nano", "[B3] nano name: mistral-5-nano",
              "[B3] names not in the B2 log: 3",
              "[B3] new name: m3", "[B3] new name: mistral-5-0-nano", "[B3] new name: mistral-5-nano", LOG]
LINES_NO_NANO = [REQ, "[B3] HTTP status: 200", "[B3] models in list: 2", "[B3] nano names: none",
                 "[B3] names not in the B2 log: 0", LOG]
LINES_NO_B2 = [REQ, "[B3] HTTP status: 200", "[B3] models in list: 5",
               "[B3] nano name: mistral-5-0-nano", "[B3] nano name: mistral-5-nano", NO_B2, LOG]
LINES401 = [REQ, "[B3] HTTP status: 401", '[B3] error (scrubbed): {"message": "bad key [REMOVED]"}', STOP, LOG]
LINES_TIMEOUT = [REQ, "[B3] HTTP status: none (no response)", "[B3] error (scrubbed): TimeoutError: timed out", STOP, LOG]
LINES_BAD = [REQ, "[B3] HTTP status: 200", "[B3] error (scrubbed): reply is not a readable model list", STOP, LOG]
ODD_IN = ["nano\nx[B3] HTTP status: 999", "\u00fcnano", "N" * 200 + "nano", "Nano-Big", "plain"]
ODD_NANO_SAFE = sorted(["nano?x[B3] HTTP status: 999", "\\xfcnano", "Nano-Big"])   # the 204-char name is cut to 120 -> no 'nano' left
ODD_ALL_SAFE = sorted(["nano?x[B3] HTTP status: 999", "\\xfcnano", "N" * 120, "Nano-Big", "plain"])
LINES_ODD = ([REQ, "[B3] HTTP status: 200", "[B3] models in list: 5"] + [f"[B3] nano name: {n}" for n in ODD_NANO_SAFE]
             + ["[B3] names not in the B2 log: 4"] + [f"[B3] new name: {n}" for n in ODD_ALL_SAFE if n != "plain"] + [LOG])
PIECE = "nano-" + KEY[5:15]
LINES_PIECE = [REQ, "[B3] HTTP status: 200", "[B3] models in list: 2", "[B3] nano name: nano-[REMOVED]",
               "[B3] names not in the B2 log: 1", "[B3] new name: nano-[REMOVED]", LOG]
LOG_KEYS = {"t", "check", "url", "outcome", "http_status", "n_models", "nano_names", "b2_log_found", "n_new", "new_names", "seconds"}
FIXED_B3 = [re.compile(p) for p in (
    r"^\[B3\] request: GET https://api\.mistral\.ai/v1/models \(no body\)$", r"^\[B3\] HTTP status: (\d{3}|none \(no response\))$",
    r"^\[B3\] models in list: \d+$", r"^\[B3\] nano name: [ -~]+$", r"^\[B3\] nano names: none$",
    r"^\[B3\] names not in the B2 log: \d+$", r"^\[B3\] new name: [ -~]+$",
    r"^\[B3\] B2 log: not found \(no successful B2 run\); no comparison$", r"^\[B3\] error \(scrubbed\): .*$",
    r"^\[B3\] (STOP|REFUSED): .+$", r"^\[B3\] logged to check_B3_log\.jsonl$", r"^REFUSED: .+$")]


def full_list(ids):
    return T.jb({"object": "list", "data": [{"id": i, "object": "model", "owned_by": MARK, "name": MARK,
                                             "description": MARK, "aliases": [MARK]} for i in ids]})


def b2_log(out, names, outcome="ok"):
    p = out / "check_B2_log.jsonl"
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"check": "B2", "outcome": outcome, "n_models": len(names), "names": names}) + "\n")
    return p


def lines_ok(code, lines, want_lines, want_code):
    ok = code == want_code and lines == want_lines
    if not ok:
        print("   got", code, lines)
    return ok


# ================================================================ tests
def main():
    tmp = Path(tempfile.mkdtemp(prefix="mistral_b3_fake_"))
    B3 = []

    def cap(*a, **k):
        code, lines = T.capture(*a, **k); B3.extend(lines); return code, lines

    check("B3 log is check_B3_log.jsonl (separate from B and B2)", M.LOG_B3 == "check_B3_log.jsonl" and M.LOG_B3 not in (M.LOG_B, M.LOG_B2))

    # --- nano present, compared with a B2 log
    env, out = T.world(tmp)
    b2 = b2_log(out, B2_NAMES); b2_before = b2.read_bytes()
    fake = T.FakeServer(("ok", 200, full_list(LIST_NANO)))
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=fake)
    check("nano present: status, count, nano names, new-name count and names (sorted), exit 0", lines_ok(code, lines, LINES_NANO, 0))
    r = fake.requests[0] if fake.requests else {}
    check("exactly one request: GET, models URL, no body, timeout 60",
          len(fake.requests) == 1 and r["method"] == "GET" and r["url"] == M.MODELS_URL and r["data"] is None and r["timeout"] == 60)
    check("no other field printed", not any(MARK in l for l in lines))
    rec = T.log_lines(out / "check_B3_log.jsonl")
    check("log: one record with only the agreed fields",
          len(rec) == 1 and set(rec[0]) == LOG_KEYS and rec[0]["outcome"] == "ok" and rec[0]["n_models"] == 5
          and rec[0]["nano_names"] == ["mistral-5-0-nano", "mistral-5-nano"] and rec[0]["b2_log_found"] is True
          and rec[0]["n_new"] == 3 and rec[0]["new_names"] == ["m3", "mistral-5-0-nano", "mistral-5-nano"]
          and MARK not in json.dumps(rec) and "Bearer" not in json.dumps(rec))
    check("B2 log left byte-identical", b2.read_bytes() == b2_before)
    fake2 = T.FakeServer(("ok", 200, full_list(LIST_NANO)))
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=fake2)
    check("rerun after success: REFUSED, exit 2, nothing sent, refusal logged",
          lines_ok(code, lines, [REFUSED, LOG], 2) and not fake2.requests and T.log_lines(out / "check_B3_log.jsonl")[-1]["outcome"] == "refused")

    # --- nano absent, nothing new
    env, out = T.world(tmp)
    b2_log(out, B2_NAMES)
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list(["m2", "m1"]))))
    check("nano absent: 'nano names: none', 0 new names, exit 0", lines_ok(code, lines, LINES_NO_NANO, 0))

    # --- no B2 log; and a B2 log with only failed records
    env, out = T.world(tmp)
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list(LIST_NANO))))
    check("missing B2 log: says so, count + nano names only, no new names, exit 0", lines_ok(code, lines, LINES_NO_B2, 0))
    check("missing B2 log: log says b2_log_found false, no new names",
          T.log_lines(out / "check_B3_log.jsonl")[0]["b2_log_found"] is False and T.log_lines(out / "check_B3_log.jsonl")[0]["new_names"] is None)
    check("B3 created no B2 log", not (out / "check_B2_log.jsonl").exists())
    env, out = T.world(tmp)
    b2_log(out, [], outcome="http_error")
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list(LIST_NANO))))
    check("B2 log with no successful record: treated as not found", lines_ok(code, lines, LINES_NO_B2, 0))
    env, out = T.world(tmp)
    b2_log(out, ["old-only"]); b2_log(out, B2_NAMES + ["m3"])
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list(LIST_NANO))))
    check("two successful B2 records: the LATEST one is used (m3 not new)",
          code == 0 and "[B3] names not in the B2 log: 2" in lines and "[B3] new name: m3" not in lines)

    # --- failures may be rerun
    env, out = T.world(tmp)
    b2_log(out, B2_NAMES)
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=T.FakeServer(("http", 401, T.jb({"message": f"bad key {KEY}"}))))
    check("401: status, scrubbed error, STOP, exit 1", lines_ok(code, lines, LINES401, 1))
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=T.FakeServer(("timeout",)))
    check("rerun after 401 allowed; timeout: no response, STOP, exit 1", lines_ok(code, lines, LINES_TIMEOUT, 1))
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, T.jb({"data": [{"id": None}]}))))
    check("200 with a non-text name: unreadable list, STOP, exit 1", lines_ok(code, lines, LINES_BAD, 1))
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list(LIST_NANO))))
    check("after 3 failures a run is still allowed and succeeds",
          code == 0 and [x["outcome"] for x in T.log_lines(out / "check_B3_log.jsonl")] == ["http_error", "no_response", "bad_json", "ok"])

    # --- odd characters
    env, out = T.world(tmp)
    b2_log(out, ["plain"])
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list(ODD_IN))))
    check("odd names: safe one-line names (same rule as B2), 'nano' matched in any case, sorted", lines_ok(code, lines, LINES_ODD, 0))
    check("odd names: no printed line can pose as another line", sum(l.startswith("[B3] HTTP status:") for l in lines) == 1)

    # --- a name that looks like a key piece
    env, out = T.world(tmp)
    b2_log(out, ["plain-model"])
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list([PIECE, "plain-model"]))))
    check("a nano name holding a 10-char key piece is scrubbed (screen)", lines_ok(code, lines, LINES_PIECE, 0))
    rec = T.log_lines(out / "check_B3_log.jsonl")[0]
    check("... and in the log", rec["nano_names"] == ["nano-[REMOVED]"] and rec["new_names"] == ["nano-[REMOVED]"])

    # --- no key
    env, out = T.world(tmp, env_text=None, raw="OTHER=1\n")
    fake = T.FakeServer()
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=fake)
    check("no key: STOP, nothing sent, exit 1", lines_ok(code, lines, [NO_KEY, LOG], 1) and not fake.requests)

    # --- separate from B and B2, B2 guard unchanged, allowlist, no model call
    env, out = T.world(tmp)
    b2_log(out, B2_NAMES)
    (out / "check_B_log.jsonl").write_text(json.dumps({"outcome": "ok"}) + "\n", encoding="utf-8")
    fake = T.FakeServer(("ok", 200, full_list(["m1"])))
    code, lines = cap(M.run_b3, env_file=env, out_dir=out, opener=fake)
    check("successful B and B2 runs do not block B3", code == 0 and len(fake.requests) == 1)
    fake = T.FakeServer(("ok", 200, full_list(["m1"])))
    code, lines = T.capture(M.run_b2, env_file=env, out_dir=out, opener=fake)
    check("B2 guard unchanged: B2 still refuses after its own success", code == 2 and not fake.requests)
    check("allowlist unchanged (exactly mistral-5-nano)", M.NANO_ALLOWLIST == ("mistral-5-nano",))

    # --- command line
    env, out = T.world(tmp)
    code, lines = cap(M.main, ["--check", "B3"], env_file=env, out_dir=out, opener=T.FakeServer(("ok", 200, full_list(["a-nano"]))))
    check("CLI --check B3 runs B3", code == 0 and lines[-3:] == ["[B3] nano name: a-nano", NO_B2, LOG])
    code, lines = cap(M.main, ["--check", "B3", "--model", "x"], env_file=env, out_dir=out, opener=T.FakeServer())
    check("CLI --model with B3 -> REFUSED", code == 2 and lines == ["REFUSED: --model is only for check C"])

    # --- nothing secret, fixed formats only
    check("every B3 screen line has one of the fixed B3 formats", all(any(p.match(l) for p in FIXED_B3) for l in B3))
    check("no B3 screen line holds the fake key or any 6-character piece of it", not any(p in l for l in B3 for p in PIECES6))
    leaked = [str(p) for p in tmp.rglob("*") if p.is_file() and not p.name.endswith(".env")
              and any(x in p.read_bytes().decode("utf-8", "replace") for x in PIECES6)]
    check("no B3 log or file holds the key or any 6-character piece of it", not leaked)
    check("the real urlopen was never used", not T.REAL_URLOPEN_CALLS)
    src = (T.HERE / "mistral_check.py").read_text(encoding="utf-8")
    body = src[src.find("def run_b3"):src.find("\ndef ", src.find("def run_b3") + 1)]
    check("source: still one print(), key file path named once, no chat URL in run_b3, B3 never writes the B2 log",
          src.count("print(") == 1 and src.count('ROOT / ".env"') == 1 and "CHAT_URL" not in body and "append_log(b2" not in body
          and "LOG_B2" in body)

    n_ok = sum(ok for _, ok in RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} passed", flush=True)
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
