"""results_glm54.py (2026-12-29, PILOT): results of the 120 GLM 5.4 replies, and a table beside the other five paid models.

  python -I -B -X utf8 results_glm54.py                    open checks only; judge answers NOT opened, no result shown
  python -I -B -X utf8 results_glm54.py --unseal UNSEAL    the results; only after the user's OK for this one job

Same definitions and method as for the other paid models: paid_round2_2026-12-27/results_flash.py is loaded unchanged (hash-pinned), and it
loads the paid round 1 scripts. Changed in memory only: the model name and the input files.
Found = level 2 or 3. Recall = found / 480. Matched = different problems linked by the judge to a flaw at level 1 or higher.
Precision = matched / listed. F1 = 2PR / (P + R). Pooled figures. SD = sample SD.
Hand marks replace only unusable judge answers (round 1 rule). All 120 GLM answers must be usable, so no hand mark is used.
The judge file is read once; a second, separate count is made from the same bytes and must agree.
The other five models come from their saved result files; their judge answers are NOT opened. Scores of round 1: scores_round.py.
No network, no API key, no .env. Writes out/ (must not exist): results.txt, comparison.csv, per_flaw.csv, metrics.csv, hashes.csv.
"""
import argparse, collections, csv, hashlib, importlib.util, io, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ONE, TWO, GLM = ROOT / "paid_round_2026-12-22", ROOT / "paid_round2_2026-12-27", ROOT / "glm54_judging_2026-12-28"
BASE = (TWO / "results_flash" / "results_flash.py", "ea32d2d61109581b791b8955beceae3be2928e8ab37f32a4c9b4d06d1813d27e")
if hashlib.sha256(BASE[0].read_bytes()).hexdigest() != BASE[1]:
    raise SystemExit("STOP: results_flash.py hash differs from the pinned value")
_s = importlib.util.spec_from_file_location("results_flash_readonly", BASE[0])
F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)
R, Stop = F.R, F.Stop
S1 = F.load("scores_round")                               # a fresh copy: still the 4 study models of round 1
MODEL, NAME = "zai-glm-5-4", "GLM 5.4"
F.MODEL, F.NAME = MODEL, NAME
F.S.MODELS = {MODEL: NAME}
OPEN_INPUTS = {
    "parsed": (GLM / "parsed" / "parsed_round.jsonl", "4324ad1c5a333af6061f16ac56a923e2b1eec74562ebf13aae53dc14e623d362"),
    "listed": (GLM / "judge_inputs" / "judge_inputs_round.jsonl", "620cccf6404ee9dcb008b0048b8789f512fad951b2b49fca52dd49521d5f93f1"),
    "messages": (GLM / "judge_runs" / "glm54" / "messages.jsonl", "bbf6037e03550a48ad36418ea2aadfdcb064b403ad310c1c3447322d7436fdc3"),
    "key": F.OPEN_INPUTS["key"], "sentences": F.OPEN_INPUTS["sentences"]}
ANSWERS = (GLM / "judge_runs" / "glm54" / "calls.jsonl", "343f2c89a8ebb1558c3ae4942fe06941118306b424798cc102bc0aef2c1a9a6e")
SAVED = {
    "round 1 totals": (ONE / "results_2026-12-26" / "out" / "totals.csv", "047323ace05df6b871cd517bb7db80a6c38362eea480a38894e748a246e61fe9"),
    "round 1 per flaw": (ONE / "results_2026-12-26" / "out" / "per_flaw.csv", "013a12e015c9bfa1a704d1b4f4b43d87b7ffe0a407ed938543f2415e8460eec8"),
    "round 1 metrics": (ONE / "metrics_round_2026-12-27" / "out" / "per_model.csv", "47948b356d524ad82e833c164e31b1ce42d949de417db74fb356708b1261e08a"),
    "round 1 parsed": (ONE / "parsed" / "parsed_round.jsonl", S1.PARSED_SHA),
    "Flash parsed": F.OPEN_INPUTS["parsed"],
    "Flash metrics": (TWO / "results_flash" / "out" / "metrics.csv", "d13c50436b53d64f5ff112cfd32eba4198609acbcb958fe8f3a36bea61e9f20b"),
    "Flash found": (TWO / "results_flash" / "out" / "found.csv", "d6d2c42beb54e308544d2a806df6f23eebb0cf12214bf390fa5cc09d2873d322"),
    "Flash per flaw": (TWO / "results_flash" / "out" / "per_flaw.csv", "1f4f8b5a814071cd539a058c3db98921c7f0cfb16d3b0670f9496e679c2d9025")}
FLASH, LITE = "mistral-5-flash", R.LITE
SHORT = {MODEL: "GLM 5.4 [a,b]", "google/gemini-3.8-flash": "Gem 3.8 Flash", "qwen/qwen4-35b-a3b": "Qwen4-35B", "mistral-5-nano": "Mistral 5 Nano",
         FLASH: "Mis 5 Flash [c]", LITE: "Flash-Lite [d]"}
NOTES = (
    "[a] GLM 5.4: the judge check passed narrowly (level 2 kappa 0.715, rule 0.70 or more). The judge, GLM 5.3 Flash, is from the same model family.",
    "[b] GLM 5.4 ran with the strict JSON format off. The other paid models had it on.",
    "[c] Mistral 5 Flash: the judge FAILED both hand checks (level 2 kappa 0.459 and 0.636), so its flaw figures are not confirmed.",
    "[d] Flash-Lite: the counting error is NOT corrected. In 17 of 120 replies several problems on one line were counted as 1 problem",
    "    (245 counted, 275 with the corrected reader), and the judge saw that old numbering. Its problem figures are affected.",
    "Round 1 models (Gemini 3.8 Flash, Qwen, Nano, Flash-Lite): found counts use the judge on 462 replies and hand marks on 18.",
    "Their problem, precision and F1 rows use only the judged replies (119, 119, 120 and 104), as reported before.")
table = lambda b: list(csv.DictReader(io.StringIO(b.decode("utf-8"), newline="")))


def second_count(blob, flaws, listed):
    """A separate count from the same bytes, without the round 1 functions."""
    found, per, lst, hit = collections.Counter(), collections.Counter(), 0, 0
    for ln in blob.decode("utf-8").splitlines():
        if not ln.strip():
            continue
        a = json.loads(ln); doc, n = listed[a["code"]]; lst += n; linked = []
        for e in json.loads(a["reply"])["flaws"]:
            fid, slot = flaws[doc][int(e["id"][1]) - 1]
            if e["L2"] is True:
                found[slot] += 1; per[fid] += 1
            if e["L1"] is True and e["problem_no"] not in linked:
                linked.append(e["problem_no"])
        hit += len(linked)
    return found, per, lst, hit


def others(saved):
    """-> model -> figures of the five other paid models, from saved files only"""
    d = {n: R.pinned(n, *v) for n, v in saved.items()}
    out, r1 = {}, S1.load(d["round 1 parsed"]); S1.check(r1)
    for m in S1.MODELS:
        x = next(r for r in table(d["round 1 metrics"]) if r["study_model"] == m)
        found = {r["flaw_type"]: (int(r["found_with_18"]), int(r["judged_with_18"])) for r in table(d["round 1 totals"]) if r["study_model"] == m}
        out[m] = dict(score=S1.model_figures(r1, m), found=found, n=int(x["n_replies_462"]), listed=int(x["listed_462"]), matched=int(x["matched_462"]),
                      unmatched=int(x["unmatched_462"]), precision=float(x["precision_462"]), recall_f1=float(x["recall_462"]), f1=float(x["f1_462"]))
    x = table(d["Flash metrics"])[0]
    out[FLASH] = dict(score=S1.model_figures(S1.load(d["Flash parsed"]), FLASH), n=int(x["n_replies"]), listed=int(x["listed"]), matched=int(x["matched"]),
                      found={r["flaw_type"]: (int(r["found"]), int(r["judged"])) for r in table(d["Flash found"])},
                      unmatched=int(x["unmatched"]), precision=float(x["precision"]), recall_f1=float(x["recall"]), f1=float(x["f1"]))
    if any(set(v["found"]) != {*R.SLOTS, "all"} or v["found"]["all"][1] != 480 or v["score"]["n"] != 120 for v in out.values()):
        raise Stop("a saved result file does not have the expected rows")
    return out, {r["flaw_id"]: r for r in table(d["round 1 per flaw"])}, {r["flaw_id"]: r["found_of_5"] for r in table(d["Flash per flaw"])}


def build(parsed, blob, flaws, listed, validate, saved):
    rows, replies = F.judged(blob, flaws, listed, validate)
    base = F.report(F.S.load(parsed), rows, replies, flaws)          # also runs the score and found checks
    t, s = R.count(rows), F.M.summarise(replies)
    per = collections.Counter({i: 0 for v in flaws.values() for i, _ in v}); per.update(r[2] for r in rows if r[4])
    found2, per2, lst2, hit2 = second_count(blob, flaws, listed)
    if any(found2[k] != t[k][0] for k in R.SLOTS) or any(per2[i] != n for i, n in per.items()) or (lst2, hit2) != (s["listed"], s["matched"]):
        raise Stop("the second count differs from the first")
    five, pf1, pf2 = others(saved)
    if set(pf1) != set(per) or set(pf2) != set(per):
        raise Stop("the saved per-flaw files do not hold the same 96 flaws")
    A = {MODEL: dict(score=F.S.model_figures(F.S.load(parsed), MODEL), found={k: tuple(t[k]) for k in (*R.SLOTS, "all")}, n=120, listed=s["listed"],
                     matched=s["matched"], unmatched=s["unmatched"], precision=s["precision"], recall_f1=s["recall"], f1=s["f1"]), **five}
    A = {m: A[m] for m in SHORT}
    pct = lambda v: f"{100 * v:.1f}%"
    L = [("Mean score (of 20)", lambda a: f"{a['score']['mean']:.2f}"), ("SD", lambda a: f"{a['score']['sd']:.2f}"),
         ("Range", lambda a: f"{a['score']['low']}-{a['score']['high']}")]
    L += [(p, lambda a, i=i: f"{a['score']['parts'][i]:.2f}") for i, p in enumerate(S1.PARTS)]
    L += [(f"Found {k} (of 120)", lambda a, k=k: f"{a['found'][k][0]} {pct(a['found'][k][0] / a['found'][k][1])}") for k in R.SLOTS]
    L += [("Found all (of 480)", lambda a: f"{a['found']['all'][0]} {pct(a['found']['all'][0] / 480)}"),
          ("Replies used below", lambda a: str(a["n"])), ("Problems listed", lambda a: str(a["listed"])), ("Matched", lambda a: str(a["matched"])),
          ("Unmatched", lambda a: str(a["unmatched"])), ("Precision", lambda a: pct(a["precision"])), ("Recall (same replies)", lambda a: pct(a["recall_f1"])), ("F1", lambda a: pct(a["f1"]))]
    grid = [(n, [f(a) for a in A.values()]) for n, f in L]
    dist = collections.Counter(per.values())
    order = [(d, i, sl) for d in sorted(flaws) for i, sl in flaws[d]]
    out = [base["results.txt"].replace("RESULTS (PILOT round 2): ", "RESULTS (PILOT): ").rstrip("\n"), "",
           "4. BESIDE THE OTHER FIVE PAID MODELS", f"{'':<27}" + "".join(f"{n:>17}" for n in SHORT.values())]
    out += [f"{n:<27}" + "".join(f"{v:>17}" for v in vs) for n, vs in grid] + ["", *NOTES, "",
            "5. EACH FLAW: found in how many of the 5 GLM 5.4 replies", "times found: " + " | ".join(f"{k} of 5: {dist[k]} flaws" for k in range(6)),
            "Of 15 = Gemini 3.8 Flash + Mistral 5 Nano + Qwen together (their saved file has no split by model).",
            f"{'document':<10}{'flaw':<9}{'type':<6}{'GLM of 5':>9}{'Mis Flash of 5':>16}{'Flash-Lite of 5':>17}{'of 15':>7}"]
    out += [f"{d:<10}{i:<9}{sl:<6}{per[i]:>9}{pf2[i]:>16}{pf1[i]['flash_lite_of_5']:>17}{pf1[i]['found_of_15']:>7}" for d, i, sl in order]
    q = io.StringIO(); w = csv.writer(q, lineterminator="\n"); w.writerow(["figure", *A]); w.writerows([n, *vs] for n, vs in grid)
    w.writerow(["note", "judge check passed narrowly (kappa 0.715), same family as judge; strict JSON format off", "", "", "",
                "judge failed both hand checks (kappa 0.459, 0.636)", "counting error not corrected"])
    return {"results.txt": "\n".join(out) + "\n", "comparison.csv": q.getvalue(), "metrics.csv": base["metrics.csv"],
            "per_flaw.csv": "doc,flaw_id,flaw_type,glm54_of_5,mistral_5_flash_of_5,flash_lite_of_5,gemini38_nano_qwen_of_15\n" + "".join(
                f"{d},{i},{sl},{per[i]},{pf2[i]},{pf1[i]['flash_lite_of_5']},{pf1[i]['found_of_15']}\n" for d, i, sl in order)}


def run(argv, opened=OPEN_INPUTS, answers=ANSWERS, saved=SAVED, out_dir=HERE / "out"):
    ap = argparse.ArgumentParser(description="Results of the 120 GLM 5.4 replies.", allow_abbrev=False)
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    if a.unseal not in (None, "UNSEAL"):
        print("STOP: --unseal must be exactly UNSEAL (nothing opened)"); return 2
    try:
        if out_dir.exists():
            raise Stop("out/ already exists; nothing is overwritten")
        flaws, listed, parsed = F.prepare(opened)
        others(saved)
        print("[checked] 120 replies, 24 documents, 96 flaws; scripts, open inputs and the saved results of the other five models match their hashes")
        if a.unseal is None:
            print("SEALED: judge answers not opened, no result shown. Run with --unseal UNSEAL only after the user's OK for this job."); return 0
        files = build(parsed, R.pinned("answers", *answers), flaws, listed, R.load_code("validator").validate, saved)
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
