"""Offline tests for compare_hand24.py. The judge answers here are MADE UP; the real judge file is only hashed, never read as data.
The real sheets and messages are used for the input checks. Network blocked. Works in tests/_tmp/ (made and removed here).
Run from handcheck_compare_2026-12-26/: python -I -X utf8 tests/test_compare_hand24.py"""
import sys
sys.dont_write_bytecode = True
import builtins, contextlib, hashlib, importlib.util, io, json, random, re, shutil, socket, traceback, zipfile
from pathlib import Path
HC = Path(__file__).resolve().parent.parent; TMP = HC / "tests" / "_tmp"
def _no(*a, **k): raise RuntimeError("network blocked in tests")
socket.socket = _no
sha = lambda b: hashlib.sha256(b).hexdigest()
RES = []
def check(n, c, d=""):
    RES.append(bool(c)); print(f"[{'PASS' if c else 'FAIL'}] {n}" + (f"  ({str(d)[:500]})" if not c and d != "" else ""))
sp = importlib.util.spec_from_file_location("ch", HC / "compare_hand24.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir()
OPENED = []
_rb = Path.read_bytes
def spy(self): OPENED.append(str(self)); return _rb(self)
Path.read_bytes = spy

def go(argv=("--unseal", "UNSEAL"), **kw):
    s = io.StringIO()
    with contextlib.redirect_stdout(s), contextlib.redirect_stderr(s):
        try: c = P.run(list(argv), **kw)
        except SystemExit as e: c = e.code
    return c, s.getvalue()

rows, nprob = P.prepare(P.REAL_INPUTS)
codes = list(dict.fromkeys(r["code"] for r in rows))

def world(name, level_of, edit=None):
    """Made-up judge file: the 23 replies with the wanted levels, P-ZDVF unusable, and other replies holding a secret."""
    recs = []
    for c in codes:
        fl = []
        for r in (x for x in rows if x["code"] == c):
            lv = level_of(r); fl.append(dict(id=r["label"], L1=lv >= 1, L2=lv >= 2, L3=lv >= 3, problem_no=int(lv > 0)))
        random.Random(c).shuffle(fl)
        recs.append(dict(model=P.JUDGE, set="x", code=c, status="ok", model_returned=P.JUDGE, reply=json.dumps({"flaws": fl})))
    recs.append(dict(model=P.JUDGE, set="x", code=P.LEFT_OUT, status="invalid_json", model_returned=P.JUDGE, reply="SECRET"))
    recs += [dict(model=P.JUDGE, set="x", code=f"Z-{i:04d}", status="ok", model_returned=P.JUDGE, reply="SECRET " + codes[0]) for i in range(20)]
    if edit: edit(recs)
    random.Random(1).shuffle(recs)
    b = "".join(json.dumps(r) + "\n" for r in recs).encode(); p = TMP / (name + ".jsonl"); p.write_bytes(b)
    return dict(answers=(p, sha(b)), out_dir=TMP / ("out_" + name))

try:
    check("real judge file has the pinned hash (hashed only)", sha(_rb(P.ANSWERS[0])) == P.ANSWERS[1])
    check("23 replies, 92 flaws, 32 locked before in 8 replies", (len(codes), len(rows), sum(r["early"] for r in rows), len({r["code"] for r in rows if r["early"]})) == (23, 92, 32, 8))
    check("P-ZDVF is not compared", P.LEFT_OUT not in codes)
    OPENED.clear(); c, o = go((), out_dir=TMP / "o0")
    check("without --unseal: exit 0, SEALED, nothing written", c == 0 and "SEALED" in o and not (TMP / "o0").exists(), o)
    check("without --unseal: judge file and code key not opened", not any("calls.jsonl" in x or "code_key" in x for x in OPENED))
    OPENED.clear(); c, o = go(("--unseal", "yes"), out_dir=TMP / "o0"); check("wrong unseal word: refused, nothing opened", c == 2 and not OPENED, o)

    w = world("same", lambda r: r["hand"]); OPENED.clear(); c, o = go(**w)
    check("judge = hand: kappa 1.000, PASS, 0 disagreements", c == 0 and "kappa: 1.000" in o and " PASS" in o and "level): 0" in o, o)
    check("unsealed run never opens the code key or .env", not any("code_key" in x or ".env" in x for x in OPENED))
    c, o = go(**w); check("second run refused, out/ exists", c == 2 and "already exists" in o, o)

    for seed in (1, 2, 3):                               # expected values worked out here, apart from the script
        rng = random.Random(seed); lv = {(r["code"], r["flaw"]): r["hand"] if rng.random() > .15 * seed else rng.randrange(4) for r in rows}
        w = world(f"r{seed}", lambda r: lv[(r["code"], r["flaw"])]); c, o = go(**w)
        def stats(rs, n):
            h = [r["hand"] >= n for r in rs]; j = [lv[(r["code"], r["flaw"])] >= n for r in rs]; N = len(rs)
            ag = sum(x == y for x, y in zip(h, j)); pe = sum(h) * sum(j) + (N - sum(h)) * (N - sum(j))
            return ag, N, (N * ag - pe) / (N * N - pe)
        S = {n: stats(rows, n) for n in (1, 2, 3)}; E = stats([r for r in rows if r["early"]], 2)
        check(f"seed {seed}: L1, L2, L3 agreement", all(f"L{n}: agree {S[n][0]} of 92 =" in o for n in S), o)
        check(f"seed {seed}: L2 kappa and verdict", f"L2 kappa: {S[2][2]:.3f} " in o and (("NOT PASSED" in o) == (S[2][2] < .70)), o)
        check(f"seed {seed}: L2 for the locked marks", f"L2: agree {E[0]} of 32 =" in o and f", kappa {E[2]:.3f}" in o, o)
        want = {(r["code"], r["flaw"], str(r["hand"]), str(lv[(r["code"], r["flaw"])])) for r in rows if r["hand"] != lv[(r["code"], r["flaw"])]}
        got = re.findall(r"^  (P-\w{4})  (\S+)  hand (\d)  judge (\d)", o, re.M)
        check(f"seed {seed}: every disagreement, once", set(got) == want and len(got) == len(want), (got, want))
        alltext = o + "".join(p.read_text("utf-8") for p in w["out_dir"].iterdir())
        check(f"seed {seed}: no model name, no other reply, no secret on screen or in files", not re.search(r"SECRET|Z-\d{4}|gemini|qwen|mistral|nano|flash|DOC-", alltext, re.I), alltext)
    c, o = go(**world("zero", lambda r: 0)); check("judge all 0: kappa 0 and NOT PASSED", c == 0 and "NOT PASSED" in o, o)

    def bad(name, edit):
        w = world(name, lambda r: r["hand"], edit); c, o = go(**w); return c == 2 and "no result" in o and not w["out_dir"].exists() and "SECRET" not in o and "P-" not in o
    first = lambda recs: next(r for r in recs if r["code"] == codes[0])
    check("stops: missing reply", bad("m1", lambda x: x.remove(first(x))))
    check("stops: reply twice", bad("m2", lambda x: x.append(dict(first(x)))))
    check("stops: unusable status", bad("m3", lambda x: first(x).update(status="invalid_json")))
    check("stops: other judge model", bad("m4", lambda x: first(x).update(model_returned="other")))
    check("stops: broken answer", bad("m5", lambda x: first(x).update(reply="{SECRET")))
    w = world("m6", lambda r: r["hand"]); w["answers"] = (w["answers"][0], "0" * 64); c, o = go(**w); check("stops: judge file hash differs", c == 2 and "hash differs" in o, o)

    def sheet(name, frm, to):                            # changes one mark in a copy of the final sheet
        src = P.REAL_INPUTS["final"][0]; p = TMP / (name + ".xlsx")
        with zipfile.ZipFile(src) as a, zipfile.ZipFile(p, "w") as b:
            for i in a.namelist():
                d = a.read(i)
                if i == "xl/worksheets/sheet1.xml": d, n = re.subn(frm, to, d, count=1); assert n == 1
                b.writestr(i, d)
        return dict(P.REAL_INPUTS, final=(p, sha(_rb(p))))
    first_row = P.read_marks(P.REAL_INPUTS["final"][0])[0]; last_row = P.read_marks(P.REAL_INPUTS["final"][0])[-1]
    cell = lambda r: rb'(<c r="F%d"[^>]*>)<v>\d</v>' % r[0]
    for n, r, to, msg in (("blank", last_row, rb"\1", "96 of 96"), ("four", last_row, rb"\1<v>4</v>", "not 0, 1, 2 or 3"), ("half", last_row, rb"\1<v>1.5</v>", "not 0, 1, 2 or 3"),
                          ("changed", first_row, rb"\1<v>%d</v>" % ((first_row[3] + 1) % 4), "were changed")):
        c, o = go((), inputs=sheet(n, cell(r), to), out_dir=TMP / "o9"); check(f"stops: mark {n}", c == 2 and msg in o, o)
except Exception:
    traceback.print_exc(); RES.append(False)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print(f"{sum(RES)}/{len(RES)}"); sys.exit(0 if all(RES) else 1)
