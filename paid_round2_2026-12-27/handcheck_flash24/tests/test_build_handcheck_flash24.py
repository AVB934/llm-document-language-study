"""Offline tests of build_handcheck_flash24.py on 120 made-up replies. Network blocked; the key file, judge answers, marking key and results
cannot be opened; files only in tests/_tmp/ (removed at the end). The real first-check list is used by hash only."""
import builtins, contextlib, csv, hashlib, importlib.util, io, json, os, re, shutil, socket, sys, zipfile
from pathlib import Path
sys.dont_write_bytecode = True
HC = Path(__file__).resolve().parent.parent; ROUND, TMP = HC.parent, HC / "tests" / "_tmp"
norm = lambda p: os.path.normcase(os.path.abspath(p))
FORBID = [norm(p) for p in (ROUND / "judge_runs", ROUND / "parsed", ROUND / "logs", ROUND / "raw", ROUND / "compare_flash10", ROUND.parent / ".env")]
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
sp = importlib.util.spec_from_file_location("b24", HC / "build_handcheck_flash24.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
RES = []; sha = lambda b: hashlib.sha256(b).hexdigest()
def ok(n, c, d=""): RES.append(bool(c)); print("PASS" if c else "FAIL", n, "" if c else f"<-- {str(d)[-600:]}")
def go(argv=("--pick", "--i-approve"), **kw):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): c = B.run(list(argv), **kw)
    return c, o.getvalue()
def world(name, edit=None, old=None):
    d = TMP / name; d.mkdir()
    reps = [dict(judge_order=i, code=f"Q-{chr(65 + i // 26)}{chr(65 + i % 26)}{i % 10}X", doc=f"DOC-{i // 5 + 1:02d}", n_problems=0 if i % 5 == 1 else 2,
                 problems=[] if i % 5 == 1 else [f"Made-up problem {i} & <b>", "Second one"], user_sha256="0") for i in range(120)]
    codes = old or [reps[5 * i + 2]["code"] for i in range(10)]
    if edit: edit(reps)
    raw = "".join(json.dumps(r) + "\n" for r in reps).encode(); (d / "judge_inputs_round.jsonl").write_bytes(raw)
    (d / "meta.json").write_text(json.dumps({"sha256": sha(raw)}))
    p = d / "old.csv"; p.write_text("sheet_order,code,doc\n" + "".join(f"{i},{c},DOC-01\n" for i, c in enumerate(codes, 1)))
    out = d / "out"; out.mkdir()
    return dict(inputs=d, out_dir=out, old_pick=(p, sha(p.read_bytes()))), {r["code"]: r for r in reps}, set(codes)
w, by, marked = world("a")
ok("refused without --i-approve", go(("--pick",), **w)[0] == 2 and not list(w["out_dir"].iterdir()))
c, o = go(**w); P = list(csv.DictReader((w["out_dir"] / B.PICK).open(encoding="utf-8")))
ok("24 replies, 24 documents, all with problems", c == 0 and len(P) == 24 and len({p["doc"] for p in P}) == 24 and all(by[p["code"]]["problems"] and by[p["code"]]["doc"] == p["doc"] for p in P), o)
ok("none of the 10 already marked", not marked & {p["code"] for p in P})
w2, _, _ = world("a2"); go(**w2); ok("same seed, same files", all((w["out_dir"] / f).read_bytes() == (w2["out_dir"] / f).read_bytes() for f in (B.SHEET, B.PICK)))
seen = set()
for s in range(300):
    B.SEED = f"test{s}"; got = B.pick(list(by.values()), marked); seen |= {r["code"] for r in got}
B.SEED = "20261227|handcheck_flash24"
can = {c for c, r in by.items() if r["problems"]} - marked
ok("over 300 other seeds every allowed reply is drawn and no marked or empty one", seen == can, (len(seen), len(can)))
z, tz = zipfile.ZipFile(w["out_dir"] / B.SHEET), zipfile.ZipFile(B.L.B.TEMPLATE); x = z.read("xl/worksheets/sheet1.xml").decode(); t = z.read("xl/sharedStrings.xml").decode()
fw = B.F.make_xlsx([by[p["code"]] for p in P], B.L.jsonl(B.F.FLAWS.read_bytes()))[0]; fz = zipfile.ZipFile(io.BytesIO(fw))
ok("same layout: every part equals what the first sheet's code makes, except the file properties", z.testzip() is None and z.namelist() == fz.namelist() and all(z.read(n) == fz.read(n) for n in z.namelist() if n != "docProps/core.xml"))
ok("same styles and column widths as the template, right heading", z.read("xl/styles.xml") == tz.read("xl/styles.xml") and 'width="107.28515625"' in x and "HOW TO MARK" in t and "REPLY 24 of 24" in t)
ok("96 empty mark boxes that take 0 to 3", x.count(' s="8"/>') == 96 and "<formula1>0</formula1><formula2>3</formula2>" in x)
core = z.read("docProps/core.xml").decode()
ok("no model name or reply id on the sheet", "build_handcheck_flash24.py" in core and not re.search(r"(?i)\bmistral\b|\bflash\b|\bglm\b|DOC-\d\d\|r\d", t + x + core.replace("build_handcheck_flash24", "")))
ok("the screen names no picked reply", not any(p["code"] in o or p["doc"] in o for p in P), o)
ok("a second sheet is refused", go(**w)[0] == 2)
def stops(name, word, change=None, **kw):
    w, _, _ = world(name, **kw)
    if change: change(w)
    c, o = go(**w); return c == 2 and word in o and not list(w["out_dir"].iterdir())
ok("changed blind file: STOP", stops("s1", "hash differs", lambda w: (w["inputs"] / "judge_inputs_round.jsonl").open("ab").write(b"\n")))
ok("changed first-check list: STOP", stops("s2", "hash differs", lambda w: w.update(old_pick=(w["old_pick"][0], "0" * 64))))
ok("9 marked replies in the list: STOP", stops("s3", "first check", old=[c for c in sorted(marked)][:9]))
ok("a marked reply that is not in the blind file: STOP", stops("s4", "first check", old=sorted(marked)[:9] + ["Q-ZZZZ"]))
def empty(reps):
    for r in reps[:5]: r["problems"] = []
ok("a document without a usable new reply: STOP", stops("s5", "no new reply", edit=empty))
ok("a model name in a reply: STOP", stops("s6", "model name", edit=lambda reps: [r["problems"].append("by Mistral") for r in reps if r["problems"]]))
z.close(); tz.close(); fz.close(); shutil.rmtree(TMP); ok("no judge answer, key, result or outside file touched", not bad, bad)
print(f"{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
