"""Offline test of run_judge_2026-12-18_v7.py (v7: ONE attempt per reply in the --retry-failed round).
Adapted from v6_offline_test_2026-12-18/test_v6_offline.py; only the expectations for the retry round changed,
plus checks that the main round still retries once. NO model calls, NO network.
Runs a scratch copy of v6 (tree/judge_2026-12-17/) with:
  * socket.socket and urllib.request.urlopen replaced by functions that raise (any real network use = test error);
  * v6's http() replaced by a fake that answers the endpoints list, the key/spend info and chat calls from a script;
  * load_keys replaced by a dummy key (no .env exists in the scratch tree); time.sleep replaced by a no-op.
Fake calls.jsonl files are written into scratch run folders judge_pilot_run<N>; the real judge_pilot_run1 is never used."""
import contextlib, email.message, hashlib, importlib.util, io, json, shutil, socket, sys, time, urllib.error, urllib.request
from pathlib import Path

T = Path(__file__).resolve().parent
TREE = T / "tree" / "judge_2026-12-17"
MSGS = T / "pilot_messages.jsonl"


def _no_net(*a, **k):
    raise RuntimeError("REAL NETWORK USE ATTEMPTED")
socket.socket = _no_net
socket.create_connection = _no_net
urllib.request.urlopen = _no_net
time.sleep = lambda s: None

spec = importlib.util.spec_from_file_location("v6", TREE / "run_judge_2026-12-18_v7.py")
v6 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v6)
v6.load_keys = lambda names: {n: "sk-or-v1-DUMMYTESTKEY0000000000" for n in names}

JOBS = v6.build_pilot_jobs()
BY_USER = {j["user"]: j["code"] for j in JOBS}
CODES = [j["code"] for j in JOBS]

STATE = {}


def reset(decart=0, usage=lambda n: 0, chat=None):
    STATE.clear(); STATE.update(decart=decart, usage=usage, chat=chat or {}, posts=[], gets=[], nchat=0)


def http_error(url, code):
    return urllib.error.HTTPError(url, code, "fake", email.message.Message(), io.BytesIO(b'{"error":{"message":"fake"}}'))


def ok_resp(content):
    return {"provider": "Decart", "model": "z-ai/glm-5.3", "choices": [{"message": {"content": content},
            "finish_reason": "stop", "native_finish_reason": "stop"}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}


VALID = json.dumps({"flaws": [{"id": l, "L1": False, "L2": False, "L3": False, "problem_no": 0} for l in v6.LABELS]})


def fake_http(method, url, headers, body=None, timeout=60):
    if url.endswith("/endpoints"):
        STATE["gets"].append("endpoints")
        return {"data": {"endpoints": [{"provider_name": "Decart", "tag": "decart/fp4", "status": STATE["decart"],
                "uptime_last_30m": 100, "max_completion_tokens": 943718, "pricing": {"prompt": "0", "completion": "0"},
                "supported_parameters": ["temperature", "response_format"]}]}}
    if url.endswith("/key"):
        STATE["gets"].append("key")
        return {"data": {"usage": STATE["usage"](STATE["nchat"]), "usage_daily": 0, "limit": 15, "limit_remaining": 15,
                "is_free_tier": False, "free_model_daily_requests": {"used": 0, "limit": 1000, "remaining": 1000}}}
    if url.endswith("/chat/completions"):
        code = BY_USER[body["messages"][1]["content"]]
        assert body["messages"][0]["content"] == JOBS[0]["system"]
        assert body["temperature"] == 0 and body["provider"] == {"order": ["decart"], "allow_fallbacks": False, "require_parameters": True}
        STATE["posts"].append(code); STATE["nchat"] += 1
        plan = STATE["chat"].get(code, ["ok"])
        k = STATE["posts"].count(code) - 1
        what = plan[min(k, len(plan) - 1)]
        if isinstance(what, int):
            raise http_error(url, what)
        return ok_resp(VALID if what == "ok" else "this is not json")
    raise AssertionError(f"unexpected url {url}")
v6.http = fake_http


def failed_rec(code, atts, rnd=None):
    r = {"model": v6.JUDGE_MODEL, "code": code, "status": "failed", "at": "x", "tries": 2, "failed_attempts": atts}
    if rnd:
        r["round"] = rnd
    return r


H = lambda s: {"kind": "http_error", "http_status": s}
TO = {"kind": "error", "error": "TimeoutError: The read operation timed out"}
CONN = {"kind": "error", "error": "URLError: <urlopen error [Errno 11001] getaddrinfo failed>"}
EMPTY = {"kind": "empty", "finish_reason": "stop"}
API502 = {"kind": "api_error", "body": {"error": {"code": 502, "message": "x"}}}


def folder(n, recs):
    d = TREE / f"judge_pilot_run{n}"
    if d.exists():
        shutil.rmtree(d)
    (d / "dryrun").mkdir(parents=True)
    shutil.copy(MSGS, d / "dryrun" / "messages.jsonl")
    (d / "calls.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    return d


def run(argv):
    out = io.StringIO(); code = 0
    sys.argv = ["v6"] + argv
    with contextlib.redirect_stdout(out):
        try:
            v6.main()
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else (0 if e.code is None else str(e.code))
    return code, out.getvalue()


def lines(d):
    return (d / "calls.jsonl").read_text(encoding="utf-8").splitlines()


RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name)


def sealed(out):
    out = "\n".join(l for l in out.splitlines() if not l.startswith(("[endpoints]", "[messages]")))   # provider facts / message facts, not results
    low = out.lower()
    return not any(w in low for w in ('"l1"', "l1:", "l2", "l3", "problem_no", "true", "false", "invalid:")) \
        and not any(c in out for c in CODES)


RUN = ["--run", "--i-approve", "--model", "z-ai/glm-5.3:free", "--retry-failed"]
import collections
_n = collections.Counter(j["user"] for j in JOBS)
c = [j["code"] for j in JOBS if _n[j["user"]] == 1]   # the fake tells replies apart by message text: skip the 2 identical ones
base = [{"model": v6.JUDGE_MODEL, "code": c[0], "status": "ok"},
        {"model": v6.JUDGE_MODEL, "code": c[1], "status": "invalid_json", "failed_attempts": []},
        failed_rec(c[2], [H(429), H(503)]),            # eligible
        failed_rec(c[3], [TO, H(502)]),                # eligible
        failed_rec(c[4], [H(429), EMPTY]),             # no: empty reply
        failed_rec(c[5], [H(400), H(429)]),            # no: 400
        failed_rec(c[6], [API502, H(429)]),            # eligible
        failed_rec(c[7], [H(429), H(429)]), failed_rec(c[7], [H(429), H(429)], "retry1"),   # no: already retried
        {"model": v6.JUDGE_MODEL, "code": c[8], "status": "provider_mismatch"},
        failed_rec(c[9], [CONN, H(503)]),              # no: connection error
        failed_rec(c[10], [H(500), H(504)]),           # eligible
        failed_rec(c[11], [H(429), H(500)])]           # eligible
ELIG = {c[2], c[3], c[6], c[10], c[11]}

print("== 0. selection rule")
d = folder(1, base)
check("retry_eligible picks exactly the 5 technical-only failed replies", v6.retry_eligible(d / "calls.jsonl", v6.JUDGE_MODEL)[0] == ELIG)

print("== 1. Decart status -2: nothing sent")
d = folder(2, base); before = lines(d)
reset(decart=-2)
code, out = run(RUN + ["--run-dir", d.name])
check("no chat call", STATE["posts"] == [])
check("NOT STARTED printed", "NOT STARTED" in out and "status -2" in out)
check("calls.jsonl unchanged", lines(d) == before)

print("== 2. spend above 0 before: nothing sent, alarm")
d = folder(3, base); before = lines(d)
reset(usage=lambda n: 0.01)
code, out = run(RUN + ["--run-dir", d.name])
check("exit 2, no chat call", code == 2 and STATE["posts"] == [])
check("ALARM_STOP.json written", (d / "ALARM_STOP.json").is_file() and lines(d) == before)
code, out = run(RUN + ["--run-dir", d.name])
check("next start refused while ALARM_STOP.json exists", "ALARM_STOP.json exists" in str(code))

print("== 3. main case: only eligible sent, one round, old records kept, sealed")
d = folder(4, base); before = lines(d)
reset(chat={c[2]: ["ok"], c[3]: [503, "ok"], c[6]: ["bad"], c[10]: [503, 503], c[11]: ["ok"]})
code, out = run(RUN + ["--run-dir", d.name])
after = lines(d)
check("only eligible replies sent", set(STATE["posts"]) == ELIG)
check("5 sends: ONE attempt per reply in the round, no inner retry", sorted(STATE["posts"]) == sorted([c[2], c[3], c[6], c[10], c[11]]))
check("old records kept byte for byte", after[:len(before)] == before)
new = [json.loads(x) for x in after[len(before):]]
check("5 new records, all round retry1", len(new) == 5 and all(r.get("round") == "retry1" for r in new))
check("new statuses: c2 ok, c3 failed, c6 invalid_json, c10 failed, c11 ok", {r["code"]: r["status"] for r in new} == {c[2]: "ok", c[3]: "failed", c[6]: "invalid_json", c[10]: "failed", c[11]: "ok"})
check("every retry-round record has tries 1", all(r["tries"] == 1 for r in new))
check("no 'retrying ONCE' on screen in the retry round", "retrying ONCE" not in out)
check("attempts.jsonl: 5 attempts, all 'retry1 first'", [json.loads(x)["kind"] for x in (d / "attempts.jsonl").read_text().splitlines()] == ["retry1 first"] * 5)
check("spend checked before and after", [json.loads(x)["when"] for x in (d / "spend_checks.jsonl").read_text().splitlines()] == ["before", "after"])
check("screen sealed (no TRUE/FALSE/levels/problem_no/call ids)", sealed(out))
print("   --- screen output of case 3 ---\n" + "\n".join("   " + l for l in out.strip().splitlines() if not l.startswith("[hash]")))

print("== 4. second --retry-failed in the same folder: nothing re-sent (one round only)")
n_before = len(lines(d))
reset()
code, out = run(RUN + ["--run-dir", d.name])
check("no chat call, no new record", STATE["posts"] == [] and len(lines(d)) == n_before)

print("== 5. 3 failed in a row stops the round")
d = folder(5, [failed_rec(x, [H(503), H(503)]) for x in c[20:25]])
reset(chat={x: [503] for x in c[20:25]})
code, out = run(RUN + ["--run-dir", d.name])
check("stopped after 3 replies (3 sends, one each), replies 4 and 5 not sent", STATE["posts"] == [c[20], c[21], c[22]])
check("STOPPING printed", "3 calls failed in a row" in out)
reset(chat={x: [503] for x in c[20:25]})
code, out = run(RUN + ["--run-dir", d.name])
check("a later --retry-failed sends only the 2 not yet tried in the round, once each", sorted(STATE["posts"]) == sorted([c[23], c[24]]))

print("== 6. spend rising during the round stops everything")
d = folder(6, [failed_rec(x, [H(429), H(429)]) for x in c[30:42]])
reset(usage=lambda n: 0 if n < 5 else 0.02)
code, out = run(RUN + ["--run-dir", d.name])
check("alarm after 10 answered calls, 2 replies not sent", len(STATE["posts"]) == 10 and (d / "ALARM_STOP.json").is_file())

print("== 7. refusals (no network reached)")
reset()
for argv, want in [(["--retry-failed", "--run-dir", "judge_pilot_run1"], "2"),   # argparse: one of --dry-run --run --compare is required
                   (["--run", "--retry-failed", "--model", "z-ai/glm-5.3:free", "--run-dir", "judge_pilot_run1"], "needs --i-approve"),
                   (["--run", "--i-approve", "--retry-failed", "--model", "gemma-4-31b-it", "--run-dir", "judge_pilot_run1"], "needs --model"),
                   (["--run", "--i-approve", "--retry-failed", "--model", "z-ai/glm-5.3:free", "--run-dir", "practice_run_4"], "judge_pilot_run<N>"),
                   (["--dry-run", "--retry-failed", "--run-dir", "judge_pilot_run1"], "needs --run --i-approve")]:
    code, out = run(argv)
    check(f"refused: {' '.join(argv)}", want in str(code) and "--- " not in out)
check("no endpoint/key/chat request made by refusals", STATE["gets"] == [] and STATE["posts"] == [])

print("== 8. without --retry-failed v6 behaves as v5: failed replies are not re-sent")
c = CODES
recs = [{"model": v6.JUDGE_MODEL, "code": x, "status": "ok"} for x in c[:357]] + [failed_rec(c[357], [H(503), H(503)])]
d = folder(7, recs)
reset(chat={c[358]: [503, "ok"]})
code, out = run(RUN[:-1] + ["--run-dir", d.name])
check("only the 2 unsent replies sent; main round still retries a 503 once", sorted(STATE["posts"]) == sorted([c[358], c[358], c[359]]) and "retrying ONCE" in out)
check("screen sealed", sealed(out))

print(f"\n{sum(ok for _, ok in RESULTS)}/{len(RESULTS)} checks passed")
sys.exit(0 if all(ok for _, ok in RESULTS) else 1)
