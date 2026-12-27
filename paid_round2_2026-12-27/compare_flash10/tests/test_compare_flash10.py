"""Offline tests of compare_flash10.py. Hand marks and judge answers are MADE UP; the real judge file, marking key and .env cannot be opened
here. The real sheet is used once, without --unseal (checks only). Network blocked. Works in tests/_tmp/ (removed at the end)."""
import builtins, contextlib, csv, hashlib, importlib.util, io, json, os, random, shutil, socket, sys, zipfile
from pathlib import Path
sys.dont_write_bytecode = True
HC = Path(__file__).resolve().parent.parent; ROUND, TMP = HC.parent, HC / "tests" / "_tmp"
FORBID = {os.path.normcase(str(p)) for p in (ROUND / "judge_runs/round2/calls.jsonl", ROUND / "judge_runs/spend_log.jsonl", ROUND / "handcheck_flash10/handcheck_flash10_pick.csv", ROUND / "parsed/code_key_round.csv", ROUND.parent / ".env")}
bad = []
def guard(real):
    def f(file, mode="r", *a, **k):
        if isinstance(file, (str, os.PathLike)):
            p = os.path.normcase(os.path.abspath(file))
            if p in FORBID or (set(mode) & set("wax+") and not p.startswith(os.path.normcase(str(TMP)))): bad.append(p); raise RuntimeError("forbidden file")
        return real(file, mode, *a, **k)
    return f
def no_net(*a, **k): raise OSError("network blocked")
TMP.mkdir(); builtins.open = guard(builtins.open); io.open = guard(io.open); socket.socket.connect = no_net; socket.getaddrinfo = no_net
sp = importlib.util.spec_from_file_location("cf", HC / "compare_flash10.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
RES = []; sha = lambda b: hashlib.sha256(b).hexdigest()
def check(n, c, d=""): RES.append(bool(c)); print("PASS" if c else "FAIL", n, "" if c else f"<-- {str(d)[-600:]}")
def go(*argv, **kw):
    o = io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o):
        try: c = P.run(list(argv), **kw)
        except SystemExit as e: c = e.code
    return c, o.getvalue()
FL = {}
for f in P.H.jsonl(P.INPUTS["flaws"][0].read_bytes()): FL.setdefault(f["doc"], []).append((f["flaw_id"], f["changed_sentence"]))
def sheet(path, marks):
    ss, rows = [], []
    def s(t): ss.append(t); return len(ss) - 1
    for i, (c, f, m) in enumerate(marks, 5):
        rows.append(f'<row r="{i}"><c r="A{i}" t="s"><v>{s(c)}</v></c><c r="B{i}" t="s"><v>{s(f)}</v></c><c r="F{i}">' + ("" if m is None else f"<v>{m}</v>") + "</c></row>")
    n = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/sharedStrings.xml", f"<sst {n}>" + "".join(f"<si><t>{t}</t></si>" for t in ss) + "</sst>"); z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {n}><sheetData>{''.join(rows)}</sheetData></worksheet>")
def world(name, pairs, marks_edit=None, call_edit=None):
    """pairs: 40 (hand mark, judge level)"""
    d = TMP / name; d.mkdir(); docs = sorted(FL)[:12]; codes = [f"Q-AB{i:02d}" for i in range(12)]; marks, calls, reps, msgs, k = [], [], [], [], 0
    for n, (c, doc) in enumerate(zip(codes, docs)):
        fl = FL[doc][:]; random.Random(n).shuffle(fl); items = []
        for lab, (fid, sent) in zip(("F1", "F2", "F3", "F4"), fl):
            h, j = pairs[k] if n < 10 else (0, 3); k += n < 10
            if n < 10: marks.append((c, fid, h))
            items.append(dict(id=lab, L1=j >= 1, L2=j >= 2, L3=j >= 3, problem_no=1 if j else 0))
        reps.append(dict(code=c, doc=doc, n_problems=2, problems=["a", "b"]))
        msgs.append(dict(code=c, user="\n".join(f"{lab}\nCHANGED SENTENCE: {s}\nx" for lab, (_, s) in zip(("F1", "F2", "F3", "F4"), fl))))
        calls.append(dict(code=c, status="ok", model_returned="zai-glm-5-3-flash", reply=json.dumps({"flaws": items}), note="SECRET"))
    if marks_edit: marks_edit(marks)
    if call_edit: call_edit(calls)
    sheet(d / "s.xlsx", marks)
    for f, x in (("r", reps), ("m", msgs), ("c", calls)): (d / f).write_text("".join(json.dumps(i) + "\n" for i in x), encoding="utf-8")
    pin = lambda f: (d / f, sha((d / f).read_bytes()))
    return dict(inputs={"sheet": pin("s.xlsx"), "replies": pin("r"), "flaws": P.INPUTS["flaws"], "messages": pin("m")}, answers=pin("c"), out_dir=d / "out")
def kap(pairs, n):                                        # a different formula from the script's
    a = sum(h >= n and j >= n for h, j in pairs); b = sum(h >= n > j for h, j in pairs); c = sum(j >= n > h for h, j in pairs); d = len(pairs) - a - b - c
    return 2 * (a * d - b * c) / ((a + b) * (b + d) + (a + c) * (c + d)), a + d, b, c
GO = ("--unseal", "UNSEAL")
rng = random.Random(5); good = [(h, h) for h in (0, 1, 2, 3) * 10]; good[0] = (0, 2); good[3] = (3, 1); good[2] = (2, 3); good[5] = (1, 0); rng.shuffle(good)
w = world("good", good); c, o = go(**w)
check("without --unseal: SEALED, nothing written", c == 0 and "SEALED" in o and "kappa" not in o and not w["out_dir"].exists(), o)
c, o = go("--unseal", "yes", **w); check("wrong unseal word refused", c == 2 and not w["out_dir"].exists())
c, o = go(*GO, **w); S = {r["level"]: r for r in csv.DictReader((w["out_dir"] / "summary.csv").open())}
check("L1, L2, L3: agreement, one-sided counts and kappa equal a separate calculation", c == 0 and all((lambda e: abs(float(S[f"L{n}"]["kappa"]) - e[0]) < 6e-5 and [int(S[f"L{n}"][x]) for x in ("agree", "hand_only", "judge_only")] == list(e[1:]))(kap(good, n)) for n in (1, 2, 3)), o)
check("kappa shown for all three levels", all(f"{kap(good, n)[0]:.3f}" in o for n in (1, 2, 3)), o)
check("kappa 0.900 at L2: PASS", "L2 kappa 0.900: PASS" in o, o)
check("judge higher 2, lower 2, equal 36", "Judge higher: 2" in o and "Judge lower:  2" in o and "Equal:        36" in o, o)
check("table of mark against level adds up to 40", sum(int(x) for ln in o.splitlines() if ln.startswith("hand ") for x in ln.split()[2:]) == 40, o)
D = list(csv.DictReader((w["out_dir"] / "disagreements.csv").open())); check("4 disagreements, the right pairs, 2 of them at L2", sorted((int(r["hand_mark"]), int(r["judge_level"])) for r in D) == [(0, 2), (1, 0), (2, 3), (3, 1)] and o.count("L2 DIFFERS") == 2, D)
check("other replies in the judge file are not counted", len(D) == 4 and "Q-AB10" not in o and "SECRET" not in o)
check("a second run never overwrites", go(*GO, **w)[0] == 2)
def l2case(a, b, c_, d): return [(2, 2)] * a + [(2, 1)] * b + [(1, 2)] * c_ + [(1, 1)] * d
for nm, p, word in (("k85", l2case(17, 3, 3, 17), "0.700: PASS"), ("k80", l2case(16, 4, 4, 16), "0.600: NOT PASSED"), ("all", [(3, 3)] * 40, "not defined: NOT PASSED")):
    c, o = go(*GO, **world(nm, p)); check(f"pass rule: {word}", c == 0 and "L2 kappa " + word in o, o)
near = l2case(20, 2, 4, 14); k = kap(near, 2)[0]; c, o = go(*GO, **world("near", near)); check(f"kappa {k:.4f}, below 0.70: NOT PASSED", 0.69 < k < 0.70 and "NOT PASSED" in o, (k, o))
def stops(name, word, **kw):
    w = world(name, good, **kw); c, o = go(*GO, **w); return c == 2 and word in o and "no result shown" in o and "SECRET" not in o and "Judge higher" not in o and not w["out_dir"].exists()
check("empty mark: STOP", stops("e1", "empty", marks_edit=lambda m: m.__setitem__(4, (*m[4][:2], None)))); check("mark 4: STOP", stops("e2", "not 0, 1, 2 or 3", marks_edit=lambda m: m.__setitem__(4, (*m[4][:2], 4))))
check("39 marks: STOP", stops("e3", "40 marks", marks_edit=lambda m: m.pop())); check("missing judge answer: STOP", stops("e4", "missing", call_edit=lambda c: c.pop(0)))
check("another judge model: STOP", stops("e5", "not usable", call_edit=lambda c: c[1].update(model_returned="x"))); check("unusable judge answer: STOP", stops("e6", "not usable", call_edit=lambda c: c[1].update(status="invalid_json")))
check("double judge answer: STOP", stops("e7", "twice", call_edit=lambda c: c.append(c[0])))
w = world("e8", good); w["inputs"]["sheet"] = (w["inputs"]["sheet"][0], "0" * 64); c, o = go(*GO, **w); check("changed sheet: STOP before any answer", c == 2 and "sheet: hash differs" in o, o)
w = world("e9", good); w["answers"] = (w["answers"][0], "0" * 64); c, o = go(*GO, **w); check("changed judge file: STOP", c == 2 and "answers: hash differs" in o, o)
check("nothing forbidden touched so far", not bad, bad)
c, o = go(out_dir=TMP / "real"); check("REAL sheet and inputs, no --unseal: 40 of 40 marks, SEALED, judge file not opened", c == 0 and "40 of 40" in o and "SEALED" in o and not bad and not (TMP / "real").exists(), o)
check("the pass rule in the script is 0.70", P.PASS_KAPPA == 0.70)
shutil.rmtree(TMP); print(f"{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
