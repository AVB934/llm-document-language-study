"""results_flash.py (2026-12-27, PILOT round 2): results of the 120 Mistral 5 Flash replies, with the definitions of paid round 1.

  python -I -B -X utf8 results_flash.py                    open checks only; judge answers NOT opened, no score shown
  python -I -B -X utf8 results_flash.py --unseal UNSEAL    the results; only after the user's OK for this one job

The round 1 scripts are loaded unchanged (hash-pinned) and their own functions do the counting:
* Scores    = scores_round.py: total out of 20 and the 5 parts out of 4, over the 120 replies; SD = sample SD.
* Found     = results_round.py: the judge's L2 (level 2 or 3), by flaw type S1 to S4. Recall = found / 480 flaws.
* Matched   = metrics_round.py: distinct problem numbers the judge linked to a flaw with L1 TRUE. Precision = matched / problems listed.
* F1        = 2PR / (P + R). All figures are pooled; per-reply means and SDs are in metrics.csv only.
In round 1, hand marks replaced only the 18 unusable judge answers. Here all 120 must be usable, so no hand mark is used.
UNMATCHED DOES NOT MEAN PROVEN FALSE: it only means the judge linked the problem to none of the 4 planted flaws.
The study model list and the marking key are not used: every reply is from one model. No network, no API key, no .env.
Writes out/ (must not exist): results.txt, found.csv, per_flaw.csv, metrics.csv, hashes.csv.
"""
import argparse, collections, hashlib, importlib.util, json, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROUND, ROOT = HERE.parent, HERE.parent.parent
ONE = ROOT / "paid_round_2026-12-22"
CODE = {"metrics_round": (ONE / "metrics_round_2026-12-27" / "metrics_round.py", "cfed9b01c6599047b49a5672dc2c3405379d918cfc1e3191a25fcdbabe406dbd"),
        "scores_round": (ONE / "scores_round.py", "80a773cb0bea5229cbb1680f2e19ebaf2d2ed3c072c7b2ec52aaf214ea5e60ab")}
MODEL, NAME = "mistral-5-flash", "Mistral 5 Flash"
OPEN_INPUTS = {
    "parsed": (ROUND / "parsed" / "parsed_round.jsonl", "1d618088c643856e157e844ebb95b5ee5d6bfd126e7278ee2b9484fe91bb714d"),
    "listed": (ROUND / "judge_inputs" / "judge_inputs_round.jsonl", "7b5c1a0bb6063a0021b10fe5801a70ad129d0ba2f26eda38084cdb04da8ed1d3"),
    "messages": (ROUND / "judge_runs" / "round2" / "messages.jsonl", "ab66dee40a2ff95d8a73f0d0b465ee6cc9d61dfd00f722185103ceca08561ad4"),
    "key": (ROOT / "corpus_main" / "flaw_build" / "answer_key_study.json", "f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a"),
    "sentences": (ROOT / "judge_2026-12-16" / "judge_inputs_2026-12-16.jsonl", "0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c")}
ANSWERS = (ROUND / "judge_runs" / "round2" / "calls.jsonl", "4f2adab2c30d45ce39f2c88b770260464d84c987344c76a392428aabce2781b7")


def load(name):
    path, want = CODE[name]
    if hashlib.sha256(path.read_bytes()).hexdigest() != want:
        raise SystemExit(f"STOP: {name}: hash differs from the pinned value")
    sp = importlib.util.spec_from_file_location(name + "_readonly", path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


MR, S = load("metrics_round"), load("scores_round")
R, M, Stop = MR.R, MR.M, MR.Stop
S.MODELS = {MODEL: NAME}                                  # in memory only: one study model instead of four
jsonl = lambda b: [json.loads(x) for x in b.decode("utf-8").split("\n") if x.strip()]


def prepare(inputs):
    """-> (doc -> its 4 (flaw id, type) in F1-F4 order, code -> (doc, problems listed), the parsed replies). No score is looked at here."""
    data = {n: R.pinned(n, *v) for n, v in inputs.items()}
    flaws, sentence = collections.defaultdict(list), {f["flaw_id"]: " ".join(f["changed_sentence"].split()) for f in jsonl(data["sentences"])}
    for f in json.loads(data["key"].decode("utf-8")):
        flaws[f["doc"]].append((f["id"], f["slot"]))
    if len(flaws) != 24 or any(sorted(s for _, s in v) != list(R.SLOTS) for v in flaws.values()) or {i for v in flaws.values() for i, _ in v} != set(sentence) or len(sentence) != 96:
        raise Stop("the flaw list does not hold 24 documents with 4 flaws each")
    listed = {}
    for r in jsonl(data["listed"]):
        if r["code"] in listed or len(r["problems"]) != r["n_problems"]:
            raise Stop("problem lists: a double reply, or a count that differs from its list")
        listed[r["code"]] = (r["doc"], r["n_problems"])
    if len(listed) != 120 or collections.Counter(d for d, _ in listed.values()) != {d: 5 for d in flaws}:
        raise Stop("the problem lists do not hold 5 replies to each of the 24 documents")
    messages = {m["code"]: m["user"].replace("\r\n", "\n") for m in jsonl(data["messages"])}
    if set(messages) != set(listed):
        raise Stop("the judge messages are not for the same 120 replies")
    for c, (d, _) in listed.items():                      # F1-F4 in the very message the judge got = the order of the answer key
        seen = dict(re.findall(r"^(F[1-4])\nCHANGED SENTENCE: (.*)$", messages[c], re.M))
        if [" ".join(seen.get(lab, "").split()) for lab in R.LABELS] != [sentence[i] for i, _ in flaws[d]]:
            raise Stop("F1-F4 in a judge message are not in the order of the flaw list")
    if any(set(r["scores"]) != set(S.PARTS) for r in jsonl(data["parsed"])):
        raise Stop("the score names differ from paid round 1")
    return flaws, listed, data["parsed"]


def judged(blob, flaws, listed, validate):
    """-> (rows as in results_round.collect(), one metrics_round.per_reply() dict per reply)"""
    rows, replies, seen = [], [], set()
    for a in jsonl(blob):
        c = a["code"]
        if c in seen or c not in listed or a["model_returned"] != R.JUDGE:
            raise Stop("the judge file has a double or unknown reply or another judge")
        seen.add(c); doc, n = listed[c]
        if a["status"] != "ok" or validate(a["reply"], list(R.LABELS), n):
            raise Stop("a judge answer is not usable")
        items = json.loads(a["reply"])["flaws"]
        by = {i["id"]: i["L2"] for i in items}
        rows += [(MODEL, doc, i, s, by[lab], False) for lab, (i, s) in zip(R.LABELS, flaws[doc])]
        replies.append(MR.per_reply(items, n))
    if len(seen) != 120:
        raise Stop("the judge file does not hold all 120 replies")
    return rows, replies


def report(score_rows, rows, replies, flaws):
    try:
        S.check(score_rows)
    except SystemExit:
        raise Stop("the scores are not 24 documents x 5 usable replies with totals that add up") from None
    f, t, s = S.model_figures(score_rows, MODEL), R.count(rows), M.summarise(replies)
    if [s["found"], s["flaws"]] != t["all"] or t["all"][1] != 480:
        raise Stop("the found counts of the two methods differ")
    pc = lambda v: "n/a" if v is None else f"{100 * v:.1f}%"
    out = [f"RESULTS (PILOT round 2): {NAME}, 120 replies. Same definitions as paid round 1.", "Judge: GLM 5.3 Flash, all 120 replies. Found = level 2 or 3.", "",
           "1. SCORES (total out of 20)", f"Average {f['mean']:.2f}   SD {f['sd']:.2f}   lowest {f['low']}   highest {f['high']}   scored 20: {f['n20']}   average gap {f['gap']:.2f}",
           "Average gap = highest minus lowest of the 5 replies on a document, averaged over the 24 documents.", "Average of each part (out of 4):"]
    out += [f"  {p:<29}{v:>5.2f}" for p, v in zip(S.PARTS, f["parts"])]
    out += ["", "2. FLAWS FOUND BY TYPE"] + [f"{k if k != 'all' else 'All':<5}{t[k][0]:>5} of {t[k][1]:<5}{100 * t[k][0] / t[k][1]:>5.1f}%" for k in (*R.SLOTS, "all")]
    out += ["", "3. PRECISION, RECALL, F1 (pooled)", f"Problems listed {s['listed']}, matched {s['matched']}, unmatched {s['unmatched']}",
            f"Precision {pc(s['precision'])}   Recall {pc(s['recall'])}   F1 {pc(s['f1'])}", "", *MR.NOTE, "",
            f"Replies with 0 problems listed (precision undefined for that reply, nothing added to the totals): {s['n_zero_problems']}"]
    per = collections.Counter(r[2] for r in rows if r[4])
    cols = ["n_replies", "n_prec_defined", "n_zero_problems", "flaws", "found", "missed", "listed", "matched", "unmatched", "matched_L2", "unmatched_L2",
            "recall", "precision", "f1", "precision_L2", "mean_recall", "sd_recall", "mean_precision", "sd_precision", "mean_f1", "sd_f1", "mean_fp", "sd_fp", "mean_listed"]
    cell = lambda v: "" if v is None else str(round(v, 4))
    head = ["study_model", *cols, "mean_score", "sd_score", "note"]
    body = [MODEL, *(cell(s[c]) for c in cols), cell(f["mean"]), cell(f["sd"]), "unmatched does not mean proven false"]
    return {"results.txt": "\n".join(out) + "\n",
            "found.csv": "study_model,flaw_type,found,judged\n" + "".join(f"{MODEL},{k},{t[k][0]},{t[k][1]}\n" for k in (*R.SLOTS, "all")),
            "per_flaw.csv": "doc,flaw_id,flaw_type,found_of_5\n" + "".join(f"{d},{i},{sl},{per[i]}\n" for d in sorted(flaws) for i, sl in flaws[d]),
            "metrics.csv": ",".join(head) + "\n" + ",".join(body) + "\n"}


def run(argv, opened=OPEN_INPUTS, answers=ANSWERS, out_dir=HERE / "out"):
    ap = argparse.ArgumentParser(description="Results of the 120 Mistral 5 Flash replies.", allow_abbrev=False)
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    if a.unseal not in (None, "UNSEAL"):
        print("STOP: --unseal must be exactly UNSEAL (nothing opened)"); return 2
    try:
        if out_dir.exists():
            raise Stop("out/ already exists; nothing is overwritten")
        flaws, listed, parsed = prepare(opened)
        print("[checked] 120 replies, 24 documents, 96 flaws; the round 1 scripts and all open inputs match their hashes")
        if a.unseal is None:
            print("SEALED: judge answers not opened, no score shown. Run with --unseal UNSEAL only after the user's OK for this job."); return 0
        rows, replies = judged(R.pinned("answers", *answers), flaws, listed, R.load_code("validator").validate)
        files = report(S.load(parsed), rows, replies, flaws)
        files["hashes.csv"] = "file,sha256\n" + "".join(f"{n},{R.sha(t.encode('utf-8'))}\n" for n, t in files.items())
        out_dir.mkdir()
        for name, t in files.items():
            with open(out_dir / name, "xb") as fh:
                fh.write(t.encode("utf-8"))
    except Stop as e:
        print(f"STOP: {e} (no result shown)"); return 2
    except Exception as e:  # noqa: BLE001 - the message could hold data, so only its type is shown
        print(f"STOP: unexpected {type(e).__name__} (no result shown)"); return 2
    print("\n" + files["results.txt"], end=""); return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
