"""Offline tests of the four scripts here, on 120 made-up replies. Network blocked; .env, real judge answers and the real replies cannot be
opened; files are written only in tests/_tmp/ (removed at the end)."""
import builtins, contextlib, csv, hashlib, importlib.util, io, json, os, re, shutil, socket, statistics, sys, zipfile
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent.parent; ROOT, TMP = H.parent, H / "tests" / "_tmp"
norm = lambda p: os.path.normcase(os.path.abspath(p)); bad_open = []
FORBID = [norm(p) for p in (ROOT / ".env", ROOT / "glm54_mistral_run_2026-12-28" / "raw", ROOT / "glm54_mistral_run_2026-12-28" / "logs", H / "judge_runs", H / "parsed", H / "judge_inputs")]
def guard(real):
    def f(file, mode="r", *a, **k):
        if isinstance(file, (str, os.PathLike)):
            p = norm(file)
            if any(p == x or p.startswith(x + os.sep) for x in FORBID) or (p.endswith("calls.jsonl") and "judge" in p and not p.startswith(norm(TMP))) or (set(mode) & set("wax+") and not p.startswith(norm(TMP))):
                bad_open.append(p); raise RuntimeError("forbidden file " + p)
        return real(file, mode, *a, **k)
    return f
def no_net(*a, **k): raise OSError("network blocked")
TMP.mkdir(); builtins.open = guard(builtins.open); io.open = guard(io.open)
socket.socket.connect = no_net; socket.create_connection = no_net; socket.getaddrinfo = no_net
def load(n):
    s = importlib.util.spec_from_file_location(n, H / f"{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
PA, B, J, S = (load(n) for n in ("parse_glm54", "build_handcheck_glm24", "run_judge_glm54", "score_glm54"))
RES = []; sha = lambda b: hashlib.sha256(b).hexdigest()
def ok(n, c, d=""): RES.append(bool(c)); print("PASS" if c else "FAIL", n, "" if c else "<-- " + str(d)[-600:])
def go(fn, *a, **k):
    o = io.StringIO()
    try:
        with contextlib.redirect_stdout(o): c = fn(*a, **k)
    except SystemExit as e: c = 2; o.write(str(e))
    return c, o.getvalue()
KEYS = PA.V3B.SCORE_KEYS
def world(name, flaw=None, edit=None):
    run = TMP / name / "run"; (run / "logs").mkdir(parents=True); (run / "raw" / PA.MODEL).mkdir(parents=True); recs = []; n = 0
    for d in PA.R.DOCS:
        for r in range(1, 6):
            n += 1; i = f"{d}|r{r}"
            text = (flaw or {}).get(i) or "\n".join(f"{k}. Made-up sentence {n} number {k}. - It does not fit <b> & so on." for k in range(1, 2 + n % 4 + 1))
            sc = [(n + k) % 5 for k in range(5)]
            reply = json.dumps({**dict(zip(KEYS, sc)), "flaw_description": text})
            raw = json.dumps({"model": PA.MODEL, "choices": [{"finish_reason": "stop", "message": {"content": reply}}]}).encode()
            rel = f"raw/{PA.MODEL}/{d}_r{r}_try1.json"; (run / rel).write_bytes(raw)
            recs += [dict(event="result", id=i, attempt=1, category="answered", rule_A=True, model_returned=PA.MODEL, reply=reply, raw_file=rel, raw_sha256=sha(raw)),
                     dict(event="checks", id=i, parse=PA.PR._norm(PA.V3B.parse(reply, finish_reason="stop")))]
    if edit: edit(recs)
    b = "".join(json.dumps(x) + "\n" for x in recs).encode(); (run / "logs" / f"{PA.MODEL}.jsonl").write_bytes(b)
    out = TMP / name / "out"; out.mkdir(); return dict(run=run, log_sha=sha(b), out=out)
GO = ["--parse", "--i-approve"]
ONE = "1. First thing. - Wrong. 2. Second thing. - Wrong. 3. Third thing. - Wrong. 4. Fourth thing. - Wrong."
w = world("a", {"DOC-03|r2": ONE, "DOC-07|r1": "None"}); out = w["out"]
ok("refused without --i-approve", go(PA.main, ["--parse"], **w)[0] == 2 and not list(out.iterdir()))
c, o = go(PA.main, GO, **w); ok("120 made-up replies parsed", c == 0 and "120 replies" in o and "leak check: 0" in o, o)
JI = [json.loads(x) for x in (out / "judge_inputs/judge_inputs_round.jsonl").read_text(encoding="utf-8").splitlines()]
key = {r["code"]: r for r in csv.DictReader((out / "parsed/code_key_round.csv").open(encoding="utf-8"))}
by = {f"{key[j['code']]['doc']}|r{key[j['code']]['replica']}": j for j in JI}
ok("blind file: codes V-XXXX, no model, reply number, score or total", len(JI) == 120 and all(re.fullmatch(r"V-[2-9A-Z]{4}", j["code"]) and set(j) == {"judge_order", "code", "doc", "n_problems", "problems", "user_sha256"} for j in JI))
ok("one-line list of 4 counted as 4", by["DOC-03|r2"]["n_problems"] == 4 and by["DOC-07|r1"]["n_problems"] == 0)
ok("second parse refused", go(PA.main, GO, **w)[0] == 2)
w2 = world("a2", {"DOC-03|r2": ONE, "DOC-07|r1": "None"}); go(PA.main, GO, **w2)
ok("same seed, same files", all((out / f).read_bytes() == (w2["out"] / f).read_bytes() for f in ("judge_inputs/judge_inputs_round.jsonl", "parsed/code_key_round.csv")))
def stops(n, word, edit=None, flaw=None, after=None):
    w = world(n, flaw, edit)
    if after: after(w)
    c, o = go(PA.main, GO, **w); ok(f"STOP and nothing written: {n}", c == 2 and word in o and not list(w["out"].iterdir()), o)
R0 = lambda r: next(x for x in r if x["event"] == "result")
stops("changed log", "pinned hash", after=lambda w: w.update(log_sha="0" * 64))
stops("changed raw file", "raw file differs", after=lambda w: (w["run"] / "raw" / PA.MODEL / "DOC-01_r1_try1.json").write_text("{}"))
stops("extra raw file", "exactly the files", after=lambda w: (w["run"] / "raw" / PA.MODEL / "x.json").write_text("{}"))
stops("119 replies", "24 documents x 5", edit=lambda r: r.pop())
stops("reply twice", "more than one", edit=lambda r: r.append(dict(R0(r))))
stops("unusable reply", "not a usable reply", edit=lambda r: R0(r).update(rule_A=False))
stops("other model", "not a usable reply", edit=lambda r: R0(r).update(model_returned="x"))
stops("log has another count", "fresh reading", edit=lambda r: r[1]["parse"].update(n_problems=9))
for word in ("GLM", "Mistral", "zai-glm-5-4", "DOC-01|r3"): stops("leak " + re.sub(r"\W", "_", word), "leak check", flaw={"DOC-01|r1": f"1. Written by {word}. - It does not fit."})
# --- sheet
P2 = ["--pick", "--i-approve"]
ok("no sheet before the pass rule is saved", go(B.run, P2, d=out)[0] == 2 and not (out / B.SHEET).exists())
(out / B.RULE).write_text("rule"); c, o = go(B.run, P2, d=out); P = list(csv.DictReader((out / B.PICK).open(encoding="utf-8"))); bc = {j["code"]: j for j in JI}
ok("24 replies, 24 documents, all with problems", c == 0 and len(P) == 24 and len({p["doc"] for p in P}) == 24 and all(bc[p["code"]]["problems"] and bc[p["code"]]["doc"] == p["doc"] for p in P), o)
seen = set()
for s in range(300): B.SEED = f"t{s}"; seen |= {r["code"] for r in B.pick(JI)}
B.SEED = "20261228|handcheck_glm24"; ok("over 300 other seeds every reply with problems is drawn, no empty one", seen == {j["code"] for j in JI if j["problems"]}, len(seen))
z = zipfile.ZipFile(out / B.SHEET); x = z.read("xl/worksheets/sheet1.xml").decode(); t = z.read("xl/sharedStrings.xml").decode(); al = "".join(z.read(n).decode("utf-8", "replace") for n in z.namelist())
ok("96 empty boxes that take 0 to 3", x.count(' s="8"/>') == 96 and "<formula1>0</formula1><formula2>3</formula2>" in x and "REPLY 24 of 24" in t)
ok("no model name or reply id anywhere in the file", not re.search(r"(?i)\bglm|\bzai\b|mistral|flash|DOC-\d\d\|r\d", al)); z.close()
ok("a second sheet is refused", go(B.run, P2, d=out)[0] == 2)
(w2["out"] / B.RULE).write_text("rule"); go(B.run, P2, d=w2["out"]); ok("same seed, same sheet", (out / B.SHEET).read_bytes() == (w2["out"] / B.SHEET).read_bytes())
w3 = world("late"); go(PA.main, GO, **w3); (w3["out"] / B.RULE).write_text("r"); (w3["out"] / "judge_runs/glm54").mkdir(parents=True); (w3["out"] / "judge_runs/glm54/calls.jsonl").write_text("")
ok("no pick once a judge run exists", "judge run" in go(B.run, P2, d=w3["out"])[1] and not (w3["out"] / B.SHEET).exists())
# --- judge
V = J.J.V; sent = []
class Resp:
    status = 200; headers = {}
    def __enter__(s): return s
    def __exit__(s, *a): return False
    def read(s, *a): return json.dumps({"model": V.MODEL, "choices": [{"finish_reason": "stop", "message": {"content": "{}"}}], "usage": {"prompt_tokens": 1500, "completion_tokens": 300}}).encode()
def fake(req, timeout=None): sent.append(json.loads(req.data)); return Resp()
V.OPENER = fake; V.ENV_FILE = TMP / "env.txt"; V.ENV_FILE.write_text("MISTRAL_API_KEY=FAKEabcd1234EFGH5678ijkl9012MNOP\n")
w4 = world("nopick"); go(PA.main, GO, **w4)
RUNJ = ["--run", "--i-approve", "--model", "zai-glm-5-3-flash", "--max-calls", "1"]
ok("judge: --run refused before the sheet exists", go(J.main, RUNJ, d=w4["out"])[0] == 2 and not sent)
ok("judge: --run refused without --i-approve", go(J.main, ["--run", "--model", "zai-glm-5-3-flash"], d=out)[0] == 2 and not sent)
c, o = go(J.main, ["--dry-run"], d=out); M = [json.loads(l) for l in (out / "judge_runs/glm54/messages.jsonl").open(encoding="utf-8")]
ok("judge dry run: 120 messages saved, nothing sent", c == 0 and len(M) == 120 and not sent, o)
msg = {m["code"]: m for m in M}; tail = lambda m: m["user"].split("REVIEWER'S NUMBERED PROBLEM LIST\n")[1]
ok("each message holds exactly the numbered problems", all(tail(msg[j["code"]]) == ("\n".join(f"{i}. {p}" for i, p in enumerate(j["problems"], 1)) or "(no problems listed)") for j in JI))
ok("one-line list reaches the judge as 4 numbered lines", [l[:2] for l in tail(msg[by["DOC-03|r2"]["code"]]).split("\n")] == ["1.", "2.", "3.", "4."])
c, o = go(J.main, RUNJ, d=out); b = sent[0] if sent else {}
ok("one made-up call: the settings used for Mistral 5 Flash", len(sent) >= 1 and {k: v for k, v in b.items() if k != "messages"} == {"model": "zai-glm-5-3-flash", "temperature": 0, "response_format": {"type": "json_object"}, "reasoning_effort": "high", "max_tokens": 65536} and b["messages"][1]["content"] == M[0]["user"], o)
# --- scores
f, again = S.figures((out / "parsed/parsed_round.jsonl").read_bytes(), w["run"] / "raw" / PA.MODEL)
tot = [sum((n + k) % 5 for k in range(5)) for n in range(1, 121)]
ok("score: mean, SD, lowest, highest", (f["mean"], f["low"], f["high"]) == (statistics.mean(tot), min(tot), max(tot)) and abs(f["sd"] - statistics.stdev(tot)) < 1e-9)
shutil.rmtree(TMP); ok("no key, real reply, judge answer or outside file touched", not bad_open, bad_open)
print(f"{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
