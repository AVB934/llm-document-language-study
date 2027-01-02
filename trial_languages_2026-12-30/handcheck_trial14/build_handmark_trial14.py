"""build_handmark_trial14.py (2026-12-31, TRIAL): blank marking sheet for ALL 14 usable replies (56 flaws), grouped by language, in the same
layout as the English 24-reply sheet (its code is imported unchanged, hash-pinned). Offline. No key; no judge answer and no score is read.

  python -I -B -X utf8 build_handmark_trial14.py --build --i-approve

Order: Telugu, German, Arabic, Spanish; inside a language DOC-01 to DOC-04. The language is added to each reply's heading.
Writes handmark_trial_14_easy_layout.xlsx, handmark_trial_14_order.csv, hashes_handmark_trial_14.csv. Never overwrites a file.
"""
import csv, hashlib, importlib.util, io, json, re, sys, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TRIAL, ROOT = HERE.parent, HERE.parent.parent
BASE, BASE_SHA = ROOT / "glm54_judging_2026-12-28" / "build_handcheck_glm24.py", "91e9c5c2226cf0b7b33c97b02507596d1bd50ec4be237238b8eefa9b1426c48f"
if hashlib.sha256(BASE.read_bytes()).hexdigest() != BASE_SHA:
    raise SystemExit("STOP: build_handcheck_glm24.py hash differs from the pinned value")
_s = importlib.util.spec_from_file_location("glm24_readonly", BASE)
G = importlib.util.module_from_spec(_s); _s.loader.exec_module(G)
F, L, Stop, sha = G.F, G.L, G.Stop, G.sha
LANGS = ("Telugu", "German", "Arabic", "Spanish")
SHEET, ORDER, HASHES = "handmark_trial_14_easy_layout.xlsx", "handmark_trial_14_order.csv", "hashes_handmark_trial_14.csv"


def order(replies, table):
    """The usable replies with their language, in sheet order. Only code, language, doc and status of the reply table are used."""
    lang = {r["code"]: (r["language"], r["doc"]) for r in table if r["status"] == "usable"}
    if len(replies) != len(lang) or {r["code"]: r["doc"] for r in replies} != {c: d for c, (_, d) in lang.items()}:
        raise Stop("the judge inputs are not exactly the usable replies")
    return sorted((dict(r, language=lang[r["code"]][0]) for r in replies), key=lambda r: (LANGS.index(r["language"]), r["doc"]))


def make_xlsx(picks, flaws):
    data, sheet_xml, sh = G.make_xlsx(picks, flaws)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            d = a.read(i)
            if i.filename == "xl/sharedStrings.xml":
                for n, p in enumerate(picks, 1):
                    old = f"REPLY {n} of {len(picks)}:  {p['code']}".encode()
                    if d.count(old) != 1:
                        raise Stop("a reply heading was not found exactly once")
                    d = d.replace(old, f"{p['language'].upper()}   |   ".encode() + old)
            if i.filename == "docProps/core.xml":
                d = d.replace(b"build_handcheck_24.py", b"build_handmark_trial14.py").replace(b"2026-12-28T", b"2026-12-31T")
            zi = zipfile.ZipInfo(i.filename, (2026, 12, 31, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
            b.writestr(zi, d)
    return out.getvalue(), sheet_xml, sh


def run(argv, trial=TRIAL, out_dir=HERE):
    if argv != ["--build", "--i-approve"]:
        print("REFUSED: needs --build --i-approve (nothing written)"); return 2
    for f in (SHEET, ORDER, HASHES):
        if (out_dir / f).exists():
            print(f"REFUSED: {f} already exists; never overwritten"); return 2
    try:
        raw, tab, fl = (trial / "judge_inputs/judge_inputs_round.jsonl").read_bytes(), (trial / "parsed/reply_table.csv").read_bytes(), F.FLAWS.read_bytes()
        want = {r["file"]: r["sha256"] for r in csv.DictReader(io.StringIO((trial / "parsed/hashes.csv").read_text(encoding="utf-8")))}
        if sha(raw) != want["judge_inputs/judge_inputs_round.jsonl"] or sha(tab) != want["parsed/reply_table.csv"] or sha(fl) != F.FLAWS_SHA:
            raise Stop("an input hash differs")
        table = [{k: r[k] for k in ("code", "language", "doc", "status")} for r in csv.DictReader(io.StringIO(tab.decode("utf-8"), newline=""))]
        picks = order(L.jsonl(raw), table)
        xlsx, sheet_xml, sh = make_xlsx(picks, L.jsonl(fl))
        text = "\n".join(sh.ss)
        if L.FORBIDDEN.search(text) or G.MORE_WORDS.search(text): raise Stop("a model name or reply id is on the sheet")
        if L.NOT_XML.search(text): raise Stop("a character that Excel cannot store")
        if len(sh.marks) != 4 * len(picks) or any(f'<c r="{m}" s="8"/>' not in sheet_xml for m in sh.marks): raise Stop("the mark boxes are not all there and empty")
    except Stop as e:
        print(f"STOP: {e} (nothing written)"); return 2
    files = {SHEET: xlsx, ORDER: ("sheet_order,code,language,doc\n" + "".join(f"{i},{p['code']},{p['language']},{p['doc']}\n" for i, p in enumerate(picks, 1))).encode()}
    rows = [(f, "output", sha(b)) for f, b in files.items()] + [("judge_inputs_round.jsonl", "input", sha(raw)), ("reply_table.csv", "input", sha(tab)),
            (F.FLAWS.name, "input", F.FLAWS_SHA), (BASE.name, "layout", BASE_SHA), (Path(__file__).name, "script", sha(Path(__file__).read_bytes()))]
    files[HASHES] = ("file,what,sha256\n" + "".join(",".join(r) + "\n" for r in rows)).encode()
    for f, b in files.items():
        with open(out_dir / f, "xb") as fh:
            fh.write(b)
    print(f"sheet: {len(picks)} replies ({', '.join(f'{l} ' + str(sum(p['language'] == l for p in picks)) for l in LANGS)}), {len(sh.marks)} empty mark boxes, no model name YES")
    for f, b in files.items():
        print(f"[saved] {f}  sha256 {sha(b)}")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
