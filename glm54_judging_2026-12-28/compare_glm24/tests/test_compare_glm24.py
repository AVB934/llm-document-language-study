"""Offline tests of compare_glm24.py on MADE-UP marks, replies, messages and judge answers.
A Python audit hook (it cannot be removed, and sees every file open, network call and new process) blocks: every real judge answer file, the
user's real sheet, parsed/ (code key), .env, the network, other programs, and any change outside tests/_tmp/. The hook is tried on a
harmless made-up file and address first. If it does not block them, nothing else runs."""
import contextlib, csv, hashlib, importlib.util, io, json, os, random, shutil, socket, subprocess, sys, zipfile
from pathlib import Path
sys.dont_write_bytecode = True
HC = Path(__file__).resolve().parent.parent; BASE, ROOT, TMP = HC.parent, HC.parent.parent, HC / "tests" / "_tmp"
norm = lambda p: os.path.normcase(os.path.realpath(os.path.abspath(os.fsdecode(p))))
T = norm(TMP); DECOY = norm(TMP / "decoy" / "calls.jsonl"); inside = lambda p: p == T or p.startswith(T + os.sep)
REAL = [norm(BASE / "judge_runs" / "glm54" / "calls.jsonl"), norm(BASE / "handmark_24_easy_layout.xlsx"), norm(ROOT / ".env")]
FORBID = REAL + [DECOY, norm(BASE / "judge_runs" / "spend_log.jsonl"), norm(BASE / "parsed")]
blocked = []; trying = False
class Blocked(RuntimeError): pass
def deny(what):
    if not trying: blocked.append(what)
    raise Blocked(what)
def hook(ev, args):
    if ev.startswith("socket.") and ev not in ("socket.__new__",): deny(ev)
    if ev in ("subprocess.Popen", "os.system", "os.startfile", "os.exec", "os.spawn"): deny(ev)
    if ev == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        p = norm(args[0])
        if any(p == x or p.startswith(x + os.sep) for x in FORBID): deny("open " + p)
        if (os.path.basename(p) == "calls.jsonl" or os.path.basename(p) == ".env") and not inside(p): deny("open " + p)
        if (args[2] or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC) and not inside(p) and p != norm(os.devnull): deny("write " + p)
    if ev in ("os.remove", "os.rename", "os.mkdir", "os.rmdir", "os.truncate", "shutil.rmtree", "shutil.move", "shutil.copyfile"):
        for a in args[:2]:
            if isinstance(a, (str, bytes, os.PathLike)) and not (inside(norm(a)) or ev == "shutil.copyfile" and a is args[0]): deny(ev + " " + norm(a))
RES = []; sha = lambda b: hashlib.sha256(b).hexdigest()
def check(n, c, d=""): RES.append(bool(c)); print("PASS" if c else "FAIL", n, "" if c else f"<-- {str(d)[-600:]}")
(TMP / "decoy").mkdir(parents=True); Path(DECOY).write_text("made up")
sys.addaudithook(hook); trying = True
def is_blocked(fn):
    try: fn()
    except Blocked: return True
    except Exception: return False
    return False
ways = lambda p: [lambda: open(p), lambda: io.open(p, "rb"), lambda: Path(p).read_bytes(), lambda: os.close(os.open(p, os.O_RDONLY)), lambda: zipfile.ZipFile(p), lambda: shutil.copyfile(p, TMP / "copy")]
g1 = all(is_blocked(f) for f in ways(DECOY)); s = socket.socket()
g2 = is_blocked(lambda: s.connect(("127.0.0.1", 9))) and is_blocked(lambda: socket.getaddrinfo("localhost", 80)) and is_blocked(lambda: subprocess.run(["cmd", "/c", "exit"])) and is_blocked(lambda: open(HC / "x", "w")); s.close()
if not (g1 and g2): print("STOP: the block does not work; no test was run"); sys.exit(3)
check("block proven on a made-up file (6 ways to open it), the network, other programs and writing outside", True)
g3 = all(is_blocked(f) for p in REAL for f in ways(p)); trying = False
if not g3: print("STOP: a real file is not blocked; no test was run"); sys.exit(3)
check("the real judge answers, the real sheet and .env are refused in all 6 ways", True)
sp = importlib.util.spec_from_file_location("cg", HC / "compare_glm24.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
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
def world(name, pairs, marks_edit=None, call_edit=None, lock=True, filled=96):
    """pairs: 96 (hand mark, judge level). 24 replies to the 24 documents, plus 2 replies that are not in the check."""
    d = TMP / name; d.mkdir(); docs = sorted(FL); docs = docs + docs[:2]; codes = [f"V-AB{i:02d}" for i in range(26)]; marks, calls, reps, msgs, k = [], [], [], [], 0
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
    if lock: l.write_text(f"file,locked_utc,boxes,boxes_filled_0_to_3,sha256\ns.xlsx,2026-12-29T00:00:00Z,96,{filled},{sha(s.read_bytes())}\n")
    for f, x in (("r", reps), ("m", msgs), ("c", calls)): (d / f).write_text("".join(json.dumps(i) + "\n" for i in x), encoding="utf-8")
    (d / "p").write_text("sheet_order,code,doc\n" + "".join(f"{i},{c},{docs[i - 1]}\n" for i, c in enumerate(codes[:24], 1))); (d / "rule").write_text("rule")
    pin = lambda f: (d / f, sha((d / f).read_bytes()))
    return dict(inputs={"pass rule": pin("rule"), "pick": pin("p"), "replies": pin("r"), "messages": pin("m"), "flaws": P.INPUTS["flaws"]}, locked=(s, l), answers=pin("c"), out_dir=d / "out")
def cells(pairs, n): a = sum(h >= n and j >= n for h, j in pairs); b = sum(h >= n > j for h, j in pairs); c = sum(j >= n > h for h, j in pairs); return a, b, c, len(pairs) - a - b - c
def kap(pairs, n): a, b, c, d = cells(pairs, n); return 2 * (a * d - b * c) / ((a + b) * (b + d) + (a + c) * (c + d))       # another formula than the script's
GO = ("--unseal", "UNSEAL")
rng = random.Random(5); good = [(h, h) for h in (0, 1, 2, 3) * 24]; good[0] = (0, 2); good[3] = (3, 1); good[2] = (2, 3); good[5] = (1, 0); good[9] = (1, 2); rng.shuffle(good)
w = world("good", good); c, o = go(**w)
check("without --unseal: SEALED, nothing written", c == 0 and "96 of 96" in o and "SEALED" in o and "kappa" not in o and not w["out_dir"].exists(), o)
c, o = go("--unseal", "yes", **w); check("wrong unseal word refused", c == 2 and not w["out_dir"].exists())
c, o = go(*GO, **w); S = {r["level"]: r for r in csv.DictReader((w["out_dir"] / "summary.csv").open())}
check("L1, L2, L3: kappa and all four cells equal a separate calculation", c == 0 and all(abs(float(S[f"L{n}"]["kappa"]) - kap(good, n)) < 6e-5 and tuple(int(S[f"L{n}"][x]) for x in ("both_yes", "hand_only", "judge_only", "both_no")) == cells(good, n) for n in (1, 2, 3)), o)
L = o.splitlines(); i = next(i for i, x in enumerate(L) if x.startswith("L2 (decides)")); a, b, c2, d = cells(good, 2)
check("2 by 2 table for L2 in the report has the right cells", L[i + 1].split()[-2:] == [str(a), str(b)] and L[i + 2].split()[-2:] == [str(c2), str(d)] and (b, c2) == (1, 2), L[i:i + 3])
check("level table adds up to 96", sum(int(x) for ln in L if ln.startswith("hand ") for x in ln.split()[2:]) == 96, o)
D = list(csv.DictReader((w["out_dir"] / "disagreements.csv").open()))
check("5 disagreements listed one by one, 3 of them at L2", sorted((int(r["hand_mark"]), int(r["judge_level"])) for r in D) == [(0, 2), (1, 0), (1, 2), (2, 3), (3, 1)] and o.count("L2 DIFFERS") == 3 == sum(r["L2_differs"] == "yes" for r in D) and all(any(r["reply_code"] in x and r["doc"] in x and r["flaw_id"] in x for x in L) for r in D), D)
check("judge higher 3, lower 2, equal 91", "Judge higher: 3   Judge lower: 2   Equal: 91" in o, o)
check("states: same family, strict format off, one check only", all(x in o for x in ("Same family: the judge (GLM 5.3 Flash) and the study model (GLM 5.4)", "GLM 5.4 ran with the strict JSON format off", "one and only hand check")), o)
check("replies outside the check are not counted, no judge text shown", "V-AB24" not in o and "V-AB25" not in o and "SECRET" not in o)
hs = {r["file"]: r["sha256"] for r in csv.DictReader((w["out_dir"] / "hashes.csv").open())}; check("saved files match hashes.csv", len(hs) == 3 and all(sha((w["out_dir"] / f).read_bytes()) == h for f, h in hs.items()))
check("a second run is refused", go(*GO, **w)[0] == 2)
def l2case(a, b, c_, d): return [(2, 2)] * a + [(2, 1)] * b + [(1, 2)] * c_ + [(1, 1)] * d
half = l2case(41, 7, 7, 41); k = kap(half, 2); c, o = go(*GO, **world("k1", half)); check(f"kappa {k:.4f}: PASS", 0.70 < k < 0.71 and "L2 kappa 0.708: PASS" in o, o)
near = next(p for p in (l2case(a, b, c_, 96 - a - b - c_) for a in range(20, 90) for b in range(1, 12) for c_ in range(1, 12) if a + b + c_ < 95) if 0.6995 <= kap(p, 2) < 0.70); k = kap(near, 2)
c, o = go(*GO, **world("k2", near)); check(f"kappa {k:.5f} is shown as {k:.3f} but NOT PASSED (not rounded)", f"L2 kappa {k:.3f}: NOT PASSED" in o and f"{k:.3f}" == "0.700", (k, o))
rare = l2case(1, 3, 3, 89); k = kap(rare, 2); c, o = go(*GO, **world("k3", rare)); check(f"93.8% agreement but kappa {k:.3f}: NOT PASSED, still reported in full", c == 0 and "93.8%" in o and f"L2 kappa {k:.3f}: NOT PASSED" in o and "4. DISAGREEMENTS: 6" in o, o)
c, o = go(*GO, **world("k4", [(3, 3)] * 96)); check("kappa not defined: NOT PASSED", c == 0 and "L2 kappa not defined: NOT PASSED" in o, o)
def stops(name, word, change=None, **kw):
    w = world(name, good, **kw)
    if change: change(w)
    c, o = go(*GO, **w); r = c == 2 and word in o and "no result shown" in o and "SECRET" not in o and "Judge higher" not in o and not w["out_dir"].exists(); check(f"STOP, no result: {name}", r, o)
stops("marks not locked yet", "not locked yet", lock=False)
stops("lock file shows 95 filled", "96 of 96", filled=95)
stops("sheet changed after locking", "sheet: hash differs", lambda w: sheet(w["locked"][0], [("V-AB00", "x", 1)]))
stops("empty mark", "empty", marks_edit=lambda m: m.__setitem__(4, (*m[4][:2], None))); stops("mark 4", "not 0, 1, 2 or 3", marks_edit=lambda m: m.__setitem__(4, (*m[4][:2], 4)))
stops("mark 2.5", "not 0, 1, 2 or 3", marks_edit=lambda m: m.__setitem__(4, (*m[4][:2], 2.5)))
stops("95 marks", "96 marks", marks_edit=lambda m: m.pop()); stops("a box twice", "twice", marks_edit=lambda m: m.append(m[0]))
stops("a reply that was not picked", "picked replies", marks_edit=lambda m: m.__setitem__(slice(0, 4), [("V-AB24", f, 1) for _, f, _ in m[:4]]))
stops("changed pass rule", "pass rule: hash differs", lambda w: w["inputs"]["pass rule"][0].write_text("other"))
stops("missing judge answer", "missing", call_edit=lambda c: c.pop(0)); stops("double judge answer", "twice", call_edit=lambda c: c.append(c[0]))
stops("another judge model", "24 replies is not usable", call_edit=lambda c: c[1].update(model_returned="x")); stops("unusable judge answer", "not usable", call_edit=lambda c: c[1].update(status="invalid_json"))
stops("changed judge file", "answers: hash differs", lambda w: w.update(answers=(w["answers"][0], "0" * 64)))
sb = importlib.util.spec_from_file_location("bg", BASE / "build_handcheck_glm24.py"); B = importlib.util.module_from_spec(sb); sb.loader.exec_module(B)
fake = [dict(code=f"V-AB{i:02d}", doc=d, problems=["Made-up problem & <b>", "Second"], n_problems=2) for i, d in enumerate(sorted(FL))]
xb, _, shb = B.make_xlsx(fake, B.L.jsonl(B.F.FLAWS.read_bytes())); wr = world("real_layout", good); want = P.read_marks(wr["locked"][0])
with zipfile.ZipFile(io.BytesIO(xb)) as zi, zipfile.ZipFile(TMP / "layout.xlsx", "w") as zo:
    ssb = [ "".join(t.text or "" for t in si.iter(P.NS + "t")) for si in P.ET.fromstring(zi.read("xl/sharedStrings.xml"))]; xs = zi.read("xl/worksheets/sheet1.xml").decode()
    cell = lambda ref: ssb[int(__import__("re").search(rf'<c r="{ref}"[^>]*t="s"[^>]*><v>(\d+)</v>', xs).group(1))]
    ms = [(m, want[(cell("A" + m[1:]), cell("B" + m[1:]))]) for m in shb.marks]
    for m, v in ms: xs = xs.replace(f'<c r="{m}" s="8"/>', f'<c r="{m}" s="8"><v>{v}</v></c>')
    for n in zi.namelist(): zo.writestr(n, xs if n == "xl/worksheets/sheet1.xml" else zi.read(n))
check("a made-up sheet from the real sheet builder, filled in, is read correctly (96 marks)", len(ms) == 96 and P.read_marks(TMP / "layout.xlsx") == want)
rule = P.INPUTS["pass rule"][0].read_text(encoding="utf-8")
check("pass rule: 0.70 in the script and in the saved file, one check only", P.PASS_KAPPA == 0.70 and "level 2 kappa of 0.70 or more" in rule and "One check only" in rule)
check("real input files (hash only): all 5 match the pinned values", len(P.INPUTS) == 5 and all(sha(p.read_bytes()) == h for p, h in P.INPUTS.values()))
check("no real output folder was made", not (HC / "out").exists())
check("during the tests nothing tried to reach a blocked file, the network or an outside folder", not blocked, blocked)
shutil.rmtree(TMP); print(f"{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
