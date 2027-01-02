"""Offline tests of the trial scripts with made-up replies. Network blocked, .env and all judge answers of other rounds cannot be opened, files are
written only in tests/_tmp_*/ (removed at the end). Run from the folder above:  python -I -B -X utf8 tests/test_trial.py flow | text
flow = sending, stop rules, parse, judge, results; text = copied-sentence and language checks. The two parts can run at the same time."""
import builtins, contextlib, csv, hashlib, importlib.util, io, json, os, re, shutil, socket, sys, urllib.error
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent.parent; ROOT, TMP = H.parent, H / "tests" / ("_tmp_" + "".join(sys.argv[1:]))
if sys.argv[1:] not in (["flow"], ["text"]): sys.exit("give one part: flow or text")
norm = lambda p: os.path.normcase(os.path.abspath(p)); bad_open = []
shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir()
def guard(real):
    def f(file, mode="r", *a, **k):
        if isinstance(file, (str, os.PathLike)):
            p, t = norm(file), norm(TMP)
            if p == norm(ROOT / ".env") or (p.endswith("calls.jsonl") and not p.startswith(t)) or (set(mode) & set("wax+") and not p.startswith(t)):
                bad_open.append(p); raise RuntimeError("forbidden file " + p)
        return real(file, mode, *a, **k)
    return f
builtins.open = guard(builtins.open); io.open = guard(io.open)
def no_net(*a, **k): raise OSError("network blocked")
socket.socket.connect = no_net; socket.create_connection = no_net; socket.getaddrinfo = no_net
KEY = "Zq7Wx9Kj2Vb5Nm8Tr4"; os.environ["MISTRAL_API_KEY"] = KEY
def load(n):
    s = importlib.util.spec_from_file_location("t_" + n, H / f"{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
P, JU, RS = load("trial_parse"), load("trial_judge"), load("trial_results"); RUN = P.RUN; C, G, R, T = P.C, P.G, P.R, P.T
sha = C.sha; RES = []
def section(s): print(f"\n== {s}")
def ok(n, c, d=""): RES.append(bool(c)); print("PASS" if c else "FAIL", n, "" if c else "<-- " + str(d)[-700:])
def go(fn, *a, **k):
    o = io.StringIO()
    try:
        with contextlib.redirect_stdout(o): c = fn(*a, **k)
    except SystemExit as e: c = f"exit {e}"
    return c, o.getvalue()
SPLIT = re.compile(r"(?<=\.)(?<!Mio\.)\s+")
sents = lambda code: [s.strip() for x in C.doc_text(code).split("\n") if len(x) > 300 for s in SPLIT.split(x) if len(s) > 40]
E1, E2 = "This contradicts what the company says earlier about the same thing.", "The word does not match the figures, because they show the opposite change."
def answer(problems, scores=(4, 4, 3, 3, 3)):
    d = dict(zip(T.P.SCORE_KEYS, scores)); d["flaw_description"] = "\n".join(f"{i}. {p}" for i, p in enumerate(problems, 1)) if problems else "None"
    return json.dumps(d, ensure_ascii=False)
def body(text, tok_in=4000, tok_out=9000, finish="stop", model="zai-glm-5-4"):
    return json.dumps(dict(id="x", model=model, choices=[dict(finish_reason=finish, message=dict(role="assistant", content=text))],
                           usage=dict(prompt_tokens=tok_in, completion_tokens=tok_out, total_tokens=tok_in + tok_out)), ensure_ascii=False).encode()
class Resp:
    status = 200
    def __init__(s, b): s.b = b
    def read(s): return s.b
    def __enter__(s): return s
    def __exit__(s, *a): return False
class Fake:
    """script: code -> list of things to do, one for each send"""
    def __init__(s, script): s.script, s.sent, s.reqs = {k: list(v) for k, v in script.items()}, [], []
    def __call__(s, req, timeout=None):
        d = json.loads(req.data); code = next(c for c in C.CODES if C.doc_text(c) in d["messages"][0]["content"]); s.sent.append(code); s.reqs.append((req, d, timeout))
        x = s.script.get(code, [body(answer([f"{sents(code)[0]} - {E1}"]))]); x = x.pop(0) if len(x) > 1 else x[0]
        if isinstance(x, int): raise urllib.error.HTTPError(req.full_url, x, "no", {}, io.BytesIO(b'{"message":"no"}'))
        if isinstance(x, Exception): raise x
        return Resp(x)
def run(name, script, *extra, clean=True):
    d = TMP / name; d.mkdir(exist_ok=True); f = Fake(script)
    c, o = go(RUN.main, ["--run", "--i-approve", *extra], out_dir=d, env_file=TMP / "no.env", opener=f, sleeper=lambda s: None); return d, f, c, o

S = {c: sents(c) for c in C.CODES}
hidden = next(s for s in S["TE-D01"] if "\u200c" in s)
de = S["DE-D01"][0]
_s = importlib.util.spec_from_file_location("eng", RUN.BASE); ENG = importlib.util.module_from_spec(_s); _s.loader.exec_module(ENG)
en = {d: (ROOT / "corpus_main/flaw_build/flawed" / d / "document.txt").read_bytes().decode() for d in ENG.R.DOCS}

if sys.argv[1] == "flow":
    section("Request: same as the English run")
    c, o = go(RUN.main, ["--dry-run"], out_dir=TMP); ok("dry run lists 16 calls and sends nothing", c == 0 and o.count("match their locked hashes") == 16 and "Nothing was sent" in o, o)
    ok("our prompt builder gives all 24 English prompts of the main run, byte for byte", all(sha(C.fill(RUN.TEMPLATE, en[d]).encode()) == ENG.R.PROMPT_SHA[d] for d in en))
    saved = json.loads((ROOT / "glm54_mistral_run_2026-12-28/requests/DOC-01.json").read_bytes())
    q = C.build_prompt(RUN.TEMPLATE, "TE-D01"); mine = RUN.X.build_body(q); same = dict(saved, messages=[dict(role="user", content=q)])
    ok("request differs from the saved English one only in the document", mine == same and list(mine) == list(saved) and q.replace(C.doc_text("TE-D01"), "#") == saved["messages"][0]["content"].replace(en["DOC-01"].replace("\r\n", "\n"), "#"))
    ok("strict format off, limit 32,000, no temperature/seed/thinking setting", set(mine) == {"model", "messages", "max_tokens"} and mine["max_tokens"] == 32000)
    ok("16 files: 4 languages x DOC-01 to 04, each once", sorted((C.lang(c), C.en_doc(c)) for c in C.CODES) == sorted((l, f"DOC-0{i}") for l in C.LANGS for i in range(1, 5)))

    section("Locked files")
    real = C.DOCS_DIR; shutil.copytree(real, TMP / "docs"); C.DOCS_DIR = TMP / "docs"
    f = TMP / "docs/german/german_doc_03.txt"; f.write_bytes(f.read_bytes().replace(b"8,1", b"8,2")); d, fk, c, o = run("tamper", {})
    ok("one changed digit in one file: refused, nothing sent", c == 2 and not fk.sent and "german_doc_03" in o, o)
    f.unlink(); d, fk, c, o = run("tamper2", {}); ok("a missing file: refused, nothing sent", c == 2 and not fk.sent, o); C.DOCS_DIR = real

    section("Full run with made-up replies")
    script = {"TE-D01": [body(answer([f"{hidden} - {E1}", f"{S['TE-D01'][5].replace(chr(0x200c), '')} - {E2}"]))],
              "DE-D01": [body(answer([f"„{de}“ - {E1}", f"„{S['DE-D01'][3]}” – {E2}", f"«{S['DE-D01'][4]}» — {E2}"]))],
              "DE-D02": [body(answer([f"{S['DE-D02'][0]} - Dieser Satz widerspricht dem anderen Satz, weil die Preise nicht mit der Aussage übereinstimmen und das ist falsch."]))],
              "AR-D01": [body(answer([f'"{S["AR-D01"][2]}" - {E1}']))], "ES-D01": [body(answer([]))],
              "ES-D02": [body("not json at all")], "AR-D02": [body(answer([f"{S['AR-D02'][0]} - {E1}"]), tok_out=32000, finish="length")],
              "AR-D03": [429, body(answer([f"{S['AR-D03'][0]} - {E1}"]))]}
    d, fk, c, o = run("full", script); D = d
    ok("all 16 sent once, run ends normally", c == 0 and sorted(fk.sent) == sorted(C.CODES), o)
    ok("the 3-hour-safe waiting time, address and key header as in the English run", all(t == 3600 and r.full_url == "https://api.mistral.ai/v1/chat/completions" and r.headers["Authorization"] == "Bearer " + KEY for r, _, t in fk.reqs))
    allb = b"".join(p.read_bytes() for p in d.rglob("*") if p.is_file()); ok("the key is in no file and not on screen", KEY.encode() not in allb and KEY not in o)
    log = [json.loads(x) for x in (d / "logs/zai-glm-5-4.jsonl").read_text(encoding="utf-8").splitlines()]
    ok("every call line has language, English document and file hash; label says trial", all(r["language"] == C.LANGS[r["id"][:2]] and r["english_doc"] == C.en_doc(r["id"]) and r["document_sha256"] == C.LOCKED[r["id"][:6]][1] for r in log if "id" in r)
       and all(r["phase"] == "trial" for r in log) and "TRIAL" in log[0]["label"])
    raw = json.loads((d / "raw/zai-glm-5-4/TE-D01_r1_try1.json").read_bytes()); ok("Telugu text comes back from the raw file unchanged", hidden in json.loads(raw["choices"][0]["message"]["content"])["flaw_description"])
    d, fk, c, o = run("full", script); ok("same command again: nothing sent twice", not fk.sent, fk.sent)
    d, fk, c, o = run("full", {"AR-D03": script["AR-D03"][1:]}, "--retry-refused"); ok("--retry-refused sends only the refused call", fk.sent == ["AR-D03"] and c == 0, o)
    c, o = go(RUN.main, ["--report"], out_dir=D); print("   --- report as shown ---\n" + "\n".join("   " + x for x in o.strip().splitlines()))
    ok("report: 14 usable, the German-language reply is named", "usable 14" in o and "problem 1: NOT ENGLISH" in o and not re.search(r"of 20|score[^s]|total", o.lower()), o)

    section("Cost and stop rules")
    w = {c: T.worst_case(G.MODEL, C.build_prompt(RUN.TEMPLATE, c)) for c in C.CODES}
    ok("worst case counts every UTF-8 byte + 200, and all 16 fit in $3", all(abs(w[c] - ((len(C.build_prompt(RUN.TEMPLATE, c).encode()) + 200) * 1.4e-6 + 32000 * 4.4e-6)) < 1e-12 for c in w) and sum(w.values()) < 3, sum(w.values()))
    G.CAP = 0.40; d, fk, c, o = run("cap", {c: [body(answer([]), 20000, 31000)] for c in C.CODES}); G.CAP = RUN.CAP
    ok("cap: stops before a call that could go over it", c == 1 and len(fk.sent) == 2 and "spending cap" in o, o)
    d, fk, c, o = run("cut", {c: [body("x", finish="length")] for c in C.CODES}); ok("stops at 2 cut-off replies", c == 1 and len(fk.sent) == 2, o)
    d, fk, c, o = run("model", {c: [body(answer([]), model="other")] for c in C.CODES}); n1 = len(fk.sent); d, fk, c2, o = run("model", {}); ok("another model: stops at once, later runs refused", n1 == 1 and c == 1 and c2 == 2 and not fk.sent, o)
    d, fk, c, o = run("time", {G.IDS[0][:6]: [TimeoutError("timed out")]}, "--max-calls", "1"); s1 = R.model_spent(d, G.MODEL); d, fk, c, o = run("time", {}); d2, fk2, c, o = run("time", {}, "--retry-refused")
    ok("timeout: counted at the worst case, never sent again", abs(s1 - w[G.IDS[0][:6]]) < 1e-9 and len(fk.sent) == 15 and not fk2.sent, (s1, len(fk.sent)))
    c, o = go(RUN.main, ["--run"], out_dir=TMP / "x"); ok("--run without --i-approve is refused", c == 2)

    section("Parse step")
    c, o = go(P.main, ["--parse"], d=D); ok("refused without --i-approve", c == 2)
    c, o = go(P.main, ["--parse", "--i-approve"], d=TMP / "cut"); ok("calls never sent: stops, nothing written", c == 2 and not (TMP / "cut/parsed").exists() and "never sent" in o, o)
    c, o = go(P.main, ["--parse", "--i-approve", "--allow-unsent"], d=TMP / "cut"); ok("--allow-unsent: writes them as not_sent", c == 0 and "not_sent" in o, o)
    c, o = go(P.main, ["--parse", "--i-approve"], d=TMP / "time"); ok("a timed-out call becomes a no_answer row; the step carries on", c == 0 and "no_answer 1" in o, o)
    sc = dict(script, **{"DE-D04": [body(answer([f"{S['DE-D04'][0]} - Gemini says this sentence contradicts the other."]))], "AR-D03": script["AR-D03"][1:]}); d, _, _, _ = run("leak", sc); c, o = go(P.main, ["--parse", "--i-approve"], d=d)
    ok("a model name in a judge message: stops, nothing written", c == 2 and not (d / "parsed").exists() and "model name" in o, o)
    shutil.copytree(D, TMP / "rawbad"); f = TMP / "rawbad/raw/zai-glm-5-4/DE-D01_r1_try1.json"; f.write_bytes(f.read_bytes() + b" "); c, o = go(P.main, ["--parse", "--i-approve"], d=TMP / "rawbad"); ok("a changed raw file: stops", c == 2 and "raw file" in o, o)
    c, o = go(P.main, ["--parse", "--i-approve"], d=D); print("\n".join("   " + x for x in o.strip().splitlines()))
    rows = list(csv.DictReader(io.StringIO((D / "parsed/reply_table.csv").read_text(encoding="utf-8")))); by = {r["call_id"][:6]: r for r in rows}
    ok("16 rows: 14 usable, 2 unusable with reasons and blank (not 0) scores", c == 0 and len(rows) == 16 and sum(r["status"] == "usable" for r in rows) == 14 and by["ES-D02"]["status"] == by["AR-D02"]["status"] == "unusable" and by["ES-D02"]["total"] == "" and by["ES-D02"]["reason"], o)
    ne = list(csv.DictReader(io.StringIO((D / "parsed/not_english.csv").read_text(encoding="utf-8")))); ok("not_english.csv holds exactly the German reply", [(x["call_id"], x["verdict"]) for x in ne] == [("DE-D02|r1", "NOT ENGLISH")], ne)
    ji = [json.loads(x) for x in (D / "judge_inputs/judge_inputs_round.jsonl").read_text(encoding="utf-8").splitlines()]
    ok("judge inputs: 14, blind (no language, model or score)", len(ji) == 14 and all(set(x) == {"judge_order", "code", "doc", "n_problems", "problems", "user_sha256"} for x in ji) and not re.search(r"glm|telugu|german|arabic|spanish|\|r1", json.dumps([{k: v for k, v in x.items() if k != "problems"} for x in ji]), re.I))
    c, o = go(P.main, ["--parse", "--i-approve"], d=D); ok("never overwrites", c == 2)
    d, fk, c, o = run("full", script); ok("after the parse step the paid run is closed", c == 2 and not fk.sent)

    section("Judge step (made-up judge answers)")
    V = JU.J.V; V.pause = lambda s: None; V.mc.load_mistral_key = lambda *a: {V.mc.KEY_NAME: KEY}; jreq = []
    code2 = {r["code"]: r["call_id"][:6] for r in rows}
    def lv(k, n): return dict(L1=k > 0, L2=k > 1, L3=k > 2, problem_no=n if k else 0)
    PLAN = {"TE-D01": [(3, 1), (2, 2), (1, 2), (0, 0)], "DE-D01": [(3, 1), (3, 2), (0, 0), (2, 1)], "AR-D01": [(1, 1), (0, 0), (0, 0), (0, 0)]}
    def jopen(req, timeout=None):
        d = json.loads(req.data); jreq.append(d); u = d["messages"][1]["content"]; code = code2[next(x["code"] for x in ji if sha(u.encode()) == x["user_sha256"])]
        if code == "ES-D04": txt = "broken"
        else: txt = json.dumps(dict(flaws=[dict(id=f"F{i}", **lv(*p)) for i, p in enumerate(PLAN.get(code, [(0, 0)] * 4), 1)]))
        return Resp(json.dumps(dict(model=V.MODEL, choices=[dict(finish_reason="stop", message=dict(content=txt))], usage=dict(prompt_tokens=1500, completion_tokens=500, total_tokens=2000))).encode())
    V.OPENER = jopen
    c, o = go(JU.main, ["--run", "--i-approve", "--model", V.MODEL], d=D); ok("run refused before the dry run", c != 0 and not jreq, (c, o))
    c, o = go(JU.main, ["--dry-run"], d=D); ok("dry run: 14 messages built, 0 name leaks, nothing sent, cap $1", c == 0 and "14 built, leak check 0 hits" in o and not jreq and "cap $1" in o, (c, o)); print("   " + next(x for x in o.splitlines() if "[cost]" in x))
    c, o = go(JU.main, ["--run", "--i-approve", "--model", V.MODEL], d=D); ok("run: 14 sent once, 13 usable, answers not shown", c == 0 and len(jreq) == 14 and "usable 13/14" in o and '"L1"' not in o, (c, o))
    eng = next(json.loads(x) for x in (ROOT / "glm54_judging_2026-12-28/judge_runs/glm54/messages.jsonl").read_text(encoding="utf-8").splitlines()[:1]); cfg = V.settings()
    ok("judge model, settings and instructions equal the English GLM 5.4 judging", all(x["model"] == "zai-glm-5-3-flash" and x["messages"][0]["content"] == eng["system"] and x["temperature"] == 0 and x["reasoning_effort"] == "high" and x["max_tokens"] == 65536 for x in jreq))
    u = next(x["messages"][1]["content"] for x in jreq if hidden in x["messages"][1]["content"]); ok("judge sees the English planted flaws + the Telugu quote as written, and no document", "Final configuration of PrepMate terminals will stay at Redmesa" in u and S["TE-D01"][9] not in u)
    ok("judge cap is $1 and its worst case counts bytes", V.CFG["cap_units"] == 100_000_000 and all(V.worst_units(dict(system="", user="త")) - V.worst_units(dict(system="", user="")) == 3 * V.CFG["price_units"]["input_per_token"] for _ in (1,)))

    section("Results")
    c, o = go(RS.main, [], d=D); ok("without --unseal: judge answers stay closed, no result shown", c == 0 and "SEALED" in o and "Mean" not in o and not (D / "out").exists(), o)
    c, o = go(RS.main, ["--unseal", "yes"], d=D); ok("--unseal needs the exact word", c == 2)
    c, o = go(RS.main, ["--unseal", "UNSEAL"], d=D); print("\n".join("   " + x for x in o.strip().splitlines()))
    ok("four separate tables, one for each language", c == 0 and sorted(p.name for p in (D / "out").glob("trial_*.csv")) == ["trial_arabic.csv", "trial_german.csv", "trial_spanish.csv", "trial_telugu.csv"])
    tb = {n: {r["document"]: r for r in csv.DictReader(io.StringIO((D / f"out/trial_{n}.csv").read_text(encoding="utf-8")))} for n in ("telugu", "german", "arabic", "spanish")}
    g = lambda n, k: tuple(tb[n][k][x] for x in ("flaws_found_of_4", "problems_matched", "problems_unmatched", "score_of_20"))
    ok("Telugu DOC-01 by hand: 2 found, 2 matched, 0 unmatched, score 17", g("telugu", "DOC-01") == ("2", "2", "0", "17"), g("telugu", "DOC-01"))
    ok("German DOC-01 by hand: 3 found, 2 matched, 1 unmatched", g("german", "DOC-01")[:3] == ("3", "2", "1"), g("german", "DOC-01"))
    ok("Arabic DOC-01 by hand: level 1 only = 0 found, 1 matched", g("arabic", "DOC-01")[:3] == ("0", "1", "0"), g("arabic", "DOC-01"))
    ok("unusable reply and unusable judge answer are blank, not 0", g("spanish", "DOC-02") == ("", "", "", "") and g("spanish", "DOC-04")[:3] == ("", "", "") and tb["spanish"]["DOC-04"]["status"] == "usable, NOT JUDGED")
    ok("totals by hand: Telugu 2 of 16; Spanish 0 of 8 and 0 of 16", "2 of 16 (12%) without" in o and "0 of 8 (0%) without unusable or unjudged replies; 0 of 16 (0%)" in o, o)
    ok("both warnings are at the top", all(h in o for h in RS.HEAD))
    c, o = go(RS.main, ["--unseal", "UNSEAL"], d=D); ok("never overwrites", c == 2)
    shutil.copytree(D, TMP / "res"); shutil.rmtree(TMP / "res/out"); f = TMP / "res/parsed/reply_table.csv"; f.write_bytes(f.read_bytes().replace(b",17,", b",18,", 1)); c, o = go(RS.main, [], d=TMP / "res"); ok("a changed table: stops", c == 2 and "changed" in o, o)

else:
    section("Copied-sentence check")
    cc = lambda code, p: C.copied_check([p], C.doc_text(code))[0]
    for a, b, n in (("„", "“", "German „ “"), ("„", "”", "German „ ”"), ("»", "«", "German » «"), ("‚", "‘", "single ‚ ‘"), ('"', '"', "straight"), ("“", "”", "English")):
        ok(f"quote marks {n}: exact", cc("DE-D01", f"{a}{de}{b} - {E1}")["exact"])
    r = T.copied_check.__globals__; x = cc("TE-D01", f"{hidden.replace(chr(0x200c), '')} - {E1}"); ok("Telugu copied without its hidden characters: found, not exact", x["found"] and not x["exact"], x)
    z = next(s for c in ("AR-D02", "AR-D04") for s in S[c] if "\u200b" in s); zc = "AR-D02" if z in S["AR-D02"] else "AR-D04"; x = cc(zc, f"{z.replace(chr(0x200b), '')} - {E1}"); ok("Arabic copied without its zero-width space: found, not exact", x["found"] and not x["exact"], x)
    x = cc("AR-D01", f"\u202b{S['AR-D01'][1]}\u202c - {E1}"); ok("Arabic with added direction marks: found, not exact", x["found"] and not x["exact"], x)
    nb = next(s for s in S["ES-D04"] if "\u00a0" in s); x = cc("ES-D04", f"{nb.replace(chr(0xa0), ' ')} - {E1}"); ok("Spanish no-break space copied as a normal space: found, not exact", x["found"] and not x["exact"], x)
    ok("a sentence with one changed number is NOT found", not cc("DE-D01", f"„{next(s for s in S['DE-D01'] if '56,1' in s).replace('56,1', '56,2')}“ - {E1}")["found"])
    ok("a sentence of another document is NOT found", not cc("DE-D01", f"{S['DE-D02'][0]} - {E1}")["found"])
    ok("every sentence of all 16 files is found exactly", all(cc(c, f"{s} - {E1}")["exact"] for c in C.CODES for s in S[c]))

    section("Reply-language check")
    L = lambda code, p: C.problem_language(p, C.doc_text(code))[0]
    ok("all sentences of all 16 files + English explanation = English", all(L(c, f"{s} - {e}") == "English" for c in C.CODES for s in S[c] for e in (E1, E2)))
    other = {c: [s for s in S[c[:5] + ("2" if c[5] != "2" else "3")] if len(s.split()) >= 12 or c[:2] in ("TE", "AR")] for c in C.CODES}
    for l, name in C.LANGS.items():
        t = [L(c, f"{S[c][0]} - {e}") for c in C.CODES if c[:2] == l for e in other[c]]; ok(f"explanation in {name}: {t.count('NOT ENGLISH')} of {len(t)} caught, none called English", t.count("English") == 0, t)
    ok("English explanation naming a foreign word = English", L("TE-D01", f'{S["TE-D01"][0]} - The word "తగ్గి" is wrong, because the figures show an increase.') == "English")
    ok("a sentence with no explanation = too short to judge", L("DE-D01", de + " -") == "too short to judge")
    real_n, real_bad = 0, []
    for x in map(json.loads, (ROOT / "glm54_judging_2026-12-28/parsed/parsed_round.jsonl").read_text(encoding="utf-8").splitlines()):
        doc = en[x["doc"]].replace("\r\n", "\n"); v = C.language_check(x["problems"], doc); real_n += len(v["items"]); real_bad += [(x["doc"], i) for i in v["items"] if i["verdict"] != "English"]
    nf, nb2 = [i for i in real_bad if i[1]["verdict"] == "NOT ENGLISH"], [i for i in real_bad if i[1]["verdict"] != "NOT ENGLISH"]
    ok(f"the {real_n} real English GLM problems: {len(nf)} false alarms, {len(nb2)} 'too short to judge'", len(nf) == 0 and len(nb2) <= 0.02 * real_n, real_bad[:5])

section("Safety")
ok("no forbidden file was opened (.env, other judge answers, writes outside tests/_tmp_*)", not bad_open, bad_open)
src = "".join((H / f"{n}.py").read_text(encoding="utf-8") for n in ("trial_parse", "trial_judge", "trial_results", "trial_run", "trial_common")); ok("no script names the main results folders", "results_glm54" not in src and "results_2026" not in src)
shutil.rmtree(TMP); print(f"\n{sum(RES)} of {len(RES)} tests passed" + ("" if all(RES) else " - FAILED")); sys.exit(0 if all(RES) else 1)
