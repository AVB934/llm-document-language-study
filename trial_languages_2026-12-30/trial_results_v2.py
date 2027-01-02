"""trial_results_v2.py (2026-12-31, TRIAL): results for each language, and for English on the same DOC-01 to 04 (all 5 replies each).
Use this one instead of trial_results.py, which is unchanged and whose reading code is used here (hash-pinned).

  python -I -B -X utf8 trial_results_v2.py                    checks only; judge answers NOT opened, no result shown
  python -I -B -X utf8 trial_results_v2.py --unseal UNSEAL    the results; only after the user's OK for this one job

Definitions as in the English results: found = level 2 or 3; recall = found / planted flaws; matched = different problems linked to a flaw at
level 1 or higher; precision = matched / listed; F1 = 2PR / (P + R). Pooled over the replies of a group.
Cut-off (unusable) replies are LEFT OUT of every figure: their flaws are not in any total and do not count as missed.
Where a language has no usable reply to some document, English is also shown on only the documents that language does have.
Agreement = your marks (2 or 3 = found) against the judge's level 2. Needs handcheck_trial14/hashes_locked_trial14.csv, written when the marks
are locked (file, locked_utc, boxes, boxes_filled_0_to_3, sha256); without it --unseal is refused.
PASS RULE, saved before any marking (handcheck_trial14/pass_rule_trial14.md, hash-pinned): level 2 kappa over all 56 flaws of 0.70 or more, not
rounded = judge confirmed for this trial; below it, or not defined, every results file says "judge not confirmed for translated documents".
No pass or fail for a single language.
Writes out/ (must not exist): results.txt, summary.csv, by_document.csv, by_flaw.csv, trial_<language>.csv, hashes.csv. No network, no key.
"""
import collections, csv, hashlib, importlib.util, io, json, re, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GLM = ROOT / "glm54_judging_2026-12-28"


def _load(name, path, want):
    if hashlib.sha256(path.read_bytes()).hexdigest() != want:
        raise SystemExit(f"STOP: {path.name} hash differs from the pinned value")
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


O = _load("trial_results_v1", HERE / "trial_results.py", "bd5225fb3102819ad654a48ade6c64de9087c77a820936766b8e4d1d670593d0")
K = _load("compare_glm24_readonly", GLM / "compare_glm24" / "compare_glm24.py", "6c08ca8e823aab2bba98d002332f4a482bdc5e25dce62d0a2498cee10150f4b5")
C = K.H.load_code("common")
Stop, sha, DOCS, LABELS, LANGS = O.Stop, O.sha, O.DOCS, O.LABELS, O.LANGS
SLOTS = ("S1", "S2", "S3", "S4")
JUDGE_SHA = "fde72db870f3a97f0b02d0bf5fa2caa6a69fe6968e6622bd11c27e4334449c40"      # judge_runs/trial/calls.jsonl, hashed unopened
MESSAGES_SHA = "d020dcf4b91fd12a608055a5239bb95cd70385763e5e4b6c12c9e2a4aa9d2573"
RULE = (HERE / "handcheck_trial14" / "pass_rule_trial14.md", "385361f9419f6fcf8c641a5774ce59d105893644c411144aa8954e492cf9fe91")
PASS_KAPPA, YES, NO = 0.70, "judge confirmed for this trial", "judge not confirmed for translated documents"
ENGLISH = {"table": (GLM / "parsed" / "reply_table.csv", "f3bfce810d35abdf2507cb8ff9e49bad5b3446d3e1e26454a9002f6dd6ad1ccf"),
           "replies": (GLM / "judge_inputs" / "judge_inputs_round.jsonl", "620cccf6404ee9dcb008b0048b8789f512fad951b2b49fca52dd49521d5f93f1"),
           "answers": K.ANSWERS,
           "per_flaw": (ROOT / "results_glm54_2026-12-29" / "out" / "per_flaw.csv", "320a6212c069503c2d8371a99ec50bd6831847ffd252ea4e388c2676e1ea2165")}
NOTES = ("READ WITH THESE RESULTS",
         "- Trial, not main results. One reply per document in each language, 5 in English, so one reply can move a language's figures a lot.",
         "- Cut-off replies are left out of every figure; their flaws are not counted as missed.",
         "- The judge saw the planted flaws in English. It and GLM 5.4 are from the same model family.",
         "- Agreement by language rests on few flaws, so kappa is unsteady. 'not defined' = your marks or the judge's were all the same.")
rows_of = lambda b: list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"), newline="")))
jsonl = lambda b: [json.loads(x) for x in b.decode("utf-8").split("\n") if x.strip()]


def pinned(path, want):
    b = Path(path).read_bytes()
    if sha(b) != want:
        raise Stop(f"{Path(path).name} differs from its pinned hash")
    return b


def read_marks(blob):
    """{(code, flaw_id): mark} from columns A, B, F."""
    ns = K.NS
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        ss = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    out = {}
    for row in root.iter(ns + "row"):
        cell = {}
        for c in row.iter(ns + "c"):
            v = c.find(ns + "v")
            if v is not None and v.text is not None:
                cell[re.sub(r"\d", "", c.get("r"))] = ss[int(v.text)] if c.get("t") == "s" else v.text
        if re.fullmatch(r"L-[A-Z0-9]{4}", cell.get("A", "")) and cell.get("B"):
            k = (cell["A"], cell["B"])
            if cell.get("F") not in ("0", "1", "2", "3") or k in out:
                raise Stop(f"sheet row {row.get('r')}: the mark is not 0, 1, 2 or 3, or the box is there twice")
            out[k] = int(cell["F"])
    return out


def locked(d, want):
    """want = the set of (code, flaw_id) that must be marked."""
    f = d / "handcheck_trial14" / "hashes_locked_trial14.csv"
    if not f.is_file():
        raise Stop("your marks are not locked yet")
    r = rows_of(f.read_bytes())
    if len(r) != 1 or (r[0]["boxes"], r[0]["boxes_filled_0_to_3"]) != (str(len(want)),) * 2:
        raise Stop(f"the lock file does not show {len(want)} of {len(want)} marks")
    m = read_marks(pinned(f.parent / Path(r[0]["file"]).name, r[0]["sha256"]))
    if set(m) != want:
        raise Stop("the marked boxes are not exactly the flaws of the usable replies")
    return m


def english_open(eng):
    """The 20 English replies to DOC-01 to 04; no judge answer."""
    t = {r["code"]: r for r in rows_of(pinned(*eng["table"])) if r["doc"] in DOCS}
    ji = {r["code"]: r for r in jsonl(pinned(*eng["replies"])) if r["doc"] in DOCS}
    if collections.Counter(r["doc"] for r in t.values()) != {x: 5 for x in DOCS} or set(t) != set(ji) or any(r["judge_input"] != "yes" for r in t.values()):
        raise Stop("English does not have 5 judged replies to each of DOC-01 to 04")
    return [dict(language="English", doc=r["doc"], code=c, status="usable", total=r["total"], n_problems=r["n_problems"]) for c, r in t.items()], ji


def figures(rows, ans, flaws, hand):
    """Pooled figures of a group of planned replies. hand: (code, flaw_id) -> mark."""
    use = [r for r in rows if r["status"] == "usable"]; jud = [r for r in use if r["code"] in ans]
    f = dict(replies=len(use), left_out=len(rows) - len(use), not_judged=len(use) - len(jud))
    f["mean_score"] = sum(int(r["total"]) for r in use) / len(use) if use else None
    hit = [(r["doc"], fid, slot, bool(ans[r["code"]][lab]["L2"]), hand.get((r["code"], fid))) for r in jud for lab, (fid, slot) in zip(LABELS, flaws[r["doc"]])]
    f["planted"], f["found"] = len(hit), sum(h[3] for h in hit)
    f["listed"] = sum(int(r["n_problems"]) for r in jud)
    f["matched"] = sum(len({a["problem_no"] for a in ans[r["code"]].values() if a["L1"]}) for r in jud)
    f["recall"] = f["found"] / f["planted"] if f["planted"] else None
    f["precision"] = f["matched"] / f["listed"] if f["listed"] else None
    p, q = f["precision"], f["recall"]
    f["f1"] = None if p is None or q is None else 2 * p * q / (p + q) if p + q else 0.0
    f["type"] = {s: (sum(h[3] for h in hit if h[2] == s), sum(h[2] == s for h in hit)) for s in SLOTS}
    f["doc"] = {d: (sum(h[3] for h in hit if h[0] == d), sum(h[0] == d for h in hit)) for d in DOCS}
    f["flaw"] = {fid: (sum(h[3] for h in hit if h[1] == fid), sum(h[1] == fid for h in hit)) for d in DOCS for fid, _ in flaws[d]}
    pairs = [(h[4] >= 2, h[3]) for h in hit if h[4] is not None]
    f["agree"] = C.agreement(pairs); f["hand_found"] = sum(x for x, _ in pairs)
    return f


pc = lambda v: "-" if v is None else f"{100 * v:.1f}%"
of = lambda t: f"{t[0]} of {t[1]}" if t[1] else "-"
kap = lambda a: "-" if not a["n"] else "not defined" if a["kappa"] != a["kappa"] else f"{a['kappa']:.3f}"


def verdict(kappa):
    return YES if kappa >= PASS_KAPPA else NO             # not rounded; not defined (nan) = not confirmed


def build(rows, ans, flaws, hand, erows, eans, ehand):
    G = {}
    for L in LANGS:
        G[L] = [r for r in rows if r["language"] == L]
    G["English"] = erows
    for L in LANGS:
        have = {r["doc"] for r in G[L] if r["status"] == "usable"}
        if have and have != set(DOCS):
            G[f"English, only {'/'.join(x[-2:] for x in sorted(have))}"] = [r for r in erows if r["doc"] in have]
    fig = {n: figures(rs, {**ans, **eans}, flaws, {**hand, **ehand}) for n, rs in G.items()}
    lines = [("Usable replies", lambda f: str(f["replies"])), ("Left out (cut off)", lambda f: str(f["left_out"])), ("Usable, not judged", lambda f: str(f["not_judged"])),
             ("Mean score (of 20)", lambda f: "-" if f["mean_score"] is None else f"{f['mean_score']:.2f}"), ("Flaws found", lambda f: of((f["found"], f["planted"]))),
             ("Recall", lambda f: pc(f["recall"])), ("Problems listed", lambda f: str(f["listed"])), ("Problems matched", lambda f: str(f["matched"])),
             ("Precision", lambda f: pc(f["precision"])), ("F1", lambda f: pc(f["f1"]))]
    typ = [(f"Found {s}", lambda f, s=s: of(f["type"][s])) for s in SLOTS]
    doc = [(f"Found {d}", lambda f, d=d: of(f["doc"][d])) for d in DOCS]
    agr = [("Flaws you marked", lambda f: str(f["agree"]["n"])), ("Found, your marks", lambda f: of((f["hand_found"], f["agree"]["n"]))),
           ("Judge agrees with you", lambda f: of((f["agree"]["agree"], f["agree"]["n"]))), ("Agreement", lambda f: pc(f["agree"]["agree"] / f["agree"]["n"]) if f["agree"]["n"] else "-"),
           ("Kappa (level 2)", lambda f: kap(f["agree"])), ("Only you: found", lambda f: str(f["agree"]["first_only"])), ("Only judge: found", lambda f: str(f["agree"]["second_only"]))]
    out = ["LANGUAGE TRIAL: GLM 5.4, DOC-01 to DOC-04", "", *NOTES]
    for title, part in (("1. MAIN FIGURES", lines), ("2. FLAWS FOUND BY TYPE", typ), ("3. FLAWS FOUND BY DOCUMENT", doc), ("4. JUDGE AGAINST YOUR MARKS (level 2)", agr)):
        out += ["", title, f"{'':<24}" + "".join(f"{n:>22}" for n in G)] + [f"{n:<24}" + "".join(f"{fn(f):>22}" for f in fig.values()) for n, fn in part]
    al = figures(rows, ans, flaws, hand)["agree"]; label = verdict(al["kappa"])
    out[1:1] = ["", f"JUDGE CHECK: {label.upper()}", f"Level 2 kappa over all {al['n']} marked flaws: {kap(al)} (rule set before marking: 0.70 or more, not rounded). No pass or fail for a single language."]
    out += ["", f"All four languages together: judge agrees with you on {of((al['agree'], al['n']))}, kappa {kap(al)}.",
            "English: your marks cover one reply per document. The full English check was 96 marks on 24 documents, kappa 0.715."]

    def table(head, body):
        s = io.StringIO(); w = csv.writer(s, lineterminator="\n"); w.writerow(head); w.writerows(body); return s.getvalue()
    files = {"results.txt": "\n".join(out) + "\n", "summary.csv": table(["figure", *G], [[n, *(fn(f) for f in fig.values())] for n, fn in lines + typ + doc + agr]),
             "by_document.csv": table(["group", "document", "usable_replies", "left_out", "mean_score", "flaws_found", "flaws_planted"],
                [[n, d, x["replies"], x["left_out"], "" if x["mean_score"] is None else f"{x['mean_score']:.2f}", *(x["doc"][d] if x["doc"][d][1] else ("", ""))]
                 for n in (*LANGS, "English") for d in DOCS for x in [figures([r for r in G[n] if r["doc"] == d], {**ans, **eans}, flaws, {})]]),
             "by_flaw.csv": table(["document", "flaw_id", "type", *(f"{n}_found_of" for n in (*LANGS, "English"))],
                [[d, fid, s, *(of(fig[n]["flaw"][fid]) for n in (*LANGS, "English"))] for d in DOCS for fid, s in flaws[d]])}
    files.update({n: t for n, t in O.build(rows, None, flaws, ans).items() if n.endswith(".csv")})
    for n in [x for x in files if x.endswith(".csv")]:                  # the label goes on every row
        r = list(csv.reader(io.StringIO(files[n], newline="")))
        files[n] = table([*r[0], "judge_check_trial"], [[*x, label] for x in r[1:]])
    return files, fig


def main(argv=None, d=HERE, eng=ENGLISH, ehand=None, judge_sha=JUDGE_SHA, messages_sha=MESSAGES_SHA):
    argv, d = (sys.argv[1:] if argv is None else argv), Path(d)
    if argv not in ([], ["--unseal", "UNSEAL"]):
        print("STOP: only --unseal UNSEAL is allowed (nothing opened)"); return 2
    try:
        if (d / "out").exists():
            raise Stop("out/ already exists; nothing is overwritten")
        pinned(*RULE)
        rows, ji, flaws = O.load_open(d)
        sent = {}
        for f in jsonl(O.pinned("flaws")):
            sent.setdefault(f["doc"], []).append(" ".join(f["changed_sentence"].split()))
        msg = {m["code"]: m["user"].replace("\r\n", "\n") for m in jsonl(pinned(d / "judge_runs/trial/messages.jsonl", messages_sha))}
        for c, r in ji.items():
            seen = re.findall(r"^F[1-4]\nCHANGED SENTENCE: (.*)$", msg.get(c, ""), re.M)
            if [" ".join(s.split()) for s in seen] != sent[r["doc"]]:
                raise Stop("F1 to F4 in a judge message are not the 4 flaws in the expected order")
        erows, eji = english_open(eng)
        if ehand is None:
            ehand = {(r["code"], r["flaw"]): r["hand"] for r in K.prepare(K.INPUTS, K.LOCKED)[0] if r["doc"] in DOCS}
        blob = pinned(d / "judge_runs/trial/calls.jsonl", judge_sha)
        want = {(c, fid) for c, r in ji.items() for fid, _ in flaws[r["doc"]]}
        print(f"[checked] {len(ji)} usable replies, {len(want)} flaws to mark, {len(erows)} English replies, {len(ehand)} English marks; inputs match their hashes")
        if not argv:
            try:
                print(f"[marks] locked: {len(locked(d, want))} of {len(want)}")
            except Stop as e:
                print(f"[marks] {e}")
            print("SEALED: judge answers not opened, no result shown."); return 0
        hand = locked(d, want)
        ans = O.judged(blob, ji)
        mine = b"\n".join(x for x in pinned(*eng["answers"]).split(b"\n") if (m := re.search(rb'"code": ?"([^"]+)"', x)) and m.group(1).decode() in eji)
        eans = O.judged(mine, eji)
        if set(eans) != set(eji):
            raise Stop("an English reply has no usable judge answer")
        files, fig = build(rows, ans, flaws, hand, erows, eans, ehand)
        saved = {r["flaw_id"]: (int(r["glm54_of_5"]), 5) for r in rows_of(pinned(*eng["per_flaw"])) if r["doc"] in DOCS}
        if saved != fig["English"]["flaw"]:
            raise Stop("the English counts differ from the saved English results")
        files["hashes.csv"] = "file,sha256\n" + "".join(f"{n},{sha(t.encode('utf-8'))}\n" for n, t in files.items())
    except (Stop, K.Stop) as e:
        print(f"STOP: {e} (no result shown)"); return 2
    except Exception as e:  # noqa: BLE001 - the message could hold data, so only its type is shown
        print(f"STOP: unexpected {type(e).__name__} (no result shown)"); return 2
    (d / "out").mkdir()
    for n, t in files.items():
        with open(d / "out" / n, "xb") as fh:
            fh.write(t.encode("utf-8"))
    print("\n" + files["results.txt"], end=""); return 0


if __name__ == "__main__":
    sys.exit(main())
