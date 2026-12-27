"""build_handcheck_round.py (2026-12-24, PILOT round): pick the 24 hand-check replies once and write the blank marking sheet in the
same easy layout as handcheck2_2026-12-20 (its layout functions are imported unchanged, hash-pinned).
No network, no model or judge calls, no key, no .env. No judge answer exists or is read. Never overwrites a file.

  python -I build_handcheck_round.py --pick --i-approve

Reads (hash-pinned, read only): judge_inputs/judge_inputs_round.jsonl (code, doc, problems), parsed/code_key_round.csv (only code,
model, doc, replica), judge_2026-12-16/judge_inputs_2026-12-16.jsonl (the planted flaws), the 20 Dec builder and its template sheet.
Never opens the reply table or the parsed replies (scores).

Pick (approved 2026-12-24): rng = random.Random("20261224|handcheck"); the 24 documents (sorted) are shuffled; the first 6 go to the
first model of MODELS, the next 6 to the second, and so on; for each pair one reply is drawn with rng.choice from its replies
(replica order) that list at least one problem; then the 24 replies are shuffled for the sheet order.

Writes: handmark_round_24_easy_layout.xlsx (blind codes, documents, problems, flaws, empty yellow boxes), handcheck_round_pick.csv
(sheet_order, code, doc; no model), hashes_handcheck_round.csv. All checks run before anything is written.
Prints counts and file hashes only: no code, no model of a reply, no text.
"""
import argparse, collections, csv, hashlib, importlib.util, io, json, random, re, sys, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROUND, ROOT = HERE.parent, HERE.parent.parent
SEED = "20261224|handcheck"
MODELS = ("qwen/qwen4-35b-a3b", "mistral-5-nano", "google/gemini-3.8-flash", "google/gemini-3.5-flash-lite")
PER_MODEL = 6
BUILDER = ROOT / "handcheck2_2026-12-20" / "build_handcheck2.py"
BUILDER_SHA = "a396f99d18485d8739618e857ac04a9e4e362e542f7a823f87d2eabeb1fbf5b3"
TEMPLATE_SHA = "f313749e9d622fd824cc6a8f730800f62dce077dbdb24a437d279031790d590a"
REAL_INPUTS = {
    "replies": (ROUND / "judge_inputs" / "judge_inputs_round.jsonl", "e7f232a015397e136232d5127b127872f4e6eaa1d1792d0cc8f57284c0924160"),
    "code_key": (ROUND / "parsed" / "code_key_round.csv", "b73d27cb6b086a9ba501cd8d291e7ed6d3230f812cedce58afee9525ff6c8ee3"),
    "flaws": (ROOT / "judge_2026-12-16" / "judge_inputs_2026-12-16.jsonl", "0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c")}
SHEET, PICK, HASHES = "handmark_round_24_easy_layout.xlsx", "handcheck_round_pick.csv", "hashes_handcheck_round.csv"
FORBIDDEN = re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(re.escape(w) for w in MODELS + ("qwen", "qwen4", "mistral", "nano", "gemini",
                       "flash", "lite", "alibaba")) + r")(?![A-Za-z0-9])|DOC-\d\d\|r\d", re.I)
NOT_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


class Stop(Exception):
    pass


def sha(b):
    return hashlib.sha256(b).hexdigest()


if sha(BUILDER.read_bytes()) != BUILDER_SHA:
    raise SystemExit("STOP: build_handcheck2.py hash differs from the pinned value")
_spec = importlib.util.spec_from_file_location("build_handcheck2_readonly", BUILDER)
B = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(B)
if sha(B.TEMPLATE.read_bytes()) != TEMPLATE_SHA:
    raise SystemExit("STOP: the template sheet's hash differs from the pinned value")
B.ZIP_TIME = (2026, 12, 24, 0, 0, 0)


def jsonl(b):
    return [json.loads(x) for x in b.decode("utf-8").split("\n") if x.strip()]


def pick(replies, key):
    """The 24 replies in sheet order. Raises Stop when a document-model pair has no reply with problems."""
    by_code = {r["code"]: r for r in replies}
    pairs = collections.defaultdict(list)
    for k in key:
        r = by_code.get(k["code"])
        if r is None or r["doc"] != k["doc"] or k["model"] not in MODELS:
            raise Stop("the code key and the judge inputs do not fit together")
        if r["problems"]:
            pairs[(k["doc"], k["model"])].append((int(k["replica"]), k["code"]))
    docs = sorted({r["doc"] for r in replies})
    if len(docs) != len(MODELS) * PER_MODEL or len(key) != len(by_code) or len(by_code) != len(replies):
        raise Stop("expected 24 documents and one key line per reply")
    rng = random.Random(SEED)
    rng.shuffle(docs)
    out = []
    for i, doc in enumerate(docs):
        cands = sorted(pairs[(doc, MODELS[i // PER_MODEL])])
        if not cands:
            raise Stop("a document-model pair has no reply with problems")
        out.append(by_code[rng.choice(cands)[1]])
    rng.shuffle(out)
    return out


class _Buffer:                               # stands in for a path, so the old writer cannot touch any file
    def write_bytes(self, b):
        self.data = b


def make_xlsx(picks, flaws):
    by_doc = collections.defaultdict(list)
    for f in flaws:
        by_doc[f["doc"]].append(f)
    sheet_xml, sst_xml, sh, _ = B.build_sheet([dict(_code=p["code"], doc=p["doc"], problems=p["problems"]) for p in picks], by_doc)
    buf = _Buffer(); B.write_xlsx(buf, sheet_xml, sst_xml)
    out = io.BytesIO()                       # same parts; only the file properties name this script and date
    with zipfile.ZipFile(io.BytesIO(buf.data)) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            d = a.read(i)
            if i.filename == "docProps/core.xml":
                d = d.replace(b"build_handcheck2.py", b"build_handcheck_round.py").replace(b"2026-12-20T", b"2026-12-24T")
            zi = zipfile.ZipInfo(i.filename, B.ZIP_TIME); zi.compress_type = zipfile.ZIP_DEFLATED
            b.writestr(zi, d)
    return out.getvalue(), sheet_xml, sh


def checks(picks, key, sheet_xml, sh):
    model = {k["code"]: k["model"] for k in key}
    n = collections.Counter(model[p["code"]] for p in picks)
    bad = []
    if n != {m: PER_MODEL for m in MODELS}: bad.append("not 6 per model")
    if len({p["doc"] for p in picks}) != 24: bad.append("a document is used twice")
    if any(not p["problems"] for p in picks): bad.append("a reply without problems was picked")
    text = "\n".join(sh.ss)
    if FORBIDDEN.search(text): bad.append("a model name or reply id is on the sheet")
    if NOT_XML.search(text): bad.append("a character that Excel cannot store")
    if len(sh.marks) != 96 or any(f'<c r="{m}" s="8"/>' not in sheet_xml for m in sh.marks): bad.append("not 96 empty mark boxes")
    if bad:
        raise Stop("; ".join(bad))


def run(argv, inputs=REAL_INPUTS, out_dir=HERE):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--pick", action="store_true", required=True)
    ap.add_argument("--i-approve", action="store_true")
    a = ap.parse_args(argv)
    if not a.i_approve:
        print("REFUSED: --pick needs --i-approve (nothing read, nothing written)"); return 2
    for f in (SHEET, PICK, HASHES):
        if (out_dir / f).exists():
            print(f"REFUSED: {f} already exists; never overwritten (nothing written)"); return 2
    try:
        data = {}
        for name, (path, want) in inputs.items():
            data[name] = path.read_bytes()
            if sha(data[name]) != want:
                raise Stop(f"{name}: hash differs from the pinned value")
        replies = jsonl(data["replies"])
        key = [{k: r[k] for k in ("code", "model", "doc", "replica")} for r in csv.DictReader(io.StringIO(data["code_key"].decode("utf-8"), newline=""))]
        picks = pick(replies, key)
        xlsx, sheet_xml, sh = make_xlsx(picks, jsonl(data["flaws"]))
        checks(picks, key, sheet_xml, sh)
    except Stop as e:
        print(f"STOP: {e} (nothing written)"); return 2
    files = {SHEET: xlsx, PICK: ("sheet_order,code,doc\n" + "".join(f"{i},{p['code']},{p['doc']}\n" for i, p in enumerate(picks, 1))).encode("utf-8")}
    rows = [(f, "output", sha(b)) for f, b in files.items()] + [(p.name, "input", h) for p, h in inputs.values()]
    rows += [("build_handcheck2.py", "layout", BUILDER_SHA), (B.TEMPLATE.name, "layout", TEMPLATE_SHA), (Path(__file__).name, "script", sha(Path(__file__).read_bytes()))]
    files[HASHES] = ("file,what,sha256\n" + "".join(",".join(r) + "\n" for r in rows)).encode("utf-8")
    for f, b in files.items():
        with open(out_dir / f, "xb") as fh:
            fh.write(b)
    print(f"picked {len(picks)} replies: {PER_MODEL} per model YES, each of the 24 documents once YES, all with problems YES")
    print(f"sheet: {len(sh.marks)} empty mark boxes, {sum(len(p['problems']) for p in picks)} problems to read, no model name YES")
    for f, b in files.items():
        print(f"[saved] {f}  sha256 {sha(b)}")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
