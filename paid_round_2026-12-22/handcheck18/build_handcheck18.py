"""build_handcheck18.py (2026-12-26, PILOT round): blank marking sheet for the 18 replies whose judge answer is not usable, in the layout
of the 24-reply sheet (its layout code is imported unchanged, hash-pinned). No network, no model call, no key, no .env.

  python -I -X utf8 build_handcheck18.py --build --i-approve

From the SEALED judge file only `code` and `status` of each record are kept; nothing else is used, printed or saved. The code key (model
names) is never read. Order: the codes sorted, then shuffled with random.Random("20261226|handcheck18").
Writes handmark_unusable_18_easy_layout.xlsx, handcheck18_pick.csv (sheet_order, code, doc, also_in_24_sheet), hashes_handcheck18.csv.
Never overwrites a file; all checks run before anything is written. Prints counts, hashes and the blind codes that are in both sheets."""
import argparse, collections, csv, hashlib, importlib.util, io, json, random, re, sys, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROUND, ROOT = HERE.parent, HERE.parent.parent
SEED, N = "20261226|handcheck18", 18
LAYOUT = ROUND / "handcheck" / "build_handcheck_round.py"
LAYOUT_SHA = "1dd6dff407e70ef7ce61053e90c657da49434c6de0112ab504e0a469687ff684"
REAL_INPUTS = {
    "replies": (ROUND / "judge_inputs" / "judge_inputs_round.jsonl", "e7f232a015397e136232d5127b127872f4e6eaa1d1792d0cc8f57284c0924160"),
    "judge_status": (ROUND / "judge_v9" / "runs" / "round480" / "calls.jsonl", "2844402e600d9d7fc55282bb8a237f3e635728f54fdb09118f0dde0a0bfcadb4"),
    "flaws": (ROOT / "judge_2026-12-16" / "judge_inputs_2026-12-16.jsonl", "0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c"),
    "pick24": (ROUND / "handcheck" / "handcheck_round_pick.csv", "5fb3099b24371019273b3bb1ec7913d6a4c805fc314c6722b332a220619d395a")}
SHEET, PICK, HASHES = "handmark_unusable_18_easy_layout.xlsx", "handcheck18_pick.csv", "hashes_handcheck18.csv"


class Stop(Exception):
    pass


def sha(b):
    return hashlib.sha256(b).hexdigest()


if sha(LAYOUT.read_bytes()) != LAYOUT_SHA:
    raise SystemExit("STOP: build_handcheck_round.py hash differs from the pinned value")
_spec = importlib.util.spec_from_file_location("layout24_readonly", LAYOUT)
L = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(L)
L.B.ZIP_TIME = (2026, 12, 26, 0, 0, 0)


def pick(replies, status):
    by = {r["code"]: r for r in replies}
    if len(by) != len(replies) or len(status) != len(by) or {c for c, _ in status} != set(by):
        raise Stop("the judge file and the judge inputs do not hold the same replies, each once")
    codes = sorted(c for c, s in status if s != "ok")
    if len(codes) != N:
        raise Stop(f"{len(codes)} unusable replies, expected {N}")
    random.Random(SEED).shuffle(codes)
    return [by[c] for c in codes]


def make_xlsx(picks, flaws):
    data, sheet_xml, sh = L.make_xlsx(picks, flaws)
    out = io.BytesIO()                       # same parts; only the file properties name this script and date
    with zipfile.ZipFile(io.BytesIO(data)) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            d = a.read(i)
            if i.filename == "docProps/core.xml":
                d = d.replace(b"build_handcheck_round.py", b"build_handcheck18.py").replace(b"2026-12-24T", b"2026-12-26T")
            zi = zipfile.ZipInfo(i.filename, L.B.ZIP_TIME); zi.compress_type = zipfile.ZIP_DEFLATED
            b.writestr(zi, d)
    return out.getvalue(), sheet_xml, sh


def run(argv, inputs=REAL_INPUTS, out_dir=HERE):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--build", action="store_true", required=True)
    ap.add_argument("--i-approve", action="store_true")
    if not ap.parse_args(argv).i_approve:
        print("REFUSED: --build needs --i-approve (nothing read, nothing written)"); return 2
    for f in (SHEET, PICK, HASHES):
        if (out_dir / f).exists():
            print(f"REFUSED: {f} already exists; never overwritten (nothing written)"); return 2
    try:
        data = {}
        for name, (path, want) in inputs.items():
            data[name] = path.read_bytes()
            if sha(data[name]) != want:
                raise Stop(f"{name}: hash differs from the pinned value")
        status = [(r["code"], r["status"]) for r in map(json.loads, data.pop("judge_status").decode("utf-8").splitlines())]
        picks = pick(L.jsonl(data["replies"]), status)
        in24 = {r["code"] for r in csv.DictReader(io.StringIO(data["pick24"].decode("utf-8"), newline=""))}
        xlsx, sheet_xml, sh = make_xlsx(picks, L.jsonl(data["flaws"]))
        text = "\n".join(sh.ss)
        if L.FORBIDDEN.search(text): raise Stop("a model name or reply id is on the sheet")
        if L.NOT_XML.search(text): raise Stop("a character that Excel cannot store")
        if len(sh.marks) != 4 * N or any(f'<c r="{m}" s="8"/>' not in sheet_xml for m in sh.marks): raise Stop(f"not {4 * N} empty mark boxes")
    except Stop as e:
        print(f"STOP: {e} (nothing written)"); return 2
    both = [p["code"] for p in picks if p["code"] in in24]
    files = {SHEET: xlsx, PICK: ("sheet_order,code,doc,also_in_24_sheet\n" + "".join(
        f"{i},{p['code']},{p['doc']},{'yes' if p['code'] in in24 else 'no'}\n" for i, p in enumerate(picks, 1))).encode("utf-8")}
    rows = [(f, "output", sha(b)) for f, b in files.items()] + [(p.name, "input", h) for p, h in inputs.values()]
    rows += [(LAYOUT.name, "layout", LAYOUT_SHA), (Path(__file__).name, "script", sha(Path(__file__).read_bytes()))]
    files[HASHES] = ("file,what,sha256\n" + "".join(",".join(r) + "\n" for r in rows)).encode("utf-8")
    for f, b in files.items():
        with open(out_dir / f, "xb") as fh:
            fh.write(b)
    print(f"sheet: {len(picks)} replies, {len(sh.marks)} empty mark boxes, {sum(len(p['problems']) for p in picks)} problems to read, no model name YES")
    print(f"also in the 24-reply sheet: {len(both)} {both}")
    for f, b in files.items():
        print(f"[saved] {f}  sha256 {sha(b)}")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
