"""build_handcheck_flash10.py (2026-12-27, PILOT round 2): pick 10 Mistral 5 Flash replies and write a blank marking sheet in the layout of
the 24-reply sheet (its layout code is imported unchanged, hash-pinned). Offline. No key, no judge answer, no scores are read.

  python -I -B -X utf8 build_handcheck_flash10.py --pick --i-approve

Reads: ../judge_inputs/judge_inputs_round.jsonl (blind code, document, problems) and its meta.json, and the planted flaws of 16 Dec.
Pick: random.Random("20261227|handcheck_flash10"); the 24 documents (sorted) are shuffled and the first 10 used, so 10 different
documents; one reply of each is drawn at random from its replies (sorted by code) that list at least one problem; the 10 are then
shuffled for the sheet order.
Writes handmark_flash_10_easy_layout.xlsx, handcheck_flash10_pick.csv (sheet_order, code, doc), hashes_handcheck_flash10.csv. Never
overwrites a file; all checks run before anything is written. Prints counts and hashes only.
"""
import collections, hashlib, importlib.util, io, json, random, sys, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROUND, ROOT = HERE.parent, HERE.parent.parent
SEED, N, N_REPLIES = "20261227|handcheck_flash10", 10, 120
LAYOUT = ROOT / "paid_round_2026-12-22" / "handcheck" / "build_handcheck_round.py"
LAYOUT_SHA = "1dd6dff407e70ef7ce61053e90c657da49434c6de0112ab504e0a469687ff684"
FLAWS = ROOT / "judge_2026-12-16" / "judge_inputs_2026-12-16.jsonl"
FLAWS_SHA = "0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c"
SHEET, PICK, HASHES = "handmark_flash_10_easy_layout.xlsx", "handcheck_flash10_pick.csv", "hashes_handcheck_flash10.csv"


class Stop(Exception):
    pass


def sha(b):
    return hashlib.sha256(b).hexdigest()


if sha(LAYOUT.read_bytes()) != LAYOUT_SHA:
    raise SystemExit("STOP: build_handcheck_round.py hash differs from the pinned value")
_s = importlib.util.spec_from_file_location("layout24_readonly", LAYOUT)
L = importlib.util.module_from_spec(_s); _s.loader.exec_module(L)
L.B.ZIP_TIME = (2026, 12, 27, 0, 0, 0)


def pick(replies):
    by_doc = collections.defaultdict(list)
    for r in replies:
        by_doc[r["doc"]].append(r)
    if len(replies) != N_REPLIES or len({r["code"] for r in replies}) != N_REPLIES or len(by_doc) != 24:
        raise Stop(f"expected {N_REPLIES} different replies to 24 documents")
    rng = random.Random(SEED)
    docs = sorted(by_doc)
    rng.shuffle(docs)
    out = []
    for d in docs[:N]:
        cands = sorted((r for r in by_doc[d] if r["problems"]), key=lambda r: r["code"])
        if not cands:
            raise Stop("a picked document has no reply with problems")
        out.append(rng.choice(cands))
    rng.shuffle(out)
    return out


def make_xlsx(picks, flaws):
    data, sheet_xml, sh = L.make_xlsx(picks, flaws)
    out = io.BytesIO()                       # same parts; only the file properties name this script and date
    with zipfile.ZipFile(io.BytesIO(data)) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            d = a.read(i)
            if i.filename == "docProps/core.xml":
                d = d.replace(b"build_handcheck_round.py", b"build_handcheck_flash10.py").replace(b"2026-12-24T", b"2026-12-27T")
            zi = zipfile.ZipInfo(i.filename, L.B.ZIP_TIME); zi.compress_type = zipfile.ZIP_DEFLATED
            b.writestr(zi, d)
    return out.getvalue(), sheet_xml, sh


def run(argv, inputs=ROUND / "judge_inputs", out_dir=HERE):
    if argv != ["--pick", "--i-approve"]:
        print("REFUSED: needs --pick --i-approve (nothing read, nothing written)"); return 2
    for f in (SHEET, PICK, HASHES):
        if (out_dir / f).exists():
            print(f"REFUSED: {f} already exists; never overwritten (nothing written)"); return 2
    try:
        if not (inputs / "judge_inputs_round.jsonl").is_file() or not (inputs / "meta.json").is_file():
            raise Stop("judge_inputs/ missing; do the parse step first")
        raw, fl = (inputs / "judge_inputs_round.jsonl").read_bytes(), FLAWS.read_bytes()
        if sha(raw) != json.loads((inputs / "meta.json").read_text(encoding="utf-8"))["sha256"] or sha(fl) != FLAWS_SHA:
            raise Stop("an input hash differs")
        picks = pick(L.jsonl(raw))
        xlsx, sheet_xml, sh = make_xlsx(picks, L.jsonl(fl))
        text = "\n".join(sh.ss)
        if L.FORBIDDEN.search(text): raise Stop("a model name or reply id is on the sheet")
        if L.NOT_XML.search(text): raise Stop("a character that Excel cannot store")
        if len(sh.marks) != 4 * N or any(f'<c r="{m}" s="8"/>' not in sheet_xml for m in sh.marks): raise Stop(f"not {4 * N} empty mark boxes")
    except Stop as e:
        print(f"STOP: {e} (nothing written)"); return 2
    files = {SHEET: xlsx, PICK: ("sheet_order,code,doc\n" + "".join(f"{i},{p['code']},{p['doc']}\n" for i, p in enumerate(picks, 1))).encode("utf-8")}
    rows = [(f, "output", sha(b)) for f, b in files.items()] + [("judge_inputs_round.jsonl", "input", sha(raw)), (FLAWS.name, "input", FLAWS_SHA),
            (LAYOUT.name, "layout", LAYOUT_SHA), (Path(__file__).name, "script", sha(Path(__file__).read_bytes()))]
    files[HASHES] = ("file,what,sha256\n" + "".join(",".join(r) + "\n" for r in rows)).encode("utf-8")
    for f, b in files.items():
        with open(out_dir / f, "xb") as fh:
            fh.write(b)
    print(f"sheet: {len(picks)} replies to {len({p['doc'] for p in picks})} different documents, {len(sh.marks)} empty mark boxes, "
          f"{sum(len(p['problems']) for p in picks)} problems to read, no model name YES")
    for f, b in files.items():
        print(f"[saved] {f}  sha256 {sha(b)}")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
