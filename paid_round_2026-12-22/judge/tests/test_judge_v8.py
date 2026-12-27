"""test_judge_v8.py (2026-12-24): offline FAKE tests for run_judge_v8.py. No network (sockets and urlopen blocked), no model or
judge calls, no key, no .env (load_key is replaced by a dummy), no dry run on the real judge inputs.

480 fake replies about the real 24 documents are written into tests/_tmp_judge_v8/ (removed at the end); all run folders are made
there too. The real planted flaws, the builder, the validator and the 20 practice messages are read only. The real judge inputs
file is only hashed. Real files are hashed before and after. The clock is fake, so no test waits.

Run from paid_round_2026-12-22/judge/:  python -I tests/test_judge_v8.py
"""
import sys
sys.dont_write_bytecode = True
import collections, contextlib, email.message, hashlib, importlib.util, io, json, re, shutil, socket, traceback, urllib.error, urllib.request
from pathlib import Path

JUDGE = Path(__file__).resolve().parent.parent
ROUND, ROOT = JUDGE.parent, JUDGE.parent.parent
TMP = JUDGE / "tests" / "_tmp_judge_v8"


def _no_net(*a, **k):
    raise RuntimeError("REAL NETWORK USE ATTEMPTED")


socket.socket = _no_net
socket.create_connection = _no_net
urllib.request.urlopen = _no_net
sha = lambda b: hashlib.sha256(b).hexdigest()


def real_snapshot():
    files = [JUDGE / "run_judge_v8.py", JUDGE / "judge_config_v8.json", ROUND / "parse_round.py", ROUND / "CHANGES.md", ROUND / "run_order.json",
             ROOT / "corpus_main/flaw_build/answer_key_study.json", ROOT / "pilot5_results_2026-12-16/parsed_pilot_2026-12-16.jsonl"]
    for d in (ROOT / "judge_2026-12-16", ROOT / "judge_2026-12-17", ROOT / "prompt_v3_2026-12-21", ROUND / "parsed", ROUND / "judge_inputs",
              ROUND / "logs"):
        files += [p for p in d.rglob("*") if p.is_file()]          # hashed only; no judge output is read or shown
    files += list((ROOT / "corpus_main/flaw_build/flawed").glob("DOC-*/document.txt"))
    snap = {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in sorted(set(files))}
    snap["(real run folders in judge/)"] = str(sorted(p.name for p in JUDGE.iterdir()))
    return snap


BEFORE = real_snapshot()
spec = importlib.util.spec_from_file_location("v8_under_test", JUDGE / "run_judge_v8.py")
v8 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v8)
REAL_CFG = json.loads(json.dumps(v8.CFG))
REAL_OLD_DIRS = list(v8.OLD_RUN_DIRS)

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(detail)[:600]})" if detail != "" and not cond else ""))


# ---------------------------------------------------------------- fake world
KEY = "sk-or-v1-DUMMYTESTKEY0000000000"
MARK = "SEALED-ANSWER-MARK"
T0 = 2_000_000_000.0
NOW = [T0]
S = {}
v8.load_key = lambda: KEY
v8.clock = lambda: NOW[0]


def _pause(sec):
    NOW[0] += sec


v8.pause = _pause


def reset(decart=0, usage=lambda n: 2.74, used=lambda n: n, chat=None):
    S.clear(); S.update(decart=decart, usage=usage, used=used, chat=chat or {}, posts=[], gets=[], bodies=[])


def valid():
    return json.dumps({"flaws": [{"id": l, "L1": False, "L2": False, "L3": False, "problem_no": 0} for l in v8.LABELS]})


def fake_http(method, url, headers, body=None, timeout=60):
    n = len(S["posts"])
    if url.endswith("/endpoints"):
        S["gets"].append("endpoints")
        return {"data": {"endpoints": [{"provider_name": "Decart", "tag": "decart/fp4", "status": S["decart"], "uptime_last_30m": 100,
                "max_completion_tokens": 943718, "pricing": {"prompt": "0", "completion": "0"},
                "supported_parameters": ["temperature", "response_format"]}]}}
    if url.endswith("/key"):
        S["gets"].append("key")
        u = S["usage"](n)
        if u == "down":
            raise OSError("fake")
        f = S["used"](n)
        return {"data": {"label": "sk-or-v1-DUM...000", "usage": u, "usage_daily": 0, "limit": 15, "limit_remaining": 12, "is_free_tier": False,
                "free_model_daily_requests": None if f is None else {"used": f, "limit": 1000, "remaining": 1000 - f}}}
    assert url.endswith("/chat/completions") and method == "POST", url
    code = BY_USER[body["messages"][1]["content"]]
    S["posts"].append(code); S["bodies"].append(body); NOW[0] += 0.5
    plan = S["chat"].get(code, ["ok"])
    what = plan[min(S["posts"].count(code) - 1, len(plan) - 1)]
    if isinstance(what, int):
        raise urllib.error.HTTPError(url, what, "fake", email.message.Message(), io.BytesIO(f'{{"error":"x {KEY}"}}'.encode()))
    if what == "timeout":
        raise TimeoutError("The read operation timed out")
    resp = {"provider": "Other" if what == "other" else "Decart", "model": "z-ai/glm-5.3", "usage": {"prompt_tokens": 1, "completion_tokens": 1},
            "choices": [{"message": {"content": {"bad": "not json " + MARK, "empty": ""}.get(what, valid()), "reasoning": MARK}, "finish_reason": "stop"}]}
    return resp


v8.http = fake_http
ALPHA = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
CODES = ["P-" + "".join(ALPHA[(i // 31 ** k) % 31] for k in (3, 2, 1, 0)) for i in range(1000, 1480)]
FL = {}
for _l in (ROOT / "judge_2026-12-16/judge_inputs_2026-12-16.jsonl").read_text(encoding="utf-8").split("\n"):
    if _l.strip():
        _r = json.loads(_l); FL.setdefault(_r["doc"], []).append(_r)
DOCS = sorted(FL)


def base_problems(i):
    """0 problems for the first reply of a document, else 1 to 3; every text is different."""
    return [] if i < 24 else [f'"Fake sentence {i} part {k}." - clashes with another sentence.' for k in range(1, 2 + i % 3)]


def make_replies(name, edit=None):
    """Writes a fake judge inputs file, points the config at it. edit: function(rows) applied before the message hashes are made."""
    rows = [dict(judge_order=i + 1, code=CODES[i], doc=DOCS[i % 24], problems=base_problems(i)) for i in range(480)]
    if edit:
        edit(rows)
    out = []
    for r in rows:
        user = BUILDER.user_message(FL[r["doc"]], {"status": "ok", "problems": r["problems"], "n_problems": len(r["problems"])})
        out.append(dict(judge_order=r["judge_order"], code=r["code"], doc=r["doc"], n_problems=len(r["problems"]), problems=r["problems"],
                        user_sha256=sha(user.encode("utf-8"))))
    return save_replies(name, out), out


def save_replies(name, out):
    p = TMP / f"{name}.jsonl"
    p.write_bytes("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in reversed(out)).encode("utf-8"))   # file order is not judge order
    v8.CFG["inputs"]["replies"] = {"path": str(p), "sha256": sha(p.read_bytes())}
    return p


SCREENS = []


def run(*argv, keep=True):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = v8.main(list(argv))
        except SystemExit as e:
            code = e.code
            if isinstance(code, str):
                print(code); code = "text"
    if keep:
        SCREENS.append(out.getvalue())
    return code, out.getvalue()


def world(name, prior_own=()):
    """A new empty place for run folders, with messages of the normal fake set already saved in judge_run1/dryrun/."""
    w = TMP / name
    (w / "judge_run1" / "dryrun").mkdir(parents=True)
    (w / "judge_run1" / "dryrun" / "messages.jsonl").write_bytes(MESSAGES)
    (w / "old").mkdir()
    (w / "old" / "attempts.jsonl").write_text("".join(json.dumps({"t": t}) + "\n" for t in prior_own), encoding="utf-8")
    v8.RUNS, v8.OLD_RUN_DIRS = w, [w / "old"]
    return w / "judge_run1"


def recs(d):
    p = d / "calls.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").split("\n") if x.strip()] if p.is_file() else []


GO = ("--run", "--i-approve", "--model", "z-ai/glm-5.3:free", "--run-dir", "judge_run1")
if TMP.exists():
    shutil.rmtree(TMP)
TMP.mkdir()
try:
    BUILDER = v8.load_module("message_builder")
    # ---- 1. settings and pins
    old = json.loads((ROOT / "judge_2026-12-17/judge_config_2026-12-17_v3.json").read_text(encoding="utf-8"))
    m = old["models"]["z-ai/glm-5.3:free"]
    check("settings: model, provider, max tokens, request, timeout, pauses = the frozen v3 config used by v7",
          [REAL_CFG[k] for k in ("model", "provider_slug", "provider_name", "max_output_tokens")] == ["z-ai/glm-5.3:free", m["provider_slug"], m["provider_name"], m["max_output_tokens"]]
          and all(REAL_CFG["request"][k] == old["request"][k] for k in ("temperature", "response_format", "require_parameters", "seed"))
          and all(REAL_CFG[k] == old[k] for k in ("spend_check_every_n_calls", "request_timeout_seconds", "retry_pause_seconds", "stop_model_after_failed_calls_in_a_row"))
          and REAL_CFG["per_minute"] == old["openrouter_limits"]["per_minute"])
    check("settings: daily stop at 900, 480 replies", REAL_CFG["daily_stop_at"] == 900 and REAL_CFG["n_replies"] == 480)
    check("pins: every real input file has the pinned hash (hash only)", all(v8.inp(n).is_file() and sha(v8.inp(n).read_bytes()) == d["sha256"] for n, d in REAL_CFG["inputs"].items()))
    check("pins: instructions, clash, flaws, validator, answer key are the ones v7 used",
          all(REAL_CFG["inputs"][a]["sha256"] == old["inputs"][b]["sha256"] for a, b in (("instructions", "instructions"), ("clash", "clash"), ("flaws", "judge_inputs"), ("validator", "validator"), ("answer_key", "answer_key"))))
    check("pins: v7 itself is unchanged", BEFORE["judge_2026-12-17/run_judge_2026-12-18_v7.py"] == "ce4dfad287649ac14d7bfc418c4ff52e27e6fddcd764bf0ce50d244a9f6f3316")
    check("pins: the own counter covers all 5 old judge run folders and they exist", len(REAL_OLD_DIRS) == 5 and all(p.is_dir() for p in REAL_OLD_DIRS))
    src = (JUDGE / "run_judge_v8.py").read_text(encoding="utf-8")
    check("blind: neither script nor config names a file in parsed/", "parsed_round" not in src + json.dumps(REAL_CFG) and "code_key_round" not in src + json.dumps(REAL_CFG) and "reply_table" not in src + json.dumps(REAL_CFG))

    # ---- 2. dry run on fake replies
    P_OK, ROWS = make_replies("normal")
    v8.RUNS = TMP / "dry"; v8.RUNS.mkdir(); v8.OLD_RUN_DIRS = []
    reset()
    code, out = run("--dry-run", "--run-dir", "judge_run1")
    f = v8.RUNS / "judge_run1/dryrun/messages.jsonl"
    check("dry run: exit 0, no judge call", code == 0 and S["posts"] == [], out)
    MESSAGES = f.read_bytes()
    msgs = [json.loads(x) for x in MESSAGES.decode("utf-8").split("\n") if x]
    BY_USER = {x["user"]: x["code"] for x in msgs}
    check("dry run: 480 messages in judge order, each with its own text", [x["code"] for x in msgs] == CODES and len(BY_USER) == 480)
    check("dry run: every message = judge_input_v3.user_message; system = judge_instructions_v1.txt",
          all(sha(x["user"].encode()) == r["user_sha256"] for x, r in zip(msgs, ROWS)) and {x["system"] for x in msgs} == {v8.inp("instructions").read_text(encoding="utf-8")})
    check("dry run: no code in any message sent", not any(c in x["user"] + x["system"] for x in msgs for c in CODES))
    check("dry run: the 20 practice messages are rebuilt", "the 20 practice messages rebuilt equal the saved ones: YES" in out)
    check("dry run: no message text on the screen", "Fake sentence" not in out and "CHANGED SENTENCE" not in out)
    check("dry run: READY shown at status 0", "READY" in out)
    code, out = run("--dry-run", "--run-dir", "judge_run1")
    check("dry run: a second one into the same folder is refused, file unchanged", "never overwritten" in out and f.read_bytes() == MESSAGES)
    reset(decart=-2)
    code, out = run("--dry-run", "--run-dir", "judge_run2")
    check("dry run: status -2 -> WOULD NOT START", "WOULD NOT START" in out and "status -2" in out)

    # ---- 3. broken inputs stop before any request
    def broken(name, change, expect):
        rows = json.loads(json.dumps(ROWS)); change(rows); save_replies("broken_" + name, rows)
        v8.RUNS = TMP / ("w_" + name); v8.RUNS.mkdir(); reset()
        c, o = run("--dry-run", "--run-dir", "judge_run1", keep=False)
        check(f"input {name}: STOP, no request, nothing saved", c not in (0, None) and expect in o and S["gets"] == [] and not list(v8.RUNS.iterdir()), o[-300:])
    broken("message_hash", lambda r: r[30].update(user_sha256="0" * 64), "differs from the one parse_round.py recorded")
    broken("text_changed", lambda r: r[30].update(problems=[x + "!" for x in r[30]["problems"]]), "differs from the one parse_round.py recorded")
    broken("479", lambda r: r.pop(), "expected 480")
    broken("same_code_twice", lambda r: r[5].update(code=r[6]["code"]), "expected 480")
    broken("model_field", lambda r: r[0].update(model="x"), "other fields")
    save_replies("wrong_pin", ROWS); v8.CFG["inputs"]["replies"]["sha256"] = "0" * 64; reset()
    c, o = run("--dry-run", "--run-dir", "judge_run9", keep=False)
    check("input hash differs from the config: STOP", "input hash differs" in o and S["gets"] == [])

    # ---- 4. leak check: whole words, any hit stops and is shown
    def leak(name, text):
        make_replies("leak_" + name, lambda rows: rows[40].update(problems=[f"This {text} here."]))
        v8.RUNS = TMP / ("leak_w_" + name); v8.RUNS.mkdir(); reset()
        c, o = run("--dry-run", "--run-dir", "judge_run1", keep=False)
        return c, o, not list(v8.RUNS.iterdir()) and S["gets"] == [] and S["posts"] == []
    flaw_id = FL[DOCS[0]][0]["flaw_id"]
    words = ["qwen/qwen4-35b-a3b", "mistral-5-nano", "google/gemini-3.8-flash", "google/gemini-3.5-flash-lite", "Qwen", "qwen4", "MISTRAL", "Nano",
             "gemini", "Flash", "lite", "Alibaba", "DOC-05|r2", CODES[40], CODES[77], flaw_id, "S3"]
    bad = []
    for i, w in enumerate(words):
        c, o, clean = leak(str(i), w)
        if not (c == 2 and "LEAK" in o and f"{CODES[40]}: '" in o and w in o.split("LEAK")[1] and clean):
            bad.append((w, c, o[-200:]))
    check(f"leak: each of {len(words)} words stops the run, is shown with its code and text, nothing saved or sent", not bad, bad)
    c, o, clean = leak("parts", "flashlight, elite, nanotechnology, geminid, qwenish, mistrals, S31, DOC-05, XS3 and P-2")
    check("leak: parts of longer words are not hits", c == 0 and "0 hits" in o, o[-400:])
    c, o, clean = leak("soft", "language on the other hand has a mark")
    check("leak: ordinary words inside a reviewer's problem are counted, not a stop (as v7)", c == 0 and "'language': 1" in o and "'hand': 1" in o, o[-400:])
    job = dict(code=CODES[0], user="English text\n" + v8.LIST_HEADING + "\nfine")
    check("leak: the same ordinary words in our own part are a hit", [h[1] for h in v8.leak_check([job], [flaw_id])[0]] == ["English"])

    v8.CFG["inputs"]["replies"] = {"path": str(P_OK), "sha256": sha(P_OK.read_bytes())}

    # ---- 5. refusals, no request made
    d = world("refuse"); reset()
    for name, argv, expect in [("no --i-approve", ("--run", "--model", "z-ai/glm-5.3:free", "--run-dir", "judge_run1"), "needs --i-approve"),
                               ("other model", ("--run", "--i-approve", "--model", "gemma", "--run-dir", "judge_run1"), "needs --model"),
                               ("other folder", GO[:-1] + ("judge_pilot_run1",), "judge_run<N>"),
                               ("--max-calls 0", GO + ("--max-calls", "0"), "1 or more"), ("--max-calls -3", GO + ("--max-calls=-3",), "1 or more"),
                               ("--max-calls x", GO + ("--max-calls", "x"), "1 or more"),
                               ("--max-calls with --dry-run", ("--dry-run", "--run-dir", "judge_run1", "--max-calls", "5"), "need --run"),
                               ("--compare", ("--compare", "--run-dir", "judge_run1"), "required"),
                               ("--unseal", GO + ("--unseal", "UNSEAL"), "unrecognized arguments"),
                               ("no dry run before", GO[:-1] + ("judge_run7",), "missing or different")]:
        c, o = run(*argv)
        check(f"refused: {name}", c not in (0, None) and expect in o, o[-300:])
    (d / "dryrun/messages.jsonl").write_bytes(MESSAGES[:-2] + b"\n")
    c, o = run(*GO)
    check("refused: saved messages differ from the messages built now", "missing or different" in o)
    check("refusals made no request at all", S["gets"] == [] and S["posts"] == [])

    # ---- 6. --max-calls, resume, never twice, full run
    d = world("main")
    reset(chat={CODES[3]: [503, "ok"], CODES[6]: ["bad"]})
    c, o = run(*GO, "--max-calls", "20")
    check("max-calls 20: the first 20 replies in judge order; the one retry belongs to its reply",
          c == 0 and list(dict.fromkeys(S["posts"])) == CODES[:20] and len(S["posts"]) == 21 and "--max-calls 20 reached" in o, (c, o[-300:]))
    st = collections.Counter(r["status"] for r in recs(d))
    check("max-calls 20: 20 records, 19 ok + 1 invalid JSON", st == {"ok": 19, "invalid_json": 1}, st)
    b = S["bodies"][0]
    check("request: exactly the frozen settings, no seed, provider pinned",
          {k: v for k, v in b.items() if k != "messages"} == {"model": "z-ai/glm-5.3:free", "temperature": 0, "response_format": {"type": "json_object"},
           "max_tokens": 65536, "provider": {"order": ["decart"], "allow_fallbacks": False, "require_parameters": True}} and [x["role"] for x in b["messages"]] == ["system", "user"])
    first20 = (d / "calls.jsonl").read_bytes()
    reset(); c, o = run(*GO, "--max-calls", "5")
    check("next session: the next 5 replies, none sent twice (invalid JSON neither)", S["posts"] == CODES[20:25])
    reset(used=lambda n: 30 + n); c, o = run(*GO)
    check("rest: all 455 others once each, 'all done'", S["posts"] == CODES[25:] and "no, all done" in o)
    r = recs(d)
    check("full: 480 records, each code once, old records unchanged", len(r) == 480 and {x["code"] for x in r} == set(CODES) and (d / "calls.jsonl").read_bytes().startswith(first20))
    check("full: usage constant at 2.74 raises no alarm (v7 would have stopped)", not (d / "ALARM_STOP.json").exists())
    t = [json.loads(x)["t"] for x in (d / "attempts.jsonl").read_text().split("\n") if x]
    check("full: never more than 18 attempts in any 60 seconds", all(t[i + 18] - t[i] >= 60 for i in range(len(t) - 18)), len(t))
    reset(); c, o = run(*GO)
    check("full: another --run sends nothing", c == 0 and S["posts"] == [])

    # ---- 7. spend
    d = world("spend"); reset(usage=lambda n: 2.74 if n < 5 else 2.75)
    c, o = run(*GO)
    check("spend: a rise above the starting reading stops for good at the 10-call check", c == 2 and len(S["posts"]) == 10 and "rose from 2.74" in o and (d / "ALARM_STOP.json").is_file())
    reset(); c, o = run(*GO)
    check("spend: next start refused while ALARM_STOP.json exists", "ALARM_STOP.json exists" in o and S["gets"] == [])
    for name, u in (("no figure", None), ("not readable", "down")):
        d = world("spend_" + name.replace(" ", "_")); reset(usage=lambda n, u=u: u); c, o = run(*GO)
        check(f"spend: {name} -> alarm, nothing sent", c == 2 and S["posts"] == [] and (d / "ALARM_STOP.json").is_file())
    d = world("spend_late"); reset(usage=lambda n: 2.74 if n < 3 else 2.80); c, o = run(*GO, "--max-calls", "3")
    check("spend: a rise seen only at the last check is an alarm too", c == 2 and (d / "ALARM_STOP.json").is_file())
    d = world("sessions"); o3 = []
    for u in (2.74, 2.74, 2.80, 2.80):
        reset(usage=lambda n, u=u: u); c, o = run(*GO, "--max-calls", "1"); o3.append((c, o))
    log = [json.loads(x) for x in (v8.RUNS / "session_starts.jsonl").read_text().split("\n") if x]
    check("sessions: every starting figure logged, with the move since the last", [(x["usage"], x["previous_start"], x["moved_by"]) for x in log] == [(2.74, None, None), (2.74, 2.74, 0), (2.8, 2.74, 0.06), (2.8, 2.8, 0)], log)
    check("sessions: the screen says first / not moved / MOVED by +0.06 / not moved, and all four ran",
          [c for c, _ in o3] == [0] * 4 and all(w in o for w, (_, o) in zip(("first session", "not moved", "MOVED by +0.06", "not moved"), o3)))

    # ---- 8. daily limit guard: the larger count, not the sum
    hour = 3600
    def guard(name, own, used, *extra, chat=None):
        dd = world("guard_" + name, prior_own=own); reset(used=used, chat=chat); c, o = run(*GO, *extra)
        return dd, c, o, len(S["posts"])
    dd, c, o, n = guard("or_895", [], lambda n: 895 + n)
    check("guard: OpenRouter at 895 -> 4 sent (899), a reply is not started without room for its retry", n == 4 and "daily limit guard" in o, (n, o[-300:]))
    check("guard: a normal stop, no alarm", c == 0 and not (dd / "ALARM_STOP.json").exists())
    NOW[0] += 90000; reset(); c, o = run(*GO, "--max-calls", "3")
    check("guard: the next day it goes on with the next replies", S["posts"] == CODES[4:7])
    _, c, o, n = guard("own_895", [NOW[0] - hour] * 895, lambda n: 10 + n)
    check("guard: own count at 895, OpenRouter at 10 -> 4 sent", n == 4)
    _, c, o, n = guard("both", [NOW[0] - hour] * 600, lambda n: 500 + n, "--max-calls", "12")
    check("guard: 600 own and 500 OpenRouter (sum 1100) -> runs on, so not the sum", n == 12 and "daily limit guard" not in o)
    _, c, o, n = guard("old", [NOW[0] - 86401] * 2000, lambda n: n, "--max-calls", "2")
    check("guard: own attempts older than 24 h do not count", n == 2)
    _, c, o, n = guard("at_900", [], lambda n: 900)
    check("guard: at 900 nothing is sent", n == 0)
    _, c, o, n = guard("unreadable", [], lambda n: None)
    check("guard: no readable OpenRouter count -> nothing sent", n == 0 and "could not be read" in o)
    _, c, o, n = guard("jump", [], lambda n: n if n < 10 else 950)
    check("guard: OpenRouter's count jumping to 950 (other use) stops at the 10-call check", n == 10)
    dd, c, o, n = guard("retry", [], lambda n: 896 + n, chat={x: [503, "ok"] for x in CODES})
    check("guard: with retries it never passes 900 and leaves no reply half done", n == 4 and [x["status"] for x in recs(dd)] == ["ok", "ok"], n)

    # ---- 9. Decart, failures, retry round
    d = world("decart"); reset(decart=-2); c, o = run(*GO)
    check("Decart status -2: NOT STARTED, nothing sent, usage not even read", c == 3 and S["posts"] == [] and "NOT STARTED" in o and S["gets"] == ["endpoints"])
    d = world("streak"); reset(chat={x: [429] for x in CODES}); c, o = run(*GO)
    check("3 replies failed in a row: stop; each was tried twice", S["posts"] == [x for x in CODES[:3] for _ in (0, 1)] and "3 calls failed in a row" in o)
    check("error text is saved without the key", KEY not in (d / "calls.jsonl").read_text(encoding="utf-8") and "[REMOVED]" in (d / "calls.jsonl").read_text(encoding="utf-8"))
    reset(); c, o = run(*GO, "--max-calls", "2")
    check("failed replies are not re-sent by a plain --run", S["posts"] == CODES[3:5])
    before = (d / "calls.jsonl").read_bytes()
    reset(chat={CODES[1]: [503]}); c, o = run(*GO, "--retry-failed", "--max-calls", "2")
    check("retry round with --max-calls 2: two eligible replies, one attempt each", S["posts"] == CODES[:2] and "retrying ONCE" not in o)
    reset(); c, o = run(*GO, "--retry-failed")
    check("retry round again: only the one not yet tried in it", S["posts"] == CODES[2:3])
    r = recs(d)
    check("retry round: old records unchanged, new ones marked retry1", (d / "calls.jsonl").read_bytes().startswith(before) and [x.get("round") for x in r[-3:]] == ["retry1"] * 3)
    d = world("eligible"); reset(chat={CODES[0]: ["timeout", 502], CODES[1]: ["empty", 429], CODES[3]: [400, 400]}); run(*GO, "--max-calls", "5")
    reset(); run(*GO, "--retry-failed")
    check("retry round: timeout / 5xx eligible; an empty reply or a 400 is not (as v7)", S["posts"] == [CODES[0]], S["posts"])
    d = world("mismatch"); reset(chat={CODES[1]: ["other"]}); c, o = run(*GO)
    check("another provider served: stop, recorded as provider_mismatch", len(S["posts"]) == 2 and recs(d)[-1]["status"] == "provider_mismatch" and "not the pin" in o)

    # ---- 10. sealed screen
    shown = "\n".join(SCREENS)
    check("sealed: no blind code on any normal screen", not any(x in shown for x in CODES))
    check("sealed: no judge answer, level or problem number on any screen", not re.search(r"\btrue\b|\bfalse\b|\bL[123]\b|problem_no", re.sub(r"\[request settings\].*", "", shown), re.I) and MARK not in shown)
    check("sealed: the key is on no screen and in no file", KEY not in shown and not any(KEY.encode() in p.read_bytes() for p in TMP.rglob("*") if p.is_file()))
except Exception:  # noqa: BLE001 - a crash is a FAIL, but the before/after check below must still run
    traceback.print_exc(file=sys.stdout)
    check("no crash in the cases", False)
finally:
    shutil.rmtree(TMP, ignore_errors=True)

AFTER = real_snapshot()
dig = [sha(json.dumps(s, sort_keys=True).encode()) for s in (BEFORE, AFTER)]
print(f"[before/after] real files hashed: {len(BEFORE) - 1} before, {len(AFTER) - 1} after\n[before/after] digest before {dig[0]}\n[before/after] digest after  {dig[1]}")
check("real files: all unchanged, no new entry in judge/", AFTER == BEFORE, [k for k in set(BEFORE) | set(AFTER) if BEFORE.get(k) != AFTER.get(k)][:5])
check("temp folder removed", not TMP.exists())
print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
sys.exit(0 if all(RESULTS) else 1)
