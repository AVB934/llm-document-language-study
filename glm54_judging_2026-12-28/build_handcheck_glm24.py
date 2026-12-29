"""build_handcheck_glm24.py (2026-12-28, PILOT): pick 24 GLM 5.4 replies at random and write a blank marking sheet, in the same layout as
the earlier sheets (their code is imported unchanged, hash-pinned). Offline. No key, no judge answer, no scores.

  python -I -B -X utf8 build_handcheck_glm24.py --pick --i-approve

Pick: random.Random("20261228|handcheck_glm24"); for each of the 24 documents (sorted) one reply is drawn at random from its replies (sorted
by code) that list at least one problem; the 24 are then shuffled for the sheet order.
Needs pass_rule_glm24.md, so the rule exists before the pick. Refuses if a judge run for these replies exists. Never overwrites a file.
Writes handmark_24_easy_layout.xlsx, handcheck_glm24_pick.csv (sheet_order, code, doc), hashes_handcheck_glm24.csv.
"""
import collections, hashlib, importlib.util, io, json, random, re, sys, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SEED, N, N_REPLIES = "20261228|handcheck_glm24", 24, 120
FIRST = HERE.parent / "paid_round2_2026-12-27" / "handcheck_flash10" / "build_handcheck_flash10.py"
FIRST_SHA = "589a90375d1a492f2564f15bb539a9fda9198a196f2c051b192d5dc85d243055"
SHEET, PICK, HASHES, RULE = "handmark_24_easy_layout.xlsx", "handcheck_glm24_pick.csv", "hashes_handcheck_glm24.csv", "pass_rule_glm24.md"
MORE_WORDS = re.compile(r"(?<![A-Za-z0-9])(?:glm|zai|z-ai|zhipu)(?![A-Za-z0-9])", re.I)
if hashlib.sha256(FIRST.read_bytes()).hexdigest() != FIRST_SHA:
    raise SystemExit("STOP: build_handcheck_flash10.py hash differs from the pinned value")
_s = importlib.util.spec_from_file_location("flash10_readonly", FIRST)
F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)
L, Stop, sha = F.L, F.Stop, F.sha
L.B.ZIP_TIME = (2026, 12, 28, 0, 0, 0)


def pick(replies):
    by_doc = collections.defaultdict(list)
    for r in replies:
        by_doc[r["doc"]].append(r)
    if len(replies) != N_REPLIES or len({r["code"] for r in replies}) != N_REPLIES or len(by_doc) != N:
        raise Stop(f"expected {N_REPLIES} different replies to {N} documents")
    rng, out = random.Random(SEED), []
    for d in sorted(by_doc):
        cands = sorted((r for r in by_doc[d] if r["problems"]), key=lambda r: r["code"])
        if not cands:
            raise Stop("a document has no reply with problems")
        out.append(rng.choice(cands))
    rng.shuffle(out)
    return out


def make_xlsx(picks, flaws):
    data, sheet_xml, sh = F.make_xlsx(picks, flaws)
    out = io.BytesIO()                       # same parts; only the file properties name another script and date
    with zipfile.ZipFile(io.BytesIO(data)) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            d = a.read(i)
            if i.filename == "docProps/core.xml":
                d = d.replace(b"build_handcheck_flash10.py", b"build_handcheck_24.py").replace(b"2026-12-27T", b"2026-12-28T")
            zi = zipfile.ZipInfo(i.filename, L.B.ZIP_TIME); zi.compress_type = zipfile.ZIP_DEFLATED
            b.writestr(zi, d)
    return out.getvalue(), sheet_xml, sh


def run(argv, d=HERE):
    if argv != ["--pick", "--i-approve"]:
        print("REFUSED: needs --pick --i-approve (nothing written)"); return 2
    for f in (SHEET, PICK, HASHES):
        if (d / f).exists():
            print(f"REFUSED: {f} already exists; never overwritten"); return 2
    try:
        if not (d / RULE).is_file(): raise Stop("the pass rule is not saved yet")
        if list((d / "judge_runs").rglob("calls.jsonl")): raise Stop("a judge run for these replies exists already")
        raw, fl = (d / "judge_inputs" / "judge_inputs_round.jsonl").read_bytes(), F.FLAWS.read_bytes()
        if sha(raw) != json.loads((d / "judge_inputs" / "meta.json").read_text(encoding="utf-8"))["sha256"] or sha(fl) != F.FLAWS_SHA:
            raise Stop("an input hash differs")
        picks = pick(L.jsonl(raw))
        xlsx, sheet_xml, sh = make_xlsx(picks, L.jsonl(fl))
        text = "\n".join(sh.ss)
        if L.FORBIDDEN.search(text) or MORE_WORDS.search(text): raise Stop("a model name or reply id is on the sheet")
        if L.NOT_XML.search(text): raise Stop("a character that Excel cannot store")
        if len(sh.marks) != 4 * N or any(f'<c r="{m}" s="8"/>' not in sheet_xml for m in sh.marks): raise Stop(f"not {4 * N} empty mark boxes")
    except Stop as e:
        print(f"STOP: {e} (nothing written)"); return 2
    files = {SHEET: xlsx, PICK: ("sheet_order,code,doc\n" + "".join(f"{i},{p['code']},{p['doc']}\n" for i, p in enumerate(picks, 1))).encode()}
    rows = [(f, "output", sha(b)) for f, b in files.items()] + [("judge_inputs_round.jsonl", "input", sha(raw)), (F.FLAWS.name, "input", F.FLAWS_SHA),
            (RULE, "rule", sha((d / RULE).read_bytes())), (FIRST.name, "layout", FIRST_SHA), (Path(__file__).name, "script", sha(Path(__file__).read_bytes()))]
    files[HASHES] = ("file,what,sha256\n" + "".join(",".join(r) + "\n" for r in rows)).encode()
    for f, b in files.items():
        with open(d / f, "xb") as fh:
            fh.write(b)
    print(f"sheet: {len(picks)} replies to {len({p['doc'] for p in picks})} different documents, {len(sh.marks)} empty mark boxes, "
          f"{sum(len(p['problems']) for p in picks)} problems to read, no model name YES")
    for f, b in files.items():
        print(f"[saved] {f}  sha256 {sha(b)}")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
