"""trial_results.py (2026-12-30, TRIAL): one table for each language. Never reads or writes the main results.

  python -I -B -X utf8 trial_results.py                    checks only; judge answers NOT opened, no result shown
  python -I -B -X utf8 trial_results.py --unseal UNSEAL    the tables; only after the user's OK for this one job

Found = level 2 or 3, matched = different problems linked to a flaw at level 1 or higher, precision = matched / listed: as in the English results.
A reply without a usable answer, or without a usable judge answer, is blank, never 0. Flaws found is given both ways: without those replies,
and counted as nothing found (of 16). Writes out/ (must not exist): one .csv for each language and tables.txt. No network, no key.
"""
import csv, hashlib, importlib.util, io, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sha = lambda b: hashlib.sha256(b).hexdigest()
PINS = {"key": ("corpus_main/flaw_build/answer_key_study.json", "f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a"),
        "flaws": ("judge_2026-12-16/judge_inputs_2026-12-16.jsonl", "0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c"),
        "validator": ("judge_2026-12-16/validate_judge_output.py", "5773aca974820088854f6a3c58ad0dfd656bee8d195d41a33d0d235f15973cf6")}
LANGS, DOCS, LABELS = ("Telugu", "German", "Arabic", "Spanish"), ("DOC-01", "DOC-02", "DOC-03", "DOC-04"), ("F1", "F2", "F3", "F4")
PARTS = ("company_and_products", "target_market_and_customers", "competition", "strategy_and_growth_plans", "financial_summary")
HEAD = ("LANGUAGE TRIAL (2026-12-30): GLM 5.4, one reply per document. NOT main results; do not compare languages with these numbers.",
        "The judge saw the planted flaws in English. It has only been hand-checked on English replies, so found/matched figures are NOT confirmed.")


class Stop(Exception):
    pass


def pinned(n):
    b = (ROOT / PINS[n][0]).read_bytes()
    if sha(b) != PINS[n][1]:
        raise Stop(f"{PINS[n][0]} differs from its pinned hash")
    return b


def load_open(d):
    """Everything except the judge answers."""
    if not (d / "parsed" / "hashes.csv").is_file():
        raise Stop("parsed/ is missing; do trial_parse.py first")
    for r in csv.DictReader(io.StringIO((d / "parsed" / "hashes.csv").read_text(encoding="utf-8"))):
        if not (d / r["file"]).is_file() or sha((d / r["file"]).read_bytes()) != r["sha256"]:
            raise Stop(f"{r['file']} is missing or changed since the parse step")
    rows = list(csv.DictReader(io.StringIO((d / "parsed" / "reply_table.csv").read_bytes().decode("utf-8"), newline="")))
    if sorted((r["language"], r["doc"]) for r in rows) != sorted((l, x) for l in LANGS for x in DOCS):
        raise Stop("the reply table does not hold 4 languages x 4 documents, each once")
    ji = {r["code"]: r for r in map(json.loads, (d / "judge_inputs" / "judge_inputs_round.jsonl").read_text(encoding="utf-8").split("\n")[:-1])}
    if set(ji) != {r["code"] for r in rows if r["status"] == "usable"}:
        raise Stop("the judge inputs are not exactly the usable replies")
    slot = {f["id"]: f["slot"] for f in json.loads(pinned("key"))}
    flaws = {}
    for r in map(json.loads, pinned("flaws").decode("utf-8").splitlines()):
        flaws.setdefault(r["doc"], []).append((r["flaw_id"], slot[r["flaw_id"]]))
    return rows, ji, flaws


def judged(blob, ji):
    """code -> its 4 judged flaws. Only usable answers to exactly the message made for that code."""
    pinned("validator")
    s = importlib.util.spec_from_file_location("validator_trial", ROOT / PINS["validator"][0]); v = importlib.util.module_from_spec(s); s.loader.exec_module(v)
    out = {}
    for r in map(json.loads, filter(str.strip, blob.decode("utf-8").split("\n"))):
        if r["code"] not in ji:
            raise Stop("a judge answer has an unknown code")
        if r["status"] != "ok":
            continue
        x = ji[r["code"]]
        if r["code"] in out or r["user_sha256"] != x["user_sha256"] or v.validate(r["reply"], list(LABELS), x["n_problems"]):
            raise Stop("a judge answer is double, belongs to another message, or is not valid")
        out[r["code"]] = {f["id"]: f for f in json.loads(r["reply"])["flaws"]}
    return out


def build(rows, ji, flaws, ans):
    files, text = {}, list(HEAD)
    share = lambda a, b: f"{a} of {b}" + (f" ({100 * a / b:.0f}%)" if b else "")
    for L in LANGS:
        table, tot = [], dict(found=0, judged=0, listed=0, matched=0, scores=[])
        for r in sorted((x for x in rows if x["language"] == L), key=lambda x: x["doc"]):
            a = ans.get(r["code"]) if r["status"] == "usable" else None
            t = {"document": r["doc"], "status": r["status"] if r["status"] != "usable" or a else "usable, NOT JUDGED", "score_of_20": r["total"], **{p: r[p] for p in PARTS},
                 "problems_listed": r["n_problems"], "copied_sentences_found": r["copied_found"], "reply_language": r["reply_language"]}
            fl = flaws[r["doc"]]
            t.update({f"found_{fl[k][1]}": f"{fl[k][0]}: " + (("yes" if a[lab]["L2"] else "no") if a else "") for k, lab in enumerate(LABELS)})
            found = sum(a[x]["L2"] for x in LABELS) if a else ""
            matched = len({a[x]["problem_no"] for x in LABELS if a[x]["L1"]}) if a else ""
            t.update(flaws_found_of_4=found, problems_matched=matched, problems_unmatched=int(r["n_problems"]) - matched if a else "")
            table.append(t)
            if r["status"] == "usable":
                tot["scores"].append(int(r["total"]))
            if a:
                tot["found"] += found; tot["judged"] += 4; tot["listed"] += int(r["n_problems"]); tot["matched"] += matched
        s = io.StringIO(); w = csv.DictWriter(s, list(table[0]), lineterminator="\n"); w.writeheader(); w.writerows(table)
        files[f"trial_{L.lower()}.csv"] = s.getvalue()
        text += ["", f"{L.upper()}", f"{'document':<10}{'status':<20}{'score':>6}{'found':>7}{'listed':>8}{'matched':>9}  {'reply language':<20}flaws found"]
        for t in table:
            f4 = [k for k in t if k.startswith("found_")]
            text.append(f"{t['document']:<10}{t['status']:<20}{t['score_of_20'] or '-':>6}{str(t['flaws_found_of_4']) or '-':>7}{t['problems_listed'] or '-':>8}{str(t['problems_matched']) or '-':>9}"
                        f"  {t['reply_language'] or '-':<20}" + ", ".join(t[k] for k in f4))
        text += [f"Flaws found: {share(tot['found'], tot['judged'])} without unusable or unjudged replies; {share(tot['found'], 16)} counting them as nothing found",
                 f"Mean score: {sum(tot['scores']) / len(tot['scores']):.2f} of 20 ({len(tot['scores'])} replies)" if tot["scores"] else "Mean score: none",
                 f"Precision: {share(tot['matched'], tot['listed'])}"]
    files["tables.txt"] = "\n".join(text) + "\n"
    return files


def main(argv=None, d=HERE):
    argv, d = (sys.argv[1:] if argv is None else argv), Path(d)
    if argv not in ([], ["--unseal", "UNSEAL"]):
        print("STOP: only --unseal UNSEAL is allowed (nothing opened)"); return 2
    try:
        if (d / "out").exists():
            raise Stop("out/ already exists; nothing is overwritten")
        rows, ji, flaws = load_open(d)
        print(f"[checked] 16 planned replies, {len(ji)} usable; files match their hashes")
        if not argv:
            print("SEALED: judge answers not opened, no result shown."); return 0
        p = d / "judge_runs" / "trial" / "calls.jsonl"
        if not p.is_file():
            raise Stop("there are no judge answers yet")
        blob = p.read_bytes(); files = build(rows, ji, flaws, judged(blob, ji))
        files["hashes.csv"] = "file,sha256\n" + "".join(f"{n},{sha(t.encode('utf-8'))}\n" for n, t in files.items()) + f"judge_runs/trial/calls.jsonl,{sha(blob)}\n"
    except Stop as e:
        print(f"STOP: {e} (no result shown)"); return 2
    (d / "out").mkdir()
    for n, t in files.items():
        with open(d / "out" / n, "xb") as fh:
            fh.write(t.encode("utf-8"))
    print("\n" + files["tables.txt"], end=""); return 0


if __name__ == "__main__":
    sys.exit(main())
