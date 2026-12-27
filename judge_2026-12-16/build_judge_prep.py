"""Build the judge inputs, the practice/test samples and the hand-marking sheets.
Reads (read-only): answer_key_study.json, parsed_pilot_2026-12-16.jsonl, clash_sentences_v1_DRAFT.json.
No network, no model calls, never opens .env. Prints counts and hashes only, never reply text.
Sampling uses only call_id / doc / model / replica (no reply content). Seed 20261216.
Refuses to overwrite any output that already exists."""
import csv, hashlib, json, random, re, sys, zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

sys.dont_write_bytecode = True
ROOT = Path(r"d:\Documents\UNI-Year 5\Research_Proj_Code")
HERE = ROOT / "judge_2026-12-16"
KEY = ROOT / "corpus_main" / "flaw_build" / "answer_key_study.json"
PARSED = ROOT / "pilot5_results_2026-12-16" / "parsed_pilot_2026-12-16.jsonl"
CLASH = HERE / "clash_sentences_v1_DRAFT.json"
KEY_SHA = "f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a"
PARSED_SHA = "561ca541f5a3424c78cace5f35ff0fb49029f2669fcfb4eb02eb0b57d764d50f"
SEED = 20261216
OUT = {n: HERE / n for n in ("judge_inputs_2026-12-16.jsonl", "sample_ids.csv", "handmark_practice.xlsx",
                             "handmark_test.xlsx", "handmark_code_key_2026-12-16.csv")}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def stop(msg): sys.exit("STOP: " + msg)

for p in OUT.values():
    if p.exists(): stop(f"{p.name} already exists")
if sha(KEY) != KEY_SHA: stop("answer key hash is not f20201b5...")
if sha(PARSED) != PARSED_SHA: stop("parsed_pilot hash is not 561ca541...")

key = json.loads(KEY.read_text(encoding="utf-8"))
clash = json.loads(CLASH.read_text(encoding="utf-8"))["clash"]
recs = [json.loads(l) for l in open(PARSED, encoding="utf-8")]

# ---------- 2. judge inputs ----------
def group(f):
    if f["slot"] != "S4": return f["slot"]
    if f["type"].endswith("(close)"): return "S4 close"
    if f["type"].endswith("(far)"): return "S4 far"
    stop(f"{f['id']}: S4 type without (close)/(far)")
inputs = []
for f in key:
    if f["anchor_same_sentence"] and group(f) != "S4 close": stop(f"{f['id']}: same-sentence anchor outside S4 close")
    inputs.append({"flaw_id": f["id"], "doc": f["doc"], "changed_sentence": f["new_sentence"],
                   "other_sentence": "same sentence" if f["anchor_same_sentence"] else f["anchor"],
                   "clash": clash[group(f)]})
by_doc = {}
for i in inputs: by_doc.setdefault(i["doc"], []).append(i)
if len(inputs) != 96 or len({i["flaw_id"] for i in inputs}) != 96: stop("not 96 unique flaws")
if len(by_doc) != 24 or any(len(v) != 4 for v in by_doc.values()): stop("not 24 docs x 4 flaws")
with open(OUT["judge_inputs_2026-12-16.jsonl"], "w", encoding="utf-8", newline="\n") as fh:
    for i in inputs: fh.write(json.dumps(i, ensure_ascii=False) + "\n")

# ---------- 3. samples ----------
rng = random.Random(SEED)
models = sorted({r["model"] for r in recs}); docs = sorted(by_doc)
cell = {}
for r in recs: cell.setdefault((r["doc"], r["model"]), []).append(r["call_id"])
for v in cell.values(): v.sort()
if len(recs) != 360 or len(models) != 3 or len(cell) != 72 or any(len(v) != 5 for v in cell.values()):
    stop("parsed data is not 3 models x 24 docs x 5 replicas")
# test: each model drops 4 docs (12 distinct docs dropped once) -> 20 docs per model, every doc 2 or 3 times
d = docs[:]; rng.shuffle(d)
dropped = {m: set(d[4 * k:4 * k + 4]) for k, m in enumerate(models)}
test = [rng.choice(cell[(doc, m)]) for m in models for doc in docs if doc not in dropped[m]]
# practice: 20 distinct docs, 7/7/6 per model, replicas not in test
d = docs[:]; rng.shuffle(d); d = d[:20]
sizes = [7, 7, 6]; rng.shuffle(sizes)
tset, practice, pos = set(test), [], 0
for m, n in zip(models, sizes):
    for doc in d[pos:pos + n]:
        practice.append(rng.choice([c for c in cell[(doc, m)] if c not in tset]))
    pos += n
by_id = {r["call_id"]: r for r in recs}
tm, td = Counter(by_id[c]["model"] for c in test), Counter(by_id[c]["doc"] for c in test)
ok = (len(test) == 60 == len(set(test)) and len(practice) == 20 == len(set(practice)) and not tset & set(practice)
      and all(tm[m] == 20 for m in models) and len(td) == 24 and min(td.values()) >= 2)
if not ok: stop("sample checks failed")
with open(OUT["sample_ids.csv"], "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["call_id", "set"])
    for c in sorted(practice): w.writerow([c, "practice"])
    for c in sorted(test): w.writerow([c, "test"])

# ---------- 4. hand-marking sheets ----------
ALPHA = "ACDEFGHJKMNPQRTUVWXY3479"
codes = set()
def new_code():
    while True:
        c = "R-" + "".join(rng.choice(ALPHA) for _ in range(4))
        if c not in codes: codes.add(c); return c
ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
n_illegal = 0
def clean(s):
    global n_illegal
    n_illegal += len(ILLEGAL.findall(s)); return ILLEGAL.sub("", s)
def problem_text(r):
    if not r["problems"]: return "(no problems listed)"
    return "\n".join(f"{k}. {p}" for k, p in enumerate(r["problems"], 1))

HEAD = ["Reply code", "Document", "Problem list (numbered)"]
for k in range(1, 5): HEAD += [f"Flaw {k} id", f"Flaw {k} changed sentence", f"Flaw {k} other sentence", f"Flaw {k} clash", f"Flaw {k} My mark"]
WIDTH = [10, 9, 90] + [8, 40, 40, 35, 9] * 4
README = [
    "Hand-marking sheet (judge check, 16 Dec 2026). Fill only the 'My mark' columns.",
    "",
    "One row per reply. The reply code hides the model and call id; the key is kept in a separate file.",
    "For each of the document's 4 planted flaws, enter one number in 'My mark':",
    "0 = not found",
    "1 = pointed at it: a numbered problem quotes or clearly refers to the changed or the other sentence, for any reason",
    "2 = understood: the same problem says that sentence does not fit / is wrong / contradicts / is not supported, and the reason is the clash",
    "3 = fully explained: as 2, and the same problem clearly names both sides of the clash",
    "",
    "Use one numbered problem per flaw; do not combine problems. Use only what the problem list says.",
    "'same sentence' means both sides of the clash are inside the changed sentence.",
    "The clash wording comes from clash_sentences_v1_DRAFT.json (DRAFT, not yet approved).",
]

def col(i):
    s = ""
    i += 1
    while i: i, r = divmod(i - 1, 26); s = chr(65 + r) + s
    return s
def cellxml(ref, val, style):
    return f'<c r="{ref}" t="inlineStr" s="{style}"><is><t xml:space="preserve">{escape(clean(val))}</t></is></c>'
def sheet_xml(rows, widths=None, marks=None, freeze=False):
    x = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
         '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">']
    if freeze: x.append('<sheetViews><sheetView workbookViewId="0"><pane xSplit="2" ySplit="1" topLeftCell="C2" activePane="bottomRight" state="frozen"/></sheetView></sheetViews>')
    if widths: x.append("<cols>" + "".join(f'<col min="{i+1}" max="{i+1}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths)) + "</cols>")
    x.append("<sheetData>")
    for ri, row in enumerate(rows, 1):
        cells = []
        for ci, v in enumerate(row):
            style = 2 if (freeze and ri == 1) else (3 if marks and ci in marks else 1)
            if v == "" and not (marks and ci in marks): continue
            ref = f"{col(ci)}{ri}"
            cells.append(f'<c r="{ref}" s="{style}"/>' if v == "" else cellxml(ref, v, style))
        x.append(f'<row r="{ri}">' + "".join(cells) + "</row>")
    x.append("</sheetData>")
    if marks:
        sq = " ".join(f"{col(c)}2:{col(c)}{len(rows)}" for c in sorted(marks))
        x.append(f'<dataValidations count="1"><dataValidation type="whole" allowBlank="1" showErrorMessage="1" '
                 f'errorTitle="My mark" error="Enter 0, 1, 2 or 3." sqref="{sq}"><formula1>0</formula1><formula2>3</formula2></dataValidation></dataValidations>')
    x.append("</worksheet>")
    return "".join(x)
STYLES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
          '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
          '<fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
          '<fill><patternFill patternType="solid"><fgColor rgb="FFD9E1F2"/></patternFill></fill>'
          '<fill><patternFill patternType="solid"><fgColor rgb="FFFFF2CC"/></patternFill></fill></fills>'
          '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="4">'
          '<xf/><xf applyAlignment="1"><alignment wrapText="1" vertical="top"/></xf>'
          '<xf fontId="1" fillId="2" applyFont="1" applyFill="1" applyAlignment="1"><alignment wrapText="1" vertical="top"/></xf>'
          '<xf fillId="3" applyFill="1" applyAlignment="1"><alignment wrapText="1" vertical="top"/></xf></cellXfs></styleSheet>')
def write_xlsx(path, rows):
    marks = {HEAD.index(f"Flaw {k} My mark") for k in range(1, 5)}
    parts = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Marks" sheetId="1" r:id="rId1"/><sheet name="Read me" sheetId="2" r:id="rId2"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": STYLES,
        "xl/worksheets/sheet1.xml": sheet_xml([HEAD] + rows, WIDTH, marks, freeze=True),
        "xl/worksheets/sheet2.xml": sheet_xml([[l] for l in README], [140]),
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, t in parts.items():   # fixed timestamp so the file hash is reproducible
            z.writestr(zipfile.ZipInfo(n, date_time=(2026, 12, 16, 0, 0, 0)), t.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
def read_back(path):
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as z:
        for n in z.namelist(): ET.fromstring(z.read(n))           # every part is well-formed XML
        root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    out = []
    for row in root.find("m:sheetData", ns):
        vals = {}
        for c in row:
            t = c.find("m:is/m:t", ns)
            vals[re.match(r"[A-Z]+", c.get("r")).group()] = t.text if t is not None and t.text else ""
        out.append([vals.get(col(i), "") for i in range(len(HEAD))])
    return out

key_rows, too_long = [], 0
for setname, ids, fname in (("practice", practice, "handmark_practice.xlsx"), ("test", test, "handmark_test.xlsx")):
    order = sorted(ids); rng.shuffle(order)
    rows = []
    for cid in order:
        r = by_id[cid]; code = new_code()
        key_rows.append([code, cid, setname])
        pt = problem_text(r); too_long += len(pt) > 32767
        row = [code, r["doc"], pt]
        for f in by_doc[r["doc"]]: row += [f["flaw_id"], f["changed_sentence"], f["other_sentence"], f["clash"], ""]
        rows.append(row)
    write_xlsx(OUT[fname], rows)
    back = read_back(OUT[fname])
    expect = [HEAD] + [[clean(v) for v in row] for row in rows]
    if back != expect: stop(f"{fname} read-back differs from what was written")
if too_long: stop(f"{too_long} problem lists longer than Excel's 32767-character cell limit")
with open(OUT["handmark_code_key_2026-12-16.csv"], "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["reply_code", "call_id", "set"]); w.writerows(key_rows)

# ---------- report (counts and hashes only) ----------
print("judge inputs:", len(inputs), "| by group:", dict(sorted(Counter(group(f) for f in key).items())),
      "| 'same sentence':", sum(i["other_sentence"] == "same sentence" for i in inputs))
print("test:", len(test), "| per model:", dict(tm), "| docs covered:", len(td), "| per doc min/max:", min(td.values()), max(td.values()))
pm, pd = Counter(by_id[c]["model"] for c in practice), Counter(by_id[c]["doc"] for c in practice)
print("practice:", len(practice), "| per model:", dict(pm), "| distinct docs:", len(pd), "| overlap with test:", len(tset & set(practice)))
print("replies with 0 problems -> practice:", sum(by_id[c]["n_problems"] == 0 for c in practice), "test:", sum(by_id[c]["n_problems"] == 0 for c in test))
print("codes:", len(codes), "unique | illegal XML characters removed:", n_illegal, "| xlsx read-back: OK")
for n, p in OUT.items(): print(f"{sha(p)}  {n}")
