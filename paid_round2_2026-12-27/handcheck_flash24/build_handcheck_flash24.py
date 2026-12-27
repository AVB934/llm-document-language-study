"""build_handcheck_flash24.py (2026-12-27, PILOT round 2): second hand check. Pick 24 NEW Mistral 5 Flash replies and write a blank marking
sheet in the same layout as the first one (its code is imported unchanged, hash-pinned). Offline. No key, no judge answer, no scores.

  python -I -B -X utf8 build_handcheck_flash24.py --pick --i-approve

Reads: ../judge_inputs/judge_inputs_round.jsonl and meta.json, the planted flaws of 16 Dec, and the pick list of the first check.
Pick: random.Random("20261227|handcheck_flash24"); the 10 replies of the first check are left out; for each of the 24 documents (sorted)
one reply is drawn at random from its other replies (sorted by code) that list at least one problem, so every document is used once; the
24 are then shuffled for the sheet order.
Writes handmark_flash_24_easy_layout.xlsx, handcheck_flash24_pick.csv (sheet_order, code, doc), hashes_handcheck_flash24.csv. Never
overwrites a file; all checks run before anything is written. Prints counts and hashes only.
"""
import collections, csv, hashlib, importlib.util, io, json, random, sys, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROUND = HERE.parent
SEED, N, N_REPLIES = "20261227|handcheck_flash24", 24, 120
FIRST = ROUND / "handcheck_flash10" / "build_handcheck_flash10.py"
FIRST_SHA = "589a90375d1a492f2564f15bb539a9fda9198a196f2c051b192d5dc85d243055"
OLD_PICK = ROUND / "handcheck_flash10" / "handcheck_flash10_pick.csv"
OLD_PICK_SHA = "f3a936f052d6262b95b59e1cd576cafa8c2c79384aaf83ed478a21b7842a3a99"
SHEET, PICK, HASHES = "handmark_flash_24_easy_layout.xlsx", "handcheck_flash24_pick.csv", "hashes_handcheck_flash24.csv"

if hashlib.sha256(FIRST.read_bytes()).hexdigest() != FIRST_SHA:
    raise SystemExit("STOP: build_handcheck_flash10.py hash differs from the pinned value")
_s = importlib.util.spec_from_file_location("flash10_readonly", FIRST)
F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)
L, Stop, sha = F.L, F.Stop, F.sha


def pick(replies, marked):
    codes = {r["code"] for r in replies}
    by_doc = collections.defaultdict(list)
    for r in replies:
        by_doc[r["doc"]].append(r)
    if len(replies) != N_REPLIES or len(codes) != N_REPLIES or len(by_doc) != N:
        raise Stop(f"expected {N_REPLIES} different replies to {N} documents")
    if len(marked) != 10 or not marked <= codes:
        raise Stop("the 10 replies of the first check are not all in the blind file")
    rng, out = random.Random(SEED), []
    for d in sorted(by_doc):
        cands = sorted((r for r in by_doc[d] if r["problems"] and r["code"] not in marked), key=lambda r: r["code"])
        if not cands:
            raise Stop("a document has no new reply with problems")
        out.append(rng.choice(cands))
    rng.shuffle(out)
    return out


def make_xlsx(picks, flaws):
    data, sheet_xml, sh = F.make_xlsx(picks, flaws)
    out = io.BytesIO()                       # same parts; only the file properties name this script
    with zipfile.ZipFile(io.BytesIO(data)) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            d = a.read(i)
            if i.filename == "docProps/core.xml":
                d = d.replace(b"build_handcheck_flash10.py", b"build_handcheck_flash24.py")
            zi = zipfile.ZipInfo(i.filename, L.B.ZIP_TIME); zi.compress_type = zipfile.ZIP_DEFLATED
            b.writestr(zi, d)
    return out.getvalue(), sheet_xml, sh


def run(argv, inputs=ROUND / "judge_inputs", out_dir=HERE, old_pick=(OLD_PICK, OLD_PICK_SHA)):
    if argv != ["--pick", "--i-approve"]:
        print("REFUSED: needs --pick --i-approve (nothing read, nothing written)"); return 2
    for f in (SHEET, PICK, HASHES):
        if (out_dir / f).exists():
            print(f"REFUSED: {f} already exists; never overwritten (nothing written)"); return 2
    try:
        raw, fl, old = (inputs / "judge_inputs_round.jsonl").read_bytes(), F.FLAWS.read_bytes(), old_pick[0].read_bytes()
        if sha(raw) != json.loads((inputs / "meta.json").read_text(encoding="utf-8"))["sha256"] or sha(fl) != F.FLAWS_SHA or sha(old) != old_pick[1]:
            raise Stop("an input hash differs")
        marked = {r["code"] for r in csv.DictReader(io.StringIO(old.decode("utf-8")))}
        picks = pick(L.jsonl(raw), marked)
        xlsx, sheet_xml, sh = make_xlsx(picks, L.jsonl(fl))
        text = "\n".join(sh.ss)
        if marked & {p["code"] for p in picks} or any(c in text for c in marked): raise Stop("a reply of the first check is on the sheet")
        if L.FORBIDDEN.search(text): raise Stop("a model name or reply id is on the sheet")
        if L.NOT_XML.search(text): raise Stop("a character that Excel cannot store")
        if len(sh.marks) != 4 * N or any(f'<c r="{m}" s="8"/>' not in sheet_xml for m in sh.marks): raise Stop(f"not {4 * N} empty mark boxes")
    except Stop as e:
        print(f"STOP: {e} (nothing written)"); return 2
    files = {SHEET: xlsx, PICK: ("sheet_order,code,doc\n" + "".join(f"{i},{p['code']},{p['doc']}\n" for i, p in enumerate(picks, 1))).encode("utf-8")}
    rows = [(f, "output", sha(b)) for f, b in files.items()] + [("judge_inputs_round.jsonl", "input", sha(raw)), (F.FLAWS.name, "input", F.FLAWS_SHA),
            (old_pick[0].name, "input", old_pick[1]), (FIRST.name, "layout", FIRST_SHA), (F.LAYOUT.name, "layout", F.LAYOUT_SHA),
            (Path(__file__).name, "script", sha(Path(__file__).read_bytes()))]
    files[HASHES] = ("file,what,sha256\n" + "".join(",".join(r) + "\n" for r in rows)).encode("utf-8")
    for f, b in files.items():
        with open(out_dir / f, "xb") as fh:
            fh.write(b)
    print(f"sheet: {len(picks)} new replies to {len({p['doc'] for p in picks})} different documents, {len(sh.marks)} empty mark boxes, "
          f"{sum(len(p['problems']) for p in picks)} problems to read, none of the 10 already marked YES, no model name YES")
    for f, b in files.items():
        print(f"[saved] {f}  sha256 {sha(b)}")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
