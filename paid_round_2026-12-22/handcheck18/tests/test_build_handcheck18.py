"""Offline tests for build_handcheck18.py on made-up data only, inside tests/_tmp18/ (removed at the end). Network blocked. The real
files are only hashed. Run from handcheck18/:  python -I -X utf8 tests/test_build_handcheck18.py"""
import sys
sys.dont_write_bytecode = True
import contextlib, csv, hashlib, importlib.util, io, json, random, re, shutil, socket, traceback, zipfile
import urllib.request                                # loaded before the network is blocked
import xml.etree.ElementTree as ET
from pathlib import Path

HC = Path(__file__).resolve().parent.parent
ROUND, TMP = HC.parent, HC / "tests" / "_tmp18"
def _no(*a, **k): raise RuntimeError("network blocked in tests")
socket.socket = _no
sha = lambda b: hashlib.sha256(b).hexdigest()
RES = []
def check(n, c, d=""):
    RES.append(bool(c)); print(f"[{'PASS' if c else 'FAIL'}] {n}" + (f"  ({str(d)[:400]})" if not c and d != "" else ""))
snap = lambda: {str(p): sha(p.read_bytes()) for d in ("handcheck", "judge_inputs", "judge_v9/runs") for p in sorted((ROUND / d).rglob("*")) if p.is_file()}
BEFORE, NAMES = snap(), sorted(p.name for p in HC.iterdir())
DOCS = [f"DOC-{i:02d}" for i in range(1, 25)]
SECRET = "SECRET-JUDGE-ANSWER"

def fake(name, n_bad=18, overlap=3, edit=None):
    d = TMP / name; (d / "out").mkdir(parents=True)
    rng = random.Random(7)
    codes = rng.sample([f"P-{a}{b}{c}7" for a in "ABCDEFGHJK" for b in "MNPQRSTUVW" for c in "23456789"], 480)
    rows = [dict(judge_order=i + 1, code=c, doc=DOCS[i % 24], n_problems=(i % 4), problems=[f'"Quote {i}-{k} <&>" - clashes.' for k in range(i % 4)], user_sha256="x") for i, c in enumerate(codes)]
    if edit: edit(rows)
    bad = rng.sample(codes, n_bad); good = [c for c in codes if c not in bad]
    calls = [dict(code=c, status="invalid_json" if c in bad else "ok", reply=SECRET, raw_response={"x": SECRET}, model="zz") for c in codes]
    p24 = bad[:overlap] + good[:24 - overlap]
    fl = [dict(flaw_id=f"{doc[-2:]}-{t}1", doc=doc, changed_sentence=f"Changed {doc} {t}.", other_sentence=f"Other {doc} {t}.", clash=f"Clash {t}.") for doc in DOCS for t in "DLCW"]
    js = lambda r: "".join(json.dumps(x) + "\n" for x in r).encode()
    inp = {}
    for n, b in (("replies", js(rows)), ("judge_status", js(calls)), ("flaws", js(fl)), ("pick24", ("sheet_order,code,doc\n" + "".join(f"{i},{c},DOC-01\n" for i, c in enumerate(p24, 1))).encode())):
        (d / n).write_bytes(b); inp[n] = (d / n, sha(b))
    return inp, d / "out", {r["code"]: r for r in rows}, bad

def go(inp, out, argv=("--build", "--i-approve")):
    s = io.StringIO()
    with contextlib.redirect_stdout(s), contextlib.redirect_stderr(s):
        try: c = H.run(list(argv), inp, out)
        except SystemExit as e: c = e.code
    return c, s.getvalue()

def cells(b):
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(io.BytesIO(b)); sx = z.read("xl/worksheets/sheet1.xml")
    ss = [si.find(ns + "t").text for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    return {c.get("r"): ss[int(c.find(ns + "v").text)] for c in ET.fromstring(sx).iter(ns + "c") if c.get("t") == "s"}, sx.decode(), z

shutil.rmtree(TMP, ignore_errors=True)
try:
    sp = importlib.util.spec_from_file_location("h18", HC / "build_handcheck18.py"); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
    check("real inputs have the pinned hashes", all(sha(p.read_bytes()) == h for p, h in H.REAL_INPUTS.values()))
    inp, out, by, bad = fake("happy"); c, o = go(inp, out)
    check("exit 0, exactly three files", c == 0 and sorted(p.name for p in out.iterdir()) == sorted([H.SHEET, H.PICK, H.HASHES]), o)
    pk = list(csv.DictReader(open(out / H.PICK, encoding="utf-8"))); codes = [p["code"] for p in pk]
    want = sorted(bad); random.Random("20261226|handcheck18").shuffle(want)
    check("exactly the 18 unusable replies, in the seeded random order", codes == want and len(codes) == 18)
    order = [by[c]["judge_order"] for c in codes]
    check("order is neither sorted by code nor in judge order", codes != sorted(codes) and order != sorted(order))
    check("replies in both sheets are counted and marked", "also in the 24-reply sheet: 3 " in o and {p["code"] for p in pk if p["also_in_24_sheet"] == "yes"} == set(bad[:3]))
    check("pick file has no model or status column", list(pk[0]) == ["sheet_order", "code", "doc", "also_in_24_sheet"])
    raw = (out / H.SHEET).read_bytes(); cl, sx, z = cells(raw)
    check("18 blocks, blind codes, right order", [v for v in cl.values() if v.startswith("REPLY ")] == [f"REPLY {i} of 18:  {c}   ({by[c]['doc']})" for i, c in enumerate(codes, 1)])
    check("every problem shown, in order", [v for k, v in cl.items() if k[0] == "A" and re.match(r"\d+\. ", v)] == [f"{k}. {t}" for c in codes for k, t in enumerate(by[c]["problems"], 1)])
    check("the right 4 flaws under each reply", [v for k, v in cl.items() if k[0] == "C" and v.startswith("Changed DOC")] == [f"Changed {by[c]['doc']} {t}." for c in codes for t in "DLCW"])
    check("72 empty mark boxes, 'of 72 flaws', only 0 to 3 allowed", len(re.findall(r'<c r="F\d+" s="8"/>', sx)) == 72 and not re.search(r'<c r="F\d+" s="8"[^/>]*>', sx) and "of 72 flaws" in cl.values() and "<formula1>0</formula1><formula2>3</formula2>" in sx)
    allt = "\n".join(z.read(n).decode("utf-8", "replace") for n in z.namelist() if n != "xl/theme/theme1.xml").lower()
    check("no judge answer, model name, status or 'unusable' word in the sheet file", not any(w in allt for w in [SECRET.lower(), "invalid", "judge", "unusable", "qwen", "mistral", "gemini"]))
    check("no judge answer in any output or on the screen", SECRET not in o and all(SECRET.encode() not in p.read_bytes() for p in out.iterdir()))
    ocl, osx, oz = cells((ROUND / "handcheck" / "handmark_round_24_easy_layout.xlsx").read_bytes())
    part = lambda s, t: re.search(rf"<{t}>.*?</{t}>", s, re.S).group(0)
    check("layout equals the 24-reply sheet (styles, widths, instructions, headings)", z.read("xl/styles.xml") == oz.read("xl/styles.xml") and part(sx, "cols") == part(osx, "cols") and all(cl[f"A{i}"] == ocl[f"A{i}"] for i in (1, 2, 3, 4, 5, 6, 7, 10)))
    import_ok = True
    b4 = {p.name: p.read_bytes() for p in out.iterdir()}; c, o = go(inp, out)
    check("second build refused, files unchanged", c == 2 and b4 == {p.name: p.read_bytes() for p in out.iterdir()})
    i0, o0, _, _ = fake("none", overlap=0); c, o = go(i0, o0); check("no reply in both sheets: 0", c == 0 and "sheet: 0 []" in o, o)
    def stops(name, expect, argv=("--build", "--i-approve"), pin=None, **k):
        i, ou, _, _ = fake(name, **k)
        if pin: i[pin] = (i[pin][0], "0" * 64)
        c, o = go(i, ou, argv); check(f"{name}: stopped, nothing written", c == 2 and expect in o and not list(ou.iterdir()) and SECRET not in o, o)
    stops("no_approve", "--i-approve", argv=("--build",))
    for p in ("replies", "judge_status", "flaws", "pick24"): stops("pin_" + p, "hash differs", pin=p)
    stops("wrong_number", "expected 18", n_bad=17)
    stops("model_name", "model name", edit=lambda rs: [r["problems"].append("As Gemini says.") for r in rs])
    stops("bad_char", "Excel cannot store", edit=lambda rs: [r["problems"].append("a\x0bb") for r in rs])
except (Exception, SystemExit):
    traceback.print_exc(file=sys.stdout); check("no crash", False)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
check("real files unchanged, no new file in handcheck18/", snap() == BEFORE and sorted(p.name for p in HC.iterdir()) == NAMES)
check("temp folder removed", not TMP.exists())
print(f"\n{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
