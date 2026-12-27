"""results_round.py (2026-12-26, PILOT round): results of the 480 replies at L2 and above. Found = judge level or hand mark 2 or 3.

  python -I -X utf8 results_round.py                    checks the hand marks only; judge answers and study model list NOT opened
  python -I -X utf8 results_round.py --unseal UNSEAL    the results; only after the user's OK for this one job

462 replies: the judge (GLM 5.3 Flash). 18 replies with an unusable judge answer: the user's hand marks. RULE, set by the user before
the results were opened: P-ZDVF uses its four marks in the final locked 24-reply sheet; its four in the 18-reply sheet are ignored.
Prints: found by study model and by flaw type (S1-S4), with the 18 (480 replies) and without (462); study model by flaw type, both ways;
for each of the 96 flaws, with the 18: found out of 15 (Gemini 3.8 Flash, Mistral 5 Nano, Qwen; 5 replies each) and Flash-Lite out of 5;
the flaws found 0-1 or 14-15 times out of 15 (swap list; nothing is swapped); how many of the 96 are below 30% or above 80% of the 15.
Check on the real files: the totals without the 18 must equal the preliminary totals already in CHANGES.md, or it stops.
No blind code or answer text is shown. No network, no API key, no .env. Error texts hold no data.
Writes out/ (must not exist): results.txt, totals.csv, per_flaw.csv, hashes.csv.
"""
import argparse, collections, csv, hashlib, importlib.util, io, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROUND, ROOT = HERE.parent, HERE.parent.parent
JUDGE, FROM_24 = "zai-glm-5-3-flash", "P-ZDVF"
LITE = "google/gemini-3.5-flash-lite"
MODELS = {"google/gemini-3.8-flash": "Gemini 3.8 Flash", "mistral-5-nano": "Mistral 5 Nano", "qwen/qwen4-35b-a3b": "Qwen4-35B-A3B", LITE: "Gemini 3.5 Flash-Lite"}
SLOTS, LABELS = ("S1", "S2", "S3", "S4"), ("F1", "F2", "F3", "F4")
LOCK = ROUND / "handcheck_locked_final_2026-12-26"
MARK_INPUTS = {
    "sheet18": (LOCK / "handmark_unusable_18_easy_layout_FINAL_LOCKED_2026-12-26.xlsx", "fbe87ac190a7e3365d0ec32a671715ce0fe04ff4ff00f378cb3307279f71df07"),
    "sheet24": (LOCK / "handmark_round_24_easy_layout_FINAL_LOCKED_2026-12-26.xlsx", "ed2e7e2ae331df0f72c51acac41496bcf787cc37e5572b2899e7d7eda02d269b"),
    "pick18": (ROUND / "handcheck18" / "handcheck18_pick.csv", "aec93428e5e27e80071228ed05371a25c11fc70860469138b9f3ab0538cac075"),
    "flaws": (ROOT / "corpus_main" / "flaw_build" / "answer_key_study.json", "f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a")}
SEALED_INPUTS = {
    "answers": (ROUND / "judge_v9" / "runs" / "round480" / "calls.jsonl", "2844402e600d9d7fc55282bb8a237f3e635728f54fdb09118f0dde0a0bfcadb4"),
    "codes": (ROUND / "parsed" / "code_key_round.csv", "b73d27cb6b086a9ba501cd8d291e7ed6d3230f812cedce58afee9525ff6c8ee3")}
CODE = {"sheet_reader": (ROUND / "handcheck_compare_2026-12-26" / "compare_hand24.py", "4e91810ea5b7814626b0d88a9a62ec2a96908e84b4f4e727b345efdbb40df19d"),
        "validator": (ROOT / "judge_2026-12-16" / "validate_judge_output.py", "5773aca974820088854f6a3c58ad0dfd656bee8d195d41a33d0d235f15973cf6")}
# preliminary totals opened on 2026-12-26 (CHANGES.md): found of judged, without the 18; whole-number percentages by study model
PRELIM = {"S1": (413, 462), "S2": (315, 462), "S3": (233, 462), "S4": (420, 462), "all": (1381, 1848),
          "google/gemini-3.8-flash": 86, LITE: 44, "mistral-5-nano": 77, "qwen/qwen4-35b-a3b": 88}


class Stop(Exception):
    pass


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pinned(name, path, want):
    b = Path(path).read_bytes()
    if sha(b) != want:
        raise Stop(f"{name}: hash differs from the pinned value")
    return b


def load_code(name):
    pinned(name, *CODE[name])
    sp = importlib.util.spec_from_file_location(name + "_readonly", CODE[name][0])
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


def prepare(inputs):
    """-> (doc -> its 4 (flaw id, type) in F1-F4 order, hand marks: code -> {flaw id: mark}, code -> doc) for the 18 replies"""
    data = {n: pinned(n, *v) for n, v in inputs.items()}
    flaws = collections.defaultdict(list)
    for f in json.loads(data["flaws"].decode("utf-8")):
        flaws[f["doc"]].append((f["id"], f["slot"]))
    if len(flaws) != 24 or any(sorted(s for _, s in v) != list(SLOTS) for v in flaws.values()) or len({i for v in flaws.values() for i, _ in v}) != 96:
        raise Stop("the flaw list does not hold 24 documents with 4 flaws each")
    doc18 = {r["code"]: r["doc"] for r in csv.DictReader(io.StringIO(data["pick18"].decode("utf-8")))}
    R = load_code("sheet_reader")
    read = lambda n: {(c, f): m for _, c, f, m in R.read_marks(inputs[n][0])}
    m18, m24 = read("sheet18"), read("sheet24")
    if len(m18) != 72 or len(m24) != 96 or None in m18.values() or None in m24.values():
        raise Stop("a marking sheet is not complete")
    if len(doc18) != 18 or FROM_24 not in doc18 or {c for c, _ in m18} != set(doc18):
        raise Stop("the 18 replies differ between the sheet and the list")
    hand = {c: {f: m for (k, f), m in (m24 if c == FROM_24 else m18).items() if k == c} for c in doc18}
    if any(set(hand[c]) != {i for i, _ in flaws[d]} for c, d in doc18.items()):
        raise Stop("the marked flaws do not fit the reply's document")
    return flaws, hand, doc18


def collect(data, flaws, hand, doc18, validate):
    """-> [(model, doc, flaw id, type, found, by_hand)], 4 x 480 rows"""
    info, cells = {}, collections.Counter()
    for r in csv.DictReader(io.StringIO(data["codes"].decode("utf-8"), newline="")):
        info[r["code"]] = (r["model"], r["doc"]); cells[(r["model"], r["doc"])] += 1
    if len(info) != 480 or cells != {(m, d): 5 for m in MODELS for d in flaws}:
        raise Stop("the study model list does not hold 5 replies per model and document")
    if any(info.get(c, (0, 0))[1] != d for c, d in doc18.items()):
        raise Stop("a hand-marked reply has another document in the study model list")
    rows, seen = [], set()
    for ln in data["answers"].decode("utf-8").split("\n"):
        if not ln.strip():
            continue
        a = json.loads(ln); c = a["code"]
        if c in seen or c not in info or a["model_returned"] != JUDGE:
            raise Stop("the judge file has a double or unknown reply or another judge")
        seen.add(c); model, doc = info[c]
        if (a["status"] != "ok") != (c in hand) or a["status"] not in ("ok", "invalid_json"):
            raise Stop("the unusable judge answers are not exactly the 18 hand-marked replies")
        if c in hand:
            got = {i: m >= 2 for i, m in hand[c].items()}
        else:
            if validate(a["reply"], list(LABELS)):
                raise Stop("a judge answer does not have the right form")
            by = {i["id"]: i["L2"] for i in json.loads(a["reply"])["flaws"]}
            got = {i: by[lab] for lab, (i, _) in zip(LABELS, flaws[doc])}
        rows += [(model, doc, i, s, got[i], c in hand) for i, s in flaws[doc]]
    if len(seen) != 480:
        raise Stop("the judge file does not hold all 480 replies")
    return rows


def count(rows):
    """key -> [found, judged] for: model, type, (model, type), 'all'"""
    t = collections.defaultdict(lambda: [0, 0])
    for m, _, _, s, f, _ in rows:
        for k in (m, s, (m, s), "all"):
            t[k][0] += f; t[k][1] += 1
    return t


def check_prelim(t, want):
    for k, v in want.items():
        f, n = t[k]
        if (tuple(v) != (f, n)) if isinstance(v, tuple) else v != (200 * f + n) // (2 * n):
            raise Stop("the totals without the 18 differ from the preliminary totals")


def report(rows, flaws):
    with18, without = count(rows), count([r for r in rows if not r[5]])
    n15, lite = collections.defaultdict(lambda: [0, 0]), collections.defaultdict(lambda: [0, 0])
    for m, _, i, _, f, _ in rows:
        t = lite if m == LITE else n15
        t[i][0] += f; t[i][1] += 1
    per = [(d, i, s, n15[i][0], lite[i][0]) for d in sorted(flaws) for i, s in flaws[d]]
    if len(per) != 96 or any(n15[p[1]][1] != 15 or lite[p[1]][1] != 5 for p in per):
        raise Stop("a flaw does not have 15 + 5 results")
    cell = lambda t, k: f"{t[k][0]:>5} of {t[k][1]:<5}{100 * t[k][0] / t[k][1]:>5.1f}%"
    pair = lambda name, k: f"{name:<24}{cell(with18, k)}   {cell(without, k)}"
    head = f"{'':<24}{'with the 18':>20}   {'without the 18':>20}"
    out = ["RESULTS (PILOT round, 480 replies). Found = level 2 or 3.", "Judge: GLM 5.3 Flash (462 replies). Hand marks: 18 replies.", "",
           "1. FOUND BY STUDY MODEL", head] + [pair(n, m) for m, n in MODELS.items()] + [pair("All", "all"), "",
           "2. FOUND BY FLAW TYPE", head] + [pair(s, s) for s in SLOTS] + ["", "3. FOUND BY STUDY MODEL FOR EACH FLAW TYPE", head]
    out += [pair(f"{n} {s}", (m, s)) for m, n in MODELS.items() for s in SLOTS]
    out += ["", "4. EACH OF THE 96 FLAWS (with the 18). Of 15 = Gemini 3.8 Flash + Mistral 5 Nano + Qwen, 5 replies each.",
            f"{'document':<10}{'flaw':<9}{'type':<6}{'of 15':>5}{'%':>6}   {'Flash-Lite of 5':>15}"]
    out += [f"{d:<10}{i:<9}{s:<6}{n:>5}{100 * n / 15:>5.0f}%   {l:>15}" for d, i, s, n, l in per]
    low, high = [p for p in per if p[3] <= 1], [p for p in per if p[3] >= 14]
    out += ["", f"5. SWAP LIST: {len(low) + len(high)} flaws (nothing has been swapped)"]
    for title, ps in (("Found 0 or 1 of 15 (too hard)", low), ("Found 14 or 15 of 15 (too easy)", high)):
        out += [f"{title}: {len(ps)}"] + [f"  {d}  {i:<8} {s}  {n} of 15   Flash-Lite {l} of 5" for d, i, s, n, l in ps]
    b, a = sum(10 * p[3] < 3 * 15 for p in per), sum(10 * p[3] > 8 * 15 for p in per)
    out += ["", "6. HOW MANY OF THE 96, out of 15", f"Below 30% (0 to 4 of 15):   {b}", f"Above 80% (13 to 15 of 15): {a}", f"From 30% to 80%:            {96 - a - b}"]
    group = lambda k: ("all", "") if k == "all" else k if isinstance(k, tuple) else ("all", k) if k in SLOTS else (k, "")
    keys = [*MODELS, *SLOTS, *((m, s) for m in MODELS for s in SLOTS), "all"]
    totals = "study_model,flaw_type,found_with_18,judged_with_18,found_without_18,judged_without_18\n" + "".join(
        ",".join([group(k)[0], group(k)[1] or "all", *map(str, with18[k] + without[k])]) + "\n" for k in keys)
    perflaw = "doc,flaw_id,flaw_type,found_of_15,flash_lite_of_5,swap_list\n" + "".join(
        f"{d},{i},{s},{n},{l},{'too hard' if n <= 1 else 'too easy' if n >= 14 else ''}\n" for d, i, s, n, l in per)
    return without, {"results.txt": "\n".join(out) + "\n", "totals.csv": totals, "per_flaw.csv": perflaw}


def run(argv, marks=MARK_INPUTS, sealed=SEALED_INPUTS, prelim=PRELIM, out_dir=HERE / "out"):
    ap = argparse.ArgumentParser(description="Results of the 480 replies.", allow_abbrev=False)
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    if a.unseal not in (None, "UNSEAL"):
        print("STOP: --unseal must be exactly UNSEAL (nothing opened)"); return 2
    try:
        if out_dir.exists():
            raise Stop("out/ already exists; nothing is overwritten")
        flaws, hand, doc18 = prepare(marks)
        print(f"[checked] {len(hand)} hand-marked replies, {sum(map(len, hand.values()))} marks; {FROM_24} from the 24-reply sheet; 96 flaws")
        if a.unseal is None:
            print("SEALED: judge answers and study model list not opened. Run with --unseal UNSEAL only after the user's OK for this job."); return 0
        rows = collect({n: pinned(n, *v) for n, v in sealed.items()}, flaws, hand, doc18, load_code("validator").validate)
        without, files = report(rows, flaws)
        check_prelim(without, prelim)
        files["hashes.csv"] = "file,sha256\n" + "".join(f"{n},{sha(t.encode('utf-8'))}\n" for n, t in files.items())
        out_dir.mkdir()
        for name, t in files.items():
            with open(out_dir / name, "xb") as fh:
                fh.write(t.encode("utf-8"))
    except Stop as e:
        print(f"STOP: {e} (no result shown)"); return 2
    except Exception as e:  # noqa: BLE001 - the message could hold data, so only its type is shown
        print(f"STOP: unexpected {type(e).__name__} (no result shown)"); return 2
    print("[checked] totals without the 18 equal the preliminary totals\n\n" + files["results.txt"], end=""); return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
