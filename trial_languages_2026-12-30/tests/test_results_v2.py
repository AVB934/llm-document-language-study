"""Offline tests of build_handmark_trial14.py and trial_results_v2.py with made-up replies, judge answers and marks. Real judge answers cannot be
opened; files are written only in tests/_tmp_v2/ (removed at the end).  python -I -B -X utf8 tests/test_results_v2.py"""
import builtins, contextlib, csv, hashlib, importlib.util, io, json, os, re, shutil, socket, sys, zipfile
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent.parent; ROOT, TMP = H.parent, H / "tests" / "_tmp_v2"
shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir(); norm = lambda p: os.path.normcase(os.path.abspath(p)); bad = []
def guard(real):
    def f(file, mode="r", *a, **k):
        if isinstance(file, (str, os.PathLike)):
            p, t = norm(file), norm(TMP)
            if p.endswith(".env") or (p.endswith("calls.jsonl") and not p.startswith(t)) or (set(mode) & set("wax+") and not p.startswith(t)):
                bad.append(p); raise RuntimeError("forbidden file")
        return real(file, mode, *a, **k)
    return f
builtins.open = guard(builtins.open); io.open = guard(io.open)
def no(*a, **k): raise OSError("network blocked")
socket.socket.connect = no; socket.create_connection = no
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
V = load("v2", H / "trial_results_v2.py"); B = load("bh", H / "handcheck_trial14" / "build_handmark_trial14.py"); sha = V.sha; RES = []
def ok(n, c, d=""): RES.append(bool(c)); print("PASS" if c else "FAIL", n, "" if c else "<-- " + str(d)[-900:])
def go(f, *a, **k):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): c = f(*a, **k)
    return c, o.getvalue()
FL = V.jsonl(V.O.pinned("flaws")); by = {}
for f in FL: by.setdefault(f["doc"], []).append(f)
DOCS, LANGS = V.DOCS, V.LANGS
tab = lambda head, rows: (",".join(head) + "\n" + "".join(",".join(str(r.get(h, "")) for h in head) + "\n" for r in rows)).encode()
jl = lambda xs: "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in xs).encode()
def answer(levels):   # levels: 4 x (level 0-3, problem number)
    return json.dumps(dict(flaws=[dict(id=f"F{i}", L1=k > 0, L2=k > 1, L3=k > 2, problem_no=n if k else 0) for i, (k, n) in enumerate(levels, 1)]))
Z = [(0, 0)] * 4
PLAN = {("Telugu", "DOC-01"): [(3, 1), (2, 2), (1, 2), (0, 0)], ("Telugu", "DOC-03"): [(0, 0), (0, 0), (0, 0), (3, 1)], ("German", "DOC-02"): [(2, 1), (2, 1), (2, 1), (2, 1)]}
def make(name, unjudged=(), marks=None, lock=True):
    d = TMP / name; rows, ji, msg, calls, k = [], [], [], [], 0
    for L in LANGS:
        for x in DOCS:
            k += 1; c = f"L-T{k:03d}"; cut = L == "Telugu" and x in ("DOC-02", "DOC-04")
            rows.append({**dict(code=c, language=L, doc=x, status="unusable" if cut else "usable"), **({} if cut else {**{p: 3 for p in V.O.PARTS}, "total": 10 + k, "n_problems": 3, "copied_found": 3, "reply_language": "English"})})
            if cut: continue
            u = "\n\n".join(f"F{i}\nCHANGED SENTENCE: {f['changed_sentence']}" for i, f in enumerate(by[x], 1)); s = sha(u.encode())
            ji.append(dict(code=c, doc=x, n_problems=3, problems=[f"Made-up quote {j} - made-up reason." for j in (1, 2, 3)], user_sha256=s)); msg.append(dict(code=c, user=u))
            calls.append(dict(code=c, status="failed" if (L, x) in unjudged else "ok", user_sha256=s, reply=answer(PLAN.get((L, x), Z))))
    fs = {"parsed/reply_table.csv": tab(["code", "language", "doc", "status", "total", *V.O.PARTS, "n_problems", "copied_found", "reply_language"], rows), "judge_inputs/judge_inputs_round.jsonl": jl(ji)}
    fs["parsed/hashes.csv"] = tab(["file", "sha256"], [dict(file=f, sha256=sha(b)) for f, b in fs.items()])
    fs["judge_runs/trial/messages.jsonl"], fs["judge_runs/trial/calls.jsonl"] = jl(msg), jl(calls)
    for f, b in fs.items(): (d / f).parent.mkdir(parents=True, exist_ok=True); (d / f).write_bytes(b)
    (d / "handcheck_trial14").mkdir(); c, o = go(B.run, ["--build", "--i-approve"], trial=d, out_dir=d / "handcheck_trial14"); assert c == 0, o
    lang = {r["code"]: (r["language"], r["doc"]) for r in rows}; n = [0]
    blank = (d / "handcheck_trial14" / B.SHEET).read_bytes(); out = io.BytesIO()
    order = [(r["code"], i) for r in csv.DictReader(io.StringIO((d / "handcheck_trial14" / B.ORDER).read_text())) for i in range(4)]
    def fill(m):
        c, i = order[n[0]]; n[0] += 1; return f'<c r="{m.group(1)}" s="8"><v>{(marks or (lambda k, i: PLAN.get(k, Z)[i][0]))(lang[c], i)}</v></c>'
    with zipfile.ZipFile(io.BytesIO(blank)) as a, zipfile.ZipFile(out, "w") as b:
        for i in a.infolist():
            t = a.read(i); b.writestr(i.filename, re.sub(r'<c r="(F\d+)" s="8"/>', fill, t.decode()).encode() if i.filename.endswith("sheet1.xml") else t)
    (d / "handcheck_trial14/marked.xlsx").write_bytes(out.getvalue())
    if lock: (d / "handcheck_trial14/hashes_locked_trial14.csv").write_bytes(tab(["file", "locked_utc", "boxes", "boxes_filled_0_to_3", "sha256"], [dict(file="marked.xlsx", locked_utc="x", boxes=56, boxes_filled_0_to_3=56, sha256=sha(out.getvalue()))]))
    return d, dict(judge_sha=sha(fs["judge_runs/trial/calls.jsonl"]), messages_sha=sha(fs["judge_runs/trial/messages.jsonl"])), o
# made-up English: 5 replies a document; in DOC-01 flaw 1 is found in all 5, flaw 2 in 2; in DOC-02 flaw 3 in 1
e = TMP / "eng"; e.mkdir(); er, ej, ec, k = [], [], [], 0
for x in (*DOCS, "DOC-05"):
    for n in range(5):
        k += 1; c = f"V-E{k:03d}"; lv = list(Z)
        if x == "DOC-01": lv[0] = (3, 1); lv[1] = (2, 2) if n < 2 else (0, 0)
        if x == "DOC-02" and n == 0: lv[2] = (2, 4)
        if x == "DOC-05": lv = [(3, 1)] * 4
        er.append(dict(code=c, doc=x, judge_input="yes", total=15 if x != "DOC-05" else 1, n_problems=4)); ej.append(dict(code=c, doc=x, n_problems=4, problems=["p"] * 4, user_sha256=c)); ec.append(dict(code=c, status="ok", user_sha256=c, reply=answer(lv)))
want = {by["DOC-01"][0]["flaw_id"]: 5, by["DOC-01"][1]["flaw_id"]: 2, by["DOC-02"][2]["flaw_id"]: 1}
pf = lambda w: tab(["doc", "flaw_id", "glm54_of_5"], [dict(doc=f["doc"], flaw_id=f["flaw_id"], glm54_of_5=w.get(f["flaw_id"], 0)) for f in FL])
def eng(w=want):
    r = {}
    for n, f, b in (("table", "t.csv", tab(["code", "doc", "judge_input", "total", "n_problems"], er)), ("replies", "r.jsonl", jl(ej)), ("answers", "calls.jsonl", jl(ec)), ("per_flaw", "p.csv", pf(w))):
        (e / f).write_bytes(b); r[n] = (e / f, sha(b))
    return r
# English marks: first reply of each document; the same as the judge except DOC-01 flaw 1 (marked 1)
EH = {(r["code"], f["flaw_id"]): (1 if i == 0 and x == "DOC-01" else 2 if i == 1 and x == "DOC-01" else 2 if i == 2 and x == "DOC-02" else 0) for x in DOCS for r in [next(r for r in er if r["doc"] == x)] for i, f in enumerate(by[x])}
def res(d, kw, *a, **k): return go(V.main, list(a), d=d, eng=k.get("eng") or eng(), ehand=EH, **kw)
U = ("--unseal", "UNSEAL")
def summary(d): r = list(csv.reader(io.StringIO((d / "out/summary.csv").read_text(encoding="utf-8")))); return {g: {x[0]: x[i] for x in r[1:]} for i, g in enumerate(r[0]) if i}

print("== Marking sheet")
d, kw, o = make("a"); hd = d / "handcheck_trial14"; x = zipfile.ZipFile(hd / B.SHEET); ss = x.read("xl/sharedStrings.xml").decode()
hs = re.findall(r">([A-Z]+)   \|   REPLY (\d+) of 14:  (L-\w+)   \((DOC-\d\d)\)<", ss)
ok("14 replies in the order Telugu 2, German 4, Arabic 4, Spanish 4, documents in order", [(h[0], h[3]) for h in hs] == [("TELUGU", "DOC-01"), ("TELUGU", "DOC-03")] + [(l, y) for l in ("GERMAN", "ARABIC", "SPANISH") for y in DOCS], hs)
ok("no score, judge level or model name on the sheet", not re.search(r"glm|mistral|\bL2\b|score", ss, re.I))
boxes = len(re.findall(r'<c r="F\d+" s="8"/>', x.read("xl/worksheets/sheet1.xml").decode())); x.close()
ok("56 empty mark boxes", boxes == 56)
ok("never overwrites", go(B.run, ["--build", "--i-approve"], trial=d, out_dir=hd)[0] == 2)
print("\n== Results")
c, o = res(d, kw); ok("without --unseal: checks only, nothing shown", c == 0 and "SEALED" in o and "Recall" not in o and "locked: 56 of 56" in o and not (d / "out").exists(), o)
c, o = res(d, kw, *U); print("   " + o.replace("\n", "\n   ")); s = summary(d) if c == 0 else {}
g = lambda n, *f: tuple(s[n][y] for y in f); M = ("Usable replies", "Left out (cut off)", "Mean score (of 20)", "Flaws found", "Recall", "Problems listed", "Problems matched", "Precision", "F1")
ok("Telugu by hand: 3 of 8, not of 16 (cut-offs left out); P 3/6, R 3/8, F1 42.9%", g("Telugu", *M) == ("2", "2", "12.00", "3 of 8", "37.5%", "6", "3", "50.0%", "42.9%"), s.get("Telugu"))
ok("German by hand: 4 flaws on one problem = 4 found, 1 matched", g("German", *M) == ("4", "0", "16.50", "4 of 16", "25.0%", "12", "1", "8.3%", "12.5%"), s["German"])
ok("Arabic: nothing found = 0 of 16 and F1 0", g("Arabic", "Flaws found", "Precision", "F1") == ("0 of 16", "0.0%", "0.0%"))
ok("English by hand: 20 replies, 8 of 80; DOC-05 not used", g("English", *M) == ("20", "0", "15.00", "8 of 80", "10.0%", "80", "8", "10.0%", "10.0%"), s["English"])
ok("English on Telugu's documents only: 10 replies, 7 of 40", g("English, only 01/03", "Usable replies", "Flaws found") == ("10", "7 of 40"))
ok("by type: Telugu S1-S4, English S1-S4", g("Telugu", *(f"Found S{i}" for i in "1234")) == ("1 of 2", "1 of 2", "0 of 2", "1 of 2") and g("English", *(f"Found S{i}" for i in "1234")) == ("5 of 20", "2 of 20", "1 of 20", "0 of 20"), s)
ok("by document: Telugu cut-offs show '-', not 0", g("Telugu", *(f"Found {y}" for y in DOCS)) == ("2 of 4", "-", "1 of 4", "-"))
ok("agreement: Telugu 8 of 8, kappa 1; Arabic kappa not defined", g("Telugu", "Judge agrees with you", "Kappa (level 2)") == ("8 of 8", "1.000") and g("Arabic", "Kappa (level 2)") == ("not defined",))
ok("agreement: English 15 of 16, one only the judge found", g("English", "Judge agrees with you", "Only judge: found", "Only you: found") == ("15 of 16", "1", "0"), s["English"])
ok("one table for each language is written", all((d / "out" / f"trial_{l.lower()}.csv").is_file() for l in LANGS))
bd = list(csv.DictReader(io.StringIO((d / "out/by_document.csv").read_text()))); t2 = next(r for r in bd if (r["group"], r["document"]) == ("Telugu", "DOC-02"))
ok("by_document.csv: a cut-off is blank, not 0", (t2["mean_score"], t2["flaws_found"], t2["left_out"]) == ("", "", "1"), t2)
ok("never overwrites", res(d, kw, *U)[0] == 2)
d, kw, _ = make("b", marks=lambda k, i: 0 if k == ("Telugu", "DOC-01") else PLAN.get(k, Z)[i][0]); c, o = res(d, kw, *U); s = summary(d)
ok("your marks differ in Telugu: 6 of 8, 2 only judge; the found figures stay the judge's", g("Telugu", "Judge agrees with you", "Only judge: found", "Found, your marks", "Flaws found") == ("6 of 8", "2", "1 of 8", "3 of 8"), s["Telugu"])
d, kw, _ = make("c", unjudged={("German", "DOC-02")}); c, o = res(d, kw, *U); s = summary(d)
ok("a reply without a usable judge answer is left out too, and shown", g("German", "Usable, not judged", "Flaws found") == ("1", "0 of 12"), s["German"])
print("\n== Pass rule")
ok("0.70 and more = confirmed; 0.6999, 0.6999999 and 'not defined' = not confirmed", [V.verdict(k) for k in (0.70, 1.0, 0.6999, 0.6999999, 0.0, float("nan"))] == [V.YES] * 2 + [V.NO] * 4)
lab = lambda d: {n.name: {r["judge_check_trial"] for r in csv.DictReader(io.StringIO(n.read_text(encoding="utf-8")))} for n in (d / "out").glob("*.csv") if n.name != "hashes.csv"}
t = (TMP / "a/out/results.txt").read_text(encoding="utf-8"); ok("kappa 1.000 on 56: confirmed, at the top and on every row of all 7 tables", "JUDGE CHECK: JUDGE CONFIRMED" in t.split("READ WITH")[0] and "all 56 marked flaws: 1.000" in t and len(lab(TMP / "a")) == 7 and all(v == {V.YES} for v in lab(TMP / "a").values()), lab(TMP / "a"))
d, kw, _ = make("h", marks=lambda k, i: PLAN.get(k, Z)[i][0] if k[0] == "Telugu" else 0); c, o = res(d, kw, *U); s = summary(d)      # hand 3, judge 7, both 3: kappa 0.568
ok("overall 0.568: not confirmed everywhere, although Telugu alone has kappa 1.000", "NOT CONFIRMED FOR TRANSLATED DOCUMENTS" in o and "flaws: 0.568" in o and all(v == {V.NO} for v in lab(d).values()) and s["Telugu"]["Kappa (level 2)"] == "1.000", o)
d, kw, _ = make("i"); real = V.RULE; V.RULE = (real[0], "0"); r = res(d, kw, *U); V.RULE = real; ok("changed rule file: stops", r[0] == 2 and "no result shown" in r[1] and not (d / "out").exists())
print("\n== Refusals")
no_out = lambda d, r: r[0] == 2 and "no result shown" in r[1] and not (d / "out").exists()
d, kw, _ = make("d", lock=False); ok("marks not locked: --unseal refused", no_out(d, res(d, kw, *U)))
d, kw, _ = make("e"); (d / "handcheck_trial14/marked.xlsx").write_bytes(b"x"); ok("sheet changed after locking: stops", no_out(d, res(d, kw, *U)))
d, kw, _ = make("f", marks=lambda k, i: 7); ok("a mark of 7: stops", no_out(d, res(d, kw, *U)))
d, kw, _ = make("g"); ok("changed judge file: stops", no_out(d, res(d, dict(kw, judge_sha="0"), *U)))
ok("English counts differ from the saved results: stops", no_out(d, res(d, kw, *U, eng=eng({}))))
ok("wrong unseal word: stops", go(V.main, ["--unseal", "yes"], d=d)[0] == 2)
ok("no real judge answer, .env or outside write", not bad, bad)
print(f"\n{sum(RES)} of {len(RES)} tests passed"); shutil.rmtree(TMP); sys.exit(sum(RES) != len(RES))
