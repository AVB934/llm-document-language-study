"""Offline tests of compare_flash24.py. Hand marks, replies, messages and judge answers are MADE UP. The script is never run on the real
sheet here; the real input files are only hashed, and the real judge answers, first results, marking key and .env cannot be opened.
Network blocked. Works in tests/_tmp/ (removed at the end)."""
import builtins, contextlib, csv, hashlib, importlib.util, io, json, os, random, shutil, socket, sys, zipfile
from pathlib import Path
sys.dont_write_bytecode = True
HC = Path(__file__).resolve().parent.parent; ROUND, TMP = HC.parent, HC / "tests" / "_tmp"
norm = lambda p: os.path.normcase(os.path.abspath(p))
FORBID = [norm(p) for p in (ROUND / "judge_runs/round2/calls.jsonl", ROUND / "judge_runs/spend_log.jsonl", ROUND / "compare_flash10/out", ROUND / "results_flash", ROUND / "parsed", ROUND.parent / ".env")]
bad = []
def guard(real):
    def f(file, mode="r", *a, **k):
        if isinstance(file, (str, os.PathLike)):
            p = norm(file)
            if any(p == x or p.startswith(x + os.sep) for x in FORBID) or (set(mode) & set("wax+") and not p.startswith(norm(TMP))): bad.append(p); raise RuntimeError("forbidden file")
        return real(file, mode, *a, **k)
    return f
def no_net(*a, **k): raise OSError("network blocked")
TMP.mkdir(); builtins.open = guard(builtins.open); io.open = guard(io.open); socket.socket.connect = no_net; socket.getaddrinfo = no_net
sp = importlib.util.spec_from_file_location("cf", HC / "compare_flash24.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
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
    for i, (c, f, m) in enumerate(marks, 9):
        rows.append(f'<row r="{i}"><c r="A{i}" t="s"><v>{s(c)}</v></c><c r="B{i}" t="s"><v>{s(f)}</v></c><c r="F{i}">' + ("" if m is None else f"<v>{m}</v>") + "</c></row>")
    n = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/sharedStrings.xml", f"<sst {n}>" + "".join(f"<si><t>{t}</t></si>" for t in ss) + "</sst>"); z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {n}><sheetData>{''.join(rows)}</sheetData></worksheet>")
def world(name, pairs, marks_edit=None, call_edit=None, first=None, lock=True, filled=96):
    """pairs: 96 (hand mark, judge level). 24 replies to the 24 documents plus 2 replies that are not in the check."""
    d = TMP / name; d.mkdir(); docs = sorted(FL); docs = docs + docs[:2]; codes = [f"Q-AB{i:02d}" for i in range(26)]; marks, calls, reps, msgs, k = [], [], [], [], 0
    for n, (c, doc) in enumerate(zip(codes, docs)):
        fl = FL[doc][:]; random.Random(n).shuffle(fl); items = []
        for lab, (fid, sent) in zip(("F1", "F2", "F3", "F4"), fl):
            h, j = pairs[k] if n < 24 else (0, 3); k += n < 24
            if n < 24: marks.append((c, fid, h))
            items.append(dict(id=lab, L1=j >= 1, L2=j >= 2, L3=j >= 3, problem_no=1 if j else 0))
        reps.append(dict(code=c, doc=doc, n_problems=2, problems=["a", "b"]))
        msgs.append(dict(code=c, user="\n".join(f"{lab}\nCHANGED SENTENCE: {s}\nx" for lab, (_, s) in zip(("F1", "F2", "F3", "F4"), fl))))
        calls.append(dict(code=c, status="ok", model_returned="zai-glm-5-3-flash", reply=json.dumps({"flaws": items}), note="SECRET"))
    if marks_edit: marks_edit(marks)
    if call_edit: call_edit(calls)
    s, l = d / "s.xlsx", d / "lock.csv"; sheet(s, marks)
    if lock: l.write_text(f"file,locked_utc,boxes,boxes_filled_0_to_3,sha256\ns.xlsx,2026-12-28T00:00:00Z,96,{filled},{sha(s.read_bytes())}\n")
    for f, x in (("r", reps), ("m", msgs), ("c", calls)): (d / f).write_text("".join(json.dumps(i) + "\n" for i in x), encoding="utf-8")
    pk = lambda cs: "sheet_order,code,doc\n" + "".join(f"{i},{c},{docs[codes.index(c)] if c in codes else 'DOC-01'}\n" for i, c in enumerate(cs, 1))
    (d / "p").write_text(pk(codes[:24])); (d / "p1").write_text(pk(first or [f"Q-ZZ{i:02d}" for i in range(10)])); (d / "rule").write_text("rule")
    pin = lambda f: (d / f, sha((d / f).read_bytes()))
    return dict(inputs={"pass rule": pin("rule"), "pick": pin("p"), "first pick": pin("p1"), "replies": pin("r"), "flaws": P.INPUTS["flaws"], "messages": pin("m")}, locked=(s, l), answers=pin("c"), out_dir=d / "out")
def kap(pairs, n):                                        # a different formula from the script's
    a = sum(h >= n and j >= n for h, j in pairs); b = sum(h >= n > j for h, j in pairs); c = sum(j >= n > h for h, j in pairs); d = len(pairs) - a - b - c
    return 2 * (a * d - b * c) / ((a + b) * (b + d) + (a + c) * (c + d)), a + d, b, c
GO = ("--unseal", "UNSEAL")
rng = random.Random(5); good = [(h, h) for h in (0, 1, 2, 3) * 24]; good[0] = (0, 2); good[3] = (3, 1); good[2] = (2, 3); good[5] = (1, 0); rng.shuffle(good)
w = world("good", good); c, o = go(**w)
check("without --unseal: SEALED, nothing written", c == 0 and "96 of 96" in o and "SEALED" in o and "kappa" not in o and not w["out_dir"].exists(), o)
c, o = go("--unseal", "yes", **w); check("wrong unseal word refused", c == 2 and not w["out_dir"].exists())
c, o = go(*GO, **w); S = {r["level"]: r for r in csv.DictReader((w["out_dir"] / "summary.csv").open())}
check("L1, L2, L3: agreement, one-sided counts and kappa equal a separate calculation", c == 0 and all((lambda e: abs(float(S[f"L{n}"]["kappa"]) - e[0]) < 6e-5 and [int(S[f"L{n}"][x]) for x in ("agree", "hand_only", "judge_only")] == list(e[1:]))(kap(good, n)) for n in (1, 2, 3)), o)
check("94 of 96 agree at L2, kappa 0.958: PASS", "94 of 96" in o and "L2 kappa 0.958: PASS" in o, o)
check("title, extra-information note and the first check's NOT PASSED are in the report", "24 new replies, 96 flaws (second check)" in o and "percent agreement is extra information" in o and "first check (10 replies, 40 flaws) stays NOT PASSED" in o, o)
check("judge higher 2, lower 2, equal 92", "Judge higher: 2" in o and "Judge lower:  2" in o and "Equal:        92" in o, o)
check("table of mark against level adds up to 96", sum(int(x) for ln in o.splitlines() if ln.startswith("hand ") for x in ln.split()[2:]) == 96, o)
D = list(csv.DictReader((w["out_dir"] / "disagreements.csv").open())); check("4 disagreements, the right pairs, 2 of them at L2", sorted((int(r["hand_mark"]), int(r["judge_level"])) for r in D) == [(0, 2), (1, 0), (2, 3), (3, 1)] and o.count("L2 DIFFERS") == 2, D)
check("other replies in the judge file are not counted", "Q-AB24" not in o and "Q-AB25" not in o and "SECRET" not in o)
hs = {r["file"]: r["sha256"] for r in csv.DictReader((w["out_dir"] / "hashes.csv").open())}; check("saved files match hashes.csv", len(hs) == 3 and all(sha((w["out_dir"] / f).read_bytes()) == h for f, h in hs.items()))
check("a second run never overwrites", go(*GO, **w)[0] == 2)
def l2case(a, b, c_, d): return [(2, 2)] * a + [(2, 1)] * b + [(1, 2)] * c_ + [(1, 1)] * d
half = l2case(41, 7, 7, 41); k = kap(half, 2)[0]; c, o = go(*GO, **world("k1", half)); check(f"kappa {k:.4f}: PASS", 0.70 < k < 0.71 and ": PASS" in o and "NOT PASSED: " not in o and "L2 kappa 0.708: PASS" in o, o)
near = l2case(40, 7, 8, 41); k = kap(near, 2)[0]; c, o = go(*GO, **world("k2", near)); check(f"kappa {k:.4f}, below 0.70: NOT PASSED", 0.68 < k < 0.70 and f"L2 kappa {k:.3f}: NOT PASSED" in o, (k, o))
rare = l2case(1, 3, 3, 89); k = kap(rare, 2)[0]; c, o = go(*GO, **world("k3", rare)); check(f"93.8% agreement but kappa {k:.3f}: NOT PASSED (percent does not decide)", "93.8%" in o and f"L2 kappa {k:.3f}: NOT PASSED" in o, o)
c, o = go(*GO, **world("k4", [(3, 3)] * 96)); check("kappa not defined: NOT PASSED", c == 0 and "L2 kappa not defined: NOT PASSED" in o, o)
def stops(name, word, change=None, **kw):
    w = world(name, good, **kw)
    if change: change(w)
    c, o = go(*GO, **w); return c == 2 and word in o and "no result shown" in o and "SECRET" not in o and "Judge higher" not in o and not w["out_dir"].exists()
check("marks not locked yet: STOP", stops("e0", "not locked yet", lock=False))
check("lock file shows 95 filled: STOP", stops("e1", "96 of 96", filled=95))
check("sheet changed after locking: STOP", stops("e2", "sheet: hash differs", lambda w: sheet(w["locked"][0], [("Q-AB00", "x", 1)])))
check("empty mark: STOP", stops("e3", "empty", marks_edit=lambda m: m.__setitem__(4, (*m[4][:2], None)))); check("mark 4: STOP", stops("e4", "not 0, 1, 2 or 3", marks_edit=lambda m: m.__setitem__(4, (*m[4][:2], 4))))
check("95 marks: STOP", stops("e5", "96 marks", marks_edit=lambda m: m.pop()))
check("a reply of the first check on the sheet: STOP", stops("e6", "first check", first=["Q-AB03"] + [f"Q-ZZ{i:02d}" for i in range(9)]))
check("changed pass rule: STOP", stops("e7", "pass rule: hash differs", lambda w: w["inputs"]["pass rule"][0].write_text("other")))
check("missing judge answer: STOP", stops("e8", "missing", call_edit=lambda c: c.pop(0))); check("double judge answer: STOP", stops("e9", "twice", call_edit=lambda c: c.append(c[0])))
check("another judge model: STOP", stops("f1", "24 replies is not usable", call_edit=lambda c: c[1].update(model_returned="x"))); check("unusable judge answer: STOP", stops("f2", "not usable", call_edit=lambda c: c[1].update(status="invalid_json")))
check("changed judge file: STOP", stops("f3", "answers: hash differs", lambda w: w.update(answers=(w["answers"][0], "0" * 64))))
check("the pass rule in the script is 0.70", P.PASS_KAPPA == 0.70)
check("REAL input files (hash only): all 6 match the pinned values", len(P.INPUTS) == 6 and all(sha(p.read_bytes()) == h for p, h in P.INPUTS.values()))
check("the judge file is pinned to the hash in CHANGES.md", P.ANSWERS[1] in (ROUND / "CHANGES.md").read_text(encoding="utf-8"))
check("real judge answers, first results, marking key and .env never opened", not bad, bad)
check("no real output folder was made", not (HC / "out").exists())
shutil.rmtree(TMP); print(f"{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
