"""Offline FAKE tests for build_handcheck_round.py (2026-12-24). No network, no key, no judge answers. The real judge inputs and the real
code key are only hashed; the pick is tried on fake replies only, inside tests/_tmp_handcheck/ (removed at the end).
Run from paid_round_2026-12-22/handcheck/:  python -I tests/test_build_handcheck_round.py"""
import sys
sys.dont_write_bytecode = True
import contextlib, csv, hashlib, importlib.util, io, json, random, re, shutil, socket, traceback, zipfile
import urllib.request                                # loaded before the network is blocked (ssl needs the real socket)
import xml.etree.ElementTree as ET
from pathlib import Path

HC = Path(__file__).resolve().parent.parent
ROUND, ROOT = HC.parent, HC.parent.parent
TMP = HC / "tests" / "_tmp_handcheck"


def _no_net(*a, **k):
    raise RuntimeError("network blocked in tests")


socket.socket = _no_net
sha = lambda b: hashlib.sha256(b).hexdigest()


def snapshot():
    files = [p for d in (ROUND / "parsed", ROUND / "judge_inputs", ROUND / "judge", ROOT / "handcheck2_2026-12-20", ROOT / "judge_2026-12-16")
             for p in d.rglob("*") if p.is_file()] + [HC / "build_handcheck_round.py", ROUND / "CHANGES.md"]
    s = {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in sorted(files)}
    s["(files in handcheck/)"] = str(sorted(p.name for p in HC.iterdir()))
    return s


BEFORE = snapshot()
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond)); print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(detail)[:500]})" if detail != "" and not cond else ""))


DOCS = [f"DOC-{i:02d}" for i in range(1, 25)]
ALPHA = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def fake(name, edit=None):
    """480 fake replies with codes; replica 1 of Flash-Lite has no problems for six documents. Returns (inputs, folder, rows)."""
    d = TMP / name; (d / "out").mkdir(parents=True)
    rng, rows = random.Random(5), []
    codes = rng.sample(["P-" + a + b + c + e for a in ALPHA for b in ALPHA for c in "23456" for e in "789AB"], 480)
    for m in H.MODELS:
        for doc in DOCS:
            for r in range(1, 6):
                i = len(rows)
                n = 0 if (m.endswith("lite") and r == 1 and doc in DOCS[:6]) else 1 + i % 4
                rows.append(dict(code=codes[i], model=m, doc=doc, replica=r, problems=[f'"Fake quote {i}-{k} <&>" - clashes with a part.' for k in range(1, n + 1)]))
    if edit:
        edit(rows)
    order = rows[:]; rng.shuffle(order)
    rep = "".join(json.dumps(dict(judge_order=i, code=r["code"], doc=r["doc"], n_problems=len(r["problems"]), problems=r["problems"], user_sha256="x"),
                             ensure_ascii=False) + "\n" for i, r in enumerate(order, 1)).encode("utf-8")
    key = ("code,call_id,model,doc,replica,attempt,raw_file\n" + "".join(f"{r['code']},{r['model']}|{r['doc']}|r{r['replica']},{r['model']},{r['doc']},"
           f"{r['replica']},1,raw/x\n" for r in rows)).encode("utf-8")
    fl = "".join(json.dumps(dict(flaw_id=f"{doc[-2:]}-{t}1", doc=doc, changed_sentence=f"Changed {doc} {t}.", other_sentence=f"Other {doc} {t}.",
                                 clash=f"Clash {t}.")) + "\n" for doc in DOCS for t in "DLCW").encode("utf-8")
    inputs = {}
    for n, b in (("replies", rep), ("code_key", key), ("flaws", fl)):
        (d / n).write_bytes(b); inputs[n] = (d / n, sha(b))
    return inputs, d / "out", rows


def go(inputs, out, argv=("--pick", "--i-approve")):
    s = io.StringIO()
    with contextlib.redirect_stdout(s), contextlib.redirect_stderr(s):
        try:
            c = H.run(list(argv), inputs, out)
        except SystemExit as e:
            c = e.code
    return c, s.getvalue()


def cells(path):
    """{cell: text} plus the raw sheet xml, read straight from the xlsx."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(io.BytesIO(path.read_bytes())); sx = z.read("xl/worksheets/sheet1.xml")
    ss = [si.find(ns + "t").text for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    return {c.get("r"): ss[int(c.find(ns + "v").text)] for c in ET.fromstring(sx).iter(ns + "c") if c.get("t") == "s"}, sx.decode("utf-8"), z


if TMP.exists():
    shutil.rmtree(TMP)
try:
    spec = importlib.util.spec_from_file_location("hc_under_test", HC / "build_handcheck_round.py")
    H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)       # inside the try: a crash here is a FAIL too
    # real constants, hashes only
    check("real inputs have the pinned hashes", all(sha(p.read_bytes()) == h for p, h in H.REAL_INPUTS.values()))
    check("seed, models, 6 per model as approved", H.SEED == "20261224|handcheck" and len(H.MODELS) == 4 and H.PER_MODEL == 6)

    inputs, out, rows = fake("happy")
    c, o = go(inputs, out)
    check("happy: exit 0, exactly three files", c == 0 and sorted(p.name for p in out.iterdir()) == sorted([H.SHEET, H.PICK, H.HASHES]), o)
    by = {r["code"]: r for r in rows}
    pk = list(csv.DictReader(open(out / H.PICK, encoding="utf-8")))
    got = [by[p["code"]] for p in pk]
    check("pick: 24 replies, 6 per model, each document once", len(got) == 24 and sorted(r["model"] for r in got) == sorted(H.MODELS * 6) and {r["doc"] for r in got} == set(DOCS))
    check("pick: every reply has problems", all(r["problems"] for r in got))
    rng = random.Random("20261224|handcheck"); docs = DOCS[:]; rng.shuffle(docs); want = []       # the rule written out again
    for i, doc in enumerate(docs):
        want.append(rng.choice([r for r in rows if r["doc"] == doc and r["model"] == H.MODELS[i // 6] and r["problems"]])["code"])
    rng.shuffle(want)
    check("pick: equals the approved rule, worked out separately", [p["code"] for p in pk] == want)
    ms = [r["model"] for r in got]
    check("sheet order is shuffled, not in model blocks", sum(a != b for a, b in zip(ms, ms[1:])) > 6)
    check("pick file has no model column", list(pk[0]) == ["sheet_order", "code", "doc"])

    cl, sx, z = cells(out / H.SHEET)
    heads = [v for k, v in cl.items() if v.startswith("REPLY ")]
    check("sheet: 24 reply blocks in pick order, blind codes", heads == [f"REPLY {i} of 24:  {p['code']}   ({p['doc']})" for i, p in enumerate(pk, 1)])
    a_texts = [v for k, v in cl.items() if k.startswith("A")]
    check("sheet: every problem of every picked reply, numbered, in order",
          [v for v in a_texts if re.match(r"\d+\. ", v)] == [f"{k}. {t}" for r in got for k, t in enumerate(r["problems"], 1)])
    check("sheet: the document's 4 flaws under each reply", [v for k, v in cl.items() if k.startswith("C") and v.startswith("Changed DOC")] == [f"Changed {r['doc']} {t}." for r in got for t in "DLCW"])
    boxes = re.findall(r'<c r="F\d+" s="8"/>', sx)
    check("sheet: 96 empty yellow boxes; 'of 96 flaws'", len(boxes) == 96 and "of 96 flaws" in cl.values() and '<c r="F' in sx and not re.search(r'<c r="F\d+" s="8"[^/]*>', sx.replace("/>", "\0")))
    check("sheet: only whole numbers 0 to 3 can be typed", 'type="whole"' in sx and "<formula1>0</formula1><formula2>3</formula2>" in sx)
    alltext = "\n".join(z.read(n).decode("utf-8", "replace") for n in z.namelist() if n != "xl/theme/theme1.xml").lower()
    check("sheet: no model name, reply id, score or judge word anywhere in the file",
          not any(w in alltext for w in list(H.MODELS) + ["qwen", "mistral", "gemini", "|r", "raw/", "judge", "score"]))
    # same layout as the 20 December sheet (real, blank file)
    ocl, osx, oz = cells(ROOT / "handcheck2_2026-12-20" / "handmark_check2_10_easy_layout.xlsx")
    part = lambda s, t: re.search(rf"<{t}>.*?</{t}>", s, re.S).group(0)
    check("layout: styles, column widths and instruction rows equal the 20 December sheet",
          z.read("xl/styles.xml") == oz.read("xl/styles.xml") and part(sx, "cols") == part(osx, "cols") and all(cl[f"A{i}"] == ocl[f"A{i}"] for i in (1, 2, 3, 4, 5, 6, 7, 10)))
    check("screen: no code, model, document or text", not any(w in o for w in [p["code"] for p in pk] + list(H.MODELS) + ["DOC-", "Fake quote"]), o)
    hs = {r["file"]: r["sha256"] for r in csv.DictReader(open(out / H.HASHES, encoding="utf-8"))}
    check("hash file holds the sheet's and the pick's true hash", all(hs[f] == sha((out / f).read_bytes()) and hs[f] in o for f in (H.SHEET, H.PICK)))

    before = {p.name: p.read_bytes() for p in out.iterdir()}
    c, o = go(inputs, out)
    check("again: refused, all three files unchanged", c == 2 and "never overwritten" in o and before == {p.name: p.read_bytes() for p in out.iterdir()})
    i2, o2, _ = fake("again"); go(i2, o2)
    check("same input, new folder: byte-identical sheet and pick", all((o2 / f).read_bytes() == before[f] for f in (H.SHEET, H.PICK)))
    for f in (H.SHEET, H.PICK, H.HASHES):
        i3, o3, _ = fake("exists_" + f[:9] + f[-4:].strip(".")); (o3 / f).write_bytes(b"mine"); c, o = go(i3, o3)
        check(f"only {f} exists: refused, nothing else written", c == 2 and [p.name for p in o3.iterdir()] == [f] and (o3 / f).read_bytes() == b"mine")

    def stops(name, edit, expect, argv=("--pick", "--i-approve"), pin=None):
        i, ou, _ = fake(name, edit)
        if pin:
            i[pin] = (i[pin][0], "0" * 64)
        c, o = go(i, ou, argv)
        check(f"{name}: stopped, nothing written, no text shown", c == 2 and expect in o and not list(ou.iterdir()) and "Fake quote" not in o, o)
    stops("no_approve", None, "--i-approve", argv=("--pick",))
    for p in ("replies", "code_key", "flaws"):
        stops("pin_" + p, None, "hash differs", pin=p)
    # the pair (first shuffled document, first model) loses all its problems
    stops("empty_pair", lambda rs: [r.update(problems=[]) for r in rs if r["doc"] == docs[0] and r["model"] == H.MODELS[0]], "no reply with problems")
    stops("model_name_in_text", lambda rs: [r["problems"].append("As Gemini says.") for r in rs if r["problems"]], "model name")
    stops("bad_character", lambda rs: [r["problems"].append("a\x0bb") for r in rs if r["problems"]], "Excel cannot store")
    i, ou, rs = fake("one_left", lambda rs: [r.update(problems=[]) for r in rs if r["replica"] != 4])
    c, o = go(i, ou)
    check("only one reply per pair has problems: exactly that one is taken", c == 0 and {next(r["replica"] for r in rs if r["code"] == p["code"]) for p in csv.DictReader(open(ou / H.PICK, encoding="utf-8"))} == {4})
except (Exception, SystemExit):  # noqa: BLE001 - a crash is a FAIL; the before/after check below still runs
    traceback.print_exc(file=sys.stdout); check("no crash in the cases", False)
finally:
    shutil.rmtree(TMP, ignore_errors=True)

AFTER = snapshot()
dg = [sha(json.dumps(s, sort_keys=True).encode()) for s in (BEFORE, AFTER)]
print(f"[before/after] real files hashed: {len(BEFORE) - 1} before, {len(AFTER) - 1} after\n[before/after] digest before {dg[0]}\n[before/after] digest after  {dg[1]}")
check("real files unchanged, no new file in handcheck/", BEFORE == AFTER, [k for k in set(BEFORE) | set(AFTER) if BEFORE.get(k) != AFTER.get(k)][:5])
check("temp folder removed", not TMP.exists())
print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
sys.exit(0 if all(RESULTS) else 1)
