"""build_handcheck2.py (2026-12-20): pick 10 new replies for hand marking and write a blank marking sheet in the
layout of judge_2026-12-16/handmark_test_10_easy_layout.xlsx. No network, no model calls, no key.

Reads (read only):
  pilot5_results_2026-12-16/parsed_pilot_2026-12-16.jsonl  (call_id, doc, model, problems)
  judge_2026-12-16/sample_ids.csv                          (call_id only: the 80 replies already on a sheet)
  judge_2026-12-16/judge_inputs_2026-12-16.jsonl           (flaw_id, doc, changed/other sentence, what does not fit)
  judge_2026-12-16/handmark_test_10_easy_layout.xlsx       (styles.xml and theme1.xml copied byte for byte; the
                                                            label texts below were copied from its header rows)
Never reads: any judge answer, calls.jsonl, handcheck_pick_2026-12-19.csv, the code key or any mark.

Pick (user's choices 2026-12-20): Gemini and Nemotron only; leave out all 80 replies in sample_ids.csv (covers the
20 practice and the 10 hand-checked) and every reply to DOC-15 and DOC-22. Seed 20261220: shuffle the remaining
documents, take 10 (one reply each, so 10 different documents), give 5 to each model in a shuffled order, then pick
one replica at random. Codes H2-xxxx (random, new prefix, so no clash with the R- codes). Sheet order shuffled.

Writes (new folder only): handmark_check2_10_easy_layout.xlsx (no model names, no call ids, no judge values),
handcheck2_code_key_2026-12-20.csv (reply_code, call_id; keep away from the marker), hashes_2026-12-20.csv.
Prints only counts per model and file hashes.
"""
import csv, hashlib, io, json, math, random, re, sys, textwrap, zipfile
from pathlib import Path
from xml.sax.saxutils import escape

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PARSED = ROOT / "pilot5_results_2026-12-16" / "parsed_pilot_2026-12-16.jsonl"
SAMPLE = ROOT / "judge_2026-12-16" / "sample_ids.csv"
INPUTS = ROOT / "judge_2026-12-16" / "judge_inputs_2026-12-16.jsonl"
TEMPLATE = ROOT / "judge_2026-12-16" / "handmark_test_10_easy_layout.xlsx"
SEED = 20261220
MODELS = {"gemini-3.5-flash-lite": "Gemini", "nvidia/nemotron-3-ultra-550b-a55b:free": "Nemotron"}
EXCLUDE_DOCS = {"DOC-15", "DOC-22"}
N_PER_MODEL = 5
OUT_XLSX = HERE / "handmark_check2_10_easy_layout.xlsx"
OUT_KEY = HERE / "handcheck2_code_key_2026-12-20.csv"
OUT_HASH = HERE / "hashes_2026-12-20.csv"
FORBIDDEN_ON_SHEET = ["gemini", "nemotron", "muse-ember", "muse ember", "flash-lite", "nvidia", "meta/", "judge"]
ZIP_TIME = (2026, 12, 20, 0, 0, 0)

# label texts copied from the template's rows 1-7, 10, 15, 16
T_HEAD = "HOW TO MARK: for each flaw, read the reply's problems above it, then type 0, 1, 2 or 3 in the yellow box."
T_SCALE = ["0 = not found (no problem points at either sentence)",
           '1 = points at it, but the reason is wrong (e.g. "risk", "vague")',
           "2 = right reason (it clashes / is wrong), but only ONE side is named",
           "3 = right reason AND both sides are named"]
T_EXPLAIN = ("So the marking works like this\r\n\r\nTake one planted flaw from the key.\r\n"
             "Look through the model's problem list for a problem that matches it.\r\nGive a mark for how well that problem matches.")
T_PLIST = "PROBLEM LIST (what the model said) - The problem list is what the model wrote"
T_KEYROW = ("Reply, Flaw, Changed sentence and Other sentence are your answer key.   "
            "YOUR MARK = did the model's problem list find this planted flaw, and how well?")
T_COLS = ["Reply", "Flaw", "Changed sentence (where the flaw sits)", "Other sentence (what it clashes with)",
          "What does not fit", "YOUR MARK"]
ALPHABET = "ACEFHJKMNPRTVWXY3479"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pick():
    parsed = [json.loads(l) for l in PARSED.read_text(encoding="utf-8").splitlines()]
    seen = {r["call_id"] for r in csv.DictReader(SAMPLE.open(encoding="utf-8"))}
    if len(seen) != 80:
        raise SystemExit(f"STOP: sample_ids.csv has {len(seen)} ids, expected 80")
    pool = sorted((r for r in parsed if r["model"] in MODELS and r["call_id"] not in seen
                   and r["doc"] not in EXCLUDE_DOCS), key=lambda r: r["call_id"])
    rng = random.Random(SEED)
    docs = sorted({r["doc"] for r in pool})
    rng.shuffle(docs)
    docs = docs[:2 * N_PER_MODEL]
    who = [m for m in sorted(MODELS) for _ in range(N_PER_MODEL)]
    rng.shuffle(who)
    picks = []
    for d, m in zip(docs, who):
        cands = [r for r in pool if r["doc"] == d and r["model"] == m]
        if not cands:
            raise SystemExit(f"STOP: no candidate for {d} / {MODELS[m]}")
        picks.append(rng.choice(cands))
    codes = set()
    while len(codes) < len(picks):
        codes.add("H2-" + "".join(rng.choice(ALPHABET) for _ in range(4)))
    codes = sorted(codes)
    rng.shuffle(codes)
    for r, c in zip(picks, codes):
        r["_code"] = c
    rng.shuffle(picks)                        # sheet order
    return picks, pool, seen


def prob_ht(text):
    return 15 * max(2, math.ceil(len(text) / 130)) + 3


def flaw_ht(c, d, e):
    n = max(len(textwrap.wrap(c, 38)), len(textwrap.wrap(d, 38)), len(textwrap.wrap(e, 31)), 1)
    return 15 * n + 3.95


class Sheet:
    def __init__(self):
        self.ss, self.idx, self.rows, self.merges, self.marks = [], {}, [], [], []

    def s(self, text):
        if text not in self.idx:
            self.idx[text] = len(self.ss); self.ss.append(text)
        return self.idx[text]

    def row(self, r, cells, ht=None):
        """cells: list of (col, style, text or None or ('f', formula))"""
        out = []
        for col, st, v in cells:
            ref = f"{col}{r}"
            if v is None or v == "":
                out.append(f'<c r="{ref}" s="{st}"/>')
            elif isinstance(v, tuple):
                out.append(f'<c r="{ref}" s="{st}"><f>{escape(v[1])}</f><v>0</v></c>')
            else:
                out.append(f'<c r="{ref}" s="{st}" t="s"><v>{self.s(v)}</v></c>')
        h = f' ht="{ht}" customHeight="1"' if ht else ""
        self.rows.append(f'<row r="{r}" spans="1:6"{h}>{"".join(out)}</row>')


def build_sheet(picks, flaws_by_doc):
    sh = Sheet()
    full = lambda st, text, st2=10: [("A", st, text)] + [(c, st2, None) for c in "BCDEF"]
    sh.row(1, [("A", 1, T_HEAD)], 15.75)
    for i, t in enumerate(T_SCALE):
        sh.row(2 + i, [("A", 2, t)])
    r = 9
    blocks = []
    for n, p in enumerate(picks, 1):
        sh.row(r, full(12, f"REPLY {n} of {len(picks)}:  {p['_code']}   ({p['doc']})", 13), 21.95); sh.merges.append(f"A{r}:F{r}"); r += 1
        sh.row(r, full(14, T_PLIST)); sh.merges.append(f"A{r}:F{r}"); r += 1
        probs = [f"{k}. {t}" for k, t in enumerate(p["problems"], 1)] or ["(the model listed no problems)"]
        for t in probs:
            sh.row(r, full(9, t), prob_ht(t)); sh.merges.append(f"A{r}:F{r}"); r += 1
        sh.row(r, full(11, T_KEYROW), 30); sh.merges.append(f"A{r}:F{r}"); r += 1
        sh.row(r, [(c, 5, t) for c, t in zip("ABCDEF", T_COLS)], 30); r += 1
        fl = flaws_by_doc[p["doc"]]
        if len(fl) != 4:
            raise SystemExit(f"STOP: {p['doc']} has {len(fl)} flaws, expected 4")
        for f in fl:
            sh.row(r, [("A", 6, p["_code"]), ("B", 6, f["flaw_id"]), ("C", 7, f["changed_sentence"]),
                       ("D", 7, f["other_sentence"]), ("E", 7, f["clash"]), ("F", 8, None)],
                   flaw_ht(f["changed_sentence"], f["other_sentence"], f["clash"]))
            sh.marks.append(f"F{r}"); r += 1
        blocks.append(p["_code"])
        r += 1                                 # blank row between blocks, as in the template
    last = r - 2
    n_flaws = len(sh.marks)
    sh_rows_before, sh_rows_after = sh.rows[:5], sh.rows[5:]   # rows 6-7 written now that the mark range is known
    sh.rows = sh_rows_before
    sh.row(6, [("A", 16, "Marks filled:"), ("B", 10, None), ("C", 4, ("f", f"SUMPRODUCT(--ISNUMBER(F9:F{last + 2}))")),
               ("D", 3, f"of {n_flaws} flaws")], 15.75)
    sh.row(7, full(15, T_EXPLAIN), 80.1)
    sh.rows += sh_rows_after
    sh.merges = ["A6:B6", "A7:F7"] + sh.merges
    cols = ('<cols><col min="1" max="1" width="107.28515625" customWidth="1"/><col min="2" max="2" width="5.85546875" customWidth="1"/>'
            '<col min="3" max="3" width="40" customWidth="1"/><col min="4" max="4" width="39.85546875" customWidth="1"/>'
            '<col min="5" max="5" width="33.28515625" customWidth="1"/><col min="6" max="6" width="5.7109375" customWidth="1"/></cols>')
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
           f'<dimension ref="A1:F{last}"/><sheetViews><sheetView tabSelected="1" workbookViewId="0">'
           '<pane ySplit="6" topLeftCell="A7" activePane="bottomLeft" state="frozen"/>'
           '<selection pane="bottomLeft" activeCell="F' + sh.marks[0][1:] + '" sqref="' + sh.marks[0] + '"/></sheetView></sheetViews>'
           '<sheetFormatPr defaultRowHeight="15"/>' + cols + '<sheetData>' + "".join(sh.rows) + '</sheetData>'
           f'<mergeCells count="{len(sh.merges)}">' + "".join(f'<mergeCell ref="{m}"/>' for m in sh.merges) + '</mergeCells>'
           '<dataValidations count="1"><dataValidation type="whole" allowBlank="1" showErrorMessage="1" errorTitle="Mark" '
           'error="Type 0, 1, 2 or 3 only." sqref="' + " ".join(sh.marks) + '"><formula1>0</formula1><formula2>3</formula2>'
           '</dataValidation></dataValidations><pageMargins left="0.75" right="0.75" top="1" bottom="1" header="0.5" footer="0.5"/></worksheet>')
    sst = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="{len(sh.ss)}" uniqueCount="{len(sh.ss)}">'
           + "".join(f'<si><t xml:space="preserve">{escape(t)}</t></si>' for t in sh.ss) + '</sst>')
    return xml, sst, sh, blocks


def write_xlsx(path, sheet_xml, sst_xml):
    t = zipfile.ZipFile(TEMPLATE)
    styles, theme = t.read("xl/styles.xml"), t.read("xl/theme/theme1.xml")
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
          '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
          '<Override PartName="/xl/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
          '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
          '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
          '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
          '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    wb = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><workbookPr/><bookViews><workbookView/></bookViews>'
          '<sheets><sheet name="Mark" sheetId="1" r:id="rId1"/></sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>')
    wbrels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
              '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
              '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>'
              '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
              '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/></Relationships>')
    core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            '<dc:creator>build_handcheck2.py</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">2026-12-20T00:00:00Z</dcterms:created>'
            '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-12-20T00:00:00Z</dcterms:modified></cp:coreProperties>')
    app = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
           '<Application>Microsoft Excel</Application></Properties>')
    parts = [("[Content_Types].xml", ct), ("_rels/.rels", rels), ("xl/workbook.xml", wb), ("xl/_rels/workbook.xml.rels", wbrels),
             ("xl/worksheets/sheet1.xml", sheet_xml), ("xl/theme/theme1.xml", theme), ("xl/styles.xml", styles),
             ("xl/sharedStrings.xml", sst_xml), ("docProps/core.xml", core), ("docProps/app.xml", app)]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts:
            zi = zipfile.ZipInfo(name, ZIP_TIME); zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data if isinstance(data, bytes) else data.encode("utf-8"))
    path.write_bytes(buf.getvalue())


def verify(picks, pool, seen, sh):
    """Checks only; prints nothing about which reply is which."""
    errs = []
    if [MODELS[p["model"]] for p in picks].count("Gemini") != N_PER_MODEL or [MODELS[p["model"]] for p in picks].count("Nemotron") != N_PER_MODEL:
        errs.append("not 5/5")
    if len({p["doc"] for p in picks}) != len(picks): errs.append("documents repeat")
    if any(p["doc"] in EXCLUDE_DOCS for p in picks): errs.append("DOC-15/22 picked")
    if any(p["call_id"] in seen for p in picks): errs.append("sample reply picked")
    if any(p["model"] not in MODELS for p in picks): errs.append("Muse picked")
    z = zipfile.ZipFile(OUT_XLSX)
    if z.testzip() is not None: errs.append("zip broken")
    sx, sst = z.read("xl/worksheets/sheet1.xml").decode(), z.read("xl/sharedStrings.xml").decode()
    low = (sx + sst).lower()
    for w in FORBIDDEN_ON_SHEET:
        if w.lower() in low: errs.append(f"sheet contains '{w.strip()}'")
    if any(p["call_id"].lower() in low for p in picks): errs.append("call id on sheet")
    if len(sh.marks) != 40: errs.append(f"{len(sh.marks)} mark boxes, expected 40")
    if any(re.search(rf'<c r="{m}"[^>]*>', sx) and not re.search(rf'<c r="{m}" s="8"/>', sx) for m in sh.marks): errs.append("a mark box is not empty")
    if z.read("xl/styles.xml") != zipfile.ZipFile(TEMPLATE).read("xl/styles.xml"): errs.append("styles differ from template")
    return errs


def main():
    if OUT_XLSX.exists() or OUT_KEY.exists():
        raise SystemExit("REFUSED: output already exists; never overwritten")
    picks, pool, seen = pick()
    flaws = [json.loads(l) for l in INPUTS.read_text(encoding="utf-8").splitlines()]
    by_doc = {}
    for f in flaws:
        by_doc.setdefault(f["doc"], []).append(f)       # judge_inputs order, as in the template (D1, L1, C1, W1 for DOC-02)
    sheet_xml, sst_xml, sh, _ = build_sheet(picks, by_doc)
    write_xlsx(OUT_XLSX, sheet_xml, sst_xml)
    with OUT_KEY.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["reply_code", "call_id"])
        for p in sorted(picks, key=lambda p: p["_code"]):
            w.writerow([p["_code"], p["call_id"]])
    errs = verify(picks, pool, seen, sh)
    if errs:
        print("CHECKS FAILED:", errs); sys.exit(1)
    from collections import Counter
    print("pool after exclusions:", dict(Counter(MODELS[r["model"]] for r in pool)))
    print("picked per model:", dict(Counter(MODELS[p["model"]] for p in picks)), "| documents:", len({p["doc"] for p in picks}))
    rows = [(p.name, sha(p)) for p in (Path(__file__), PARSED, SAMPLE, INPUTS, TEMPLATE, OUT_XLSX, OUT_KEY)]
    with OUT_HASH.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["file", "sha256"]); w.writerows(rows)
    for n, h in rows:
        print(h, n)


if __name__ == "__main__":
    main()
