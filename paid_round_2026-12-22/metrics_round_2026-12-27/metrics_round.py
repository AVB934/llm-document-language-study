"""metrics_round.py (2026-12-27, PILOT round): precision, recall, F1 and unmatched problems, with the free-pilot definitions.

  python -I -X utf8 metrics_round.py                    open checks only; judge answers and study model list NOT opened
  python -I -X utf8 metrics_round.py --unseal UNSEAL    the figures; only after the user's OK for this one job

Definitions (metrics_2026-12-21/metrics.py; its own summarise() and f1() are used, pinned by hash):
* Recall    = flaws found at L2 or higher / all flaws (4 per reply). ALL 480 replies: judge on 462, the user's marks on 18.
* Matched   = distinct problem numbers the judge linked to a flaw with L1 TRUE; one problem linked to two flaws counts once.
* Precision = matched / problems listed; undefined when 0 problems are listed. Unmatched = listed - matched. Only the 462 judged replies:
              the hand marks do not say which listed problem matched.
* F1        = 2PR / (P + R). As in the free pilot, P and R come from the same replies: the 462. So F1 uses the recall on the 462, which is
              shown beside the recall on the 480.
* All figures are pooled (from the totals). Per-reply means and SDs, and the L2-matched extra, are in per_model.csv only (the 462).
UNMATCHED DOES NOT MEAN PROVEN FALSE: it only means the judge linked the problem to none of the 4 planted flaws.
Checks: found counts must equal results_2026-12-26/out/totals.csv (already opened), or it stops. No blind code or answer text is shown.
No network, no API key, no .env. Writes out/ (must not exist): metrics.txt, per_model.csv, hashes.csv.
"""
import argparse, collections, csv, hashlib, importlib.util, io, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROUND, ROOT = HERE.parent, HERE.parent.parent
CODE = {"results_round": (ROUND / "results_2026-12-26" / "results_round.py", "d0bc9c8c761f1ee5484f4a56304ea662c6d8cc81838271954bab8e924cfa5be6"),
        "free_pilot_metrics": (ROOT / "metrics_2026-12-21" / "metrics.py", "5aa5841840f33608584427b4bb6cacb14c04261af4a763ad106fa165e1883bc1")}


def load(name):
    path, want = CODE[name]
    if hashlib.sha256(path.read_bytes()).hexdigest() != want:
        raise SystemExit(f"STOP: {name}: hash differs from the pinned value")
    sp = importlib.util.spec_from_file_location(name + "_readonly", path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


R, M = load("results_round"), load("free_pilot_metrics")
Stop, MODELS = R.Stop, R.MODELS
OPEN_INPUTS = {
    "listed": (ROUND / "judge_inputs" / "judge_inputs_round.jsonl", "e7f232a015397e136232d5127b127872f4e6eaa1d1792d0cc8f57284c0924160"),
    "totals": (ROUND / "results_2026-12-26" / "out" / "totals.csv", "047323ace05df6b871cd517bb7db80a6c38362eea480a38894e748a246e61fe9")}
NOTE = ("UNMATCHED DOES NOT MEAN PROVEN FALSE. It only means the judge linked the problem to none of the 4 planted flaws in that document.",
        "An unmatched problem can still be a real weakness of the plan. So precision here is the share of listed problems that match a planted flaw.")


def read_open(inputs, doc18):
    """-> (code -> (doc, problems listed), found totals already opened: model or 'all' -> (with 18, without 18))"""
    data = {n: R.pinned(n, *v) for n, v in inputs.items()}
    listed = {}
    for ln in data["listed"].decode("utf-8").split("\n"):
        if ln.strip():
            r = json.loads(ln)
            if r["code"] in listed or len(r["problems"]) != r["n_problems"]:
                raise Stop("problem lists: a double reply, or a count that differs from its list")
            listed[r["code"]] = (r["doc"], r["n_problems"])
    if len(listed) != 480 or any(listed.get(c, (0,))[0] != d for c, d in doc18.items()):
        raise Stop("the problem lists do not hold the 480 replies")
    totals = {r["study_model"]: ((int(r["found_with_18"]), int(r["judged_with_18"])), (int(r["found_without_18"]), int(r["judged_without_18"])))
              for r in csv.DictReader(io.StringIO(data["totals"].decode("utf-8"))) if r["flaw_type"] == "all"}
    if set(totals) != {*MODELS, "all"}:
        raise Stop("the opened totals do not hold the 4 study models and all")
    return listed, totals


def per_reply(items, n):
    """One judged reply, free-pilot rules. items: the judge's 4 flaw entries (already checked); n: problems listed."""
    m1 = {i["problem_no"] for i in items if i["L1"]}
    m2 = {i["problem_no"] for i in items if i["L2"]}
    found = sum(i["L2"] for i in items)
    rec, prec = found / 4, (len(m1) / n if n else None)
    return dict(listed=n, matched=len(m1), matched_L2=len(m2), found=found, recall=rec, precision=prec, f1=M.f1(prec, rec), fp=n - len(m1))


def judged_replies(data, listed, validate):
    """-> [(model, per_reply dict)] for the usable judge answers (collect() has already checked files, judge and the 18)"""
    model, out = {}, []
    for r in csv.DictReader(io.StringIO(data["codes"].decode("utf-8"), newline="")):
        model[r["code"]] = r["model"]
        if listed.get(r["code"], (0,))[0] != r["doc"]:
            raise Stop("a reply has another document in the problem lists")
    for ln in data["answers"].decode("utf-8").split("\n"):
        if ln.strip():
            a = json.loads(ln)
            if a["status"] == "ok":
                n = listed[a["code"]][1]
                if validate(a["reply"], list(R.LABELS), n):
                    raise Stop("a judge answer does not have the right form, or names a problem that is not listed")
                out.append((model[a["code"]], per_reply(json.loads(a["reply"])["flaws"], n)))
    return out


def report(rows, replies, totals):
    with18, without = R.count(rows), R.count([r for r in rows if not r[5]])
    S = {k: M.summarise([p for m, p in replies if k in (m, "all")]) for k in (*MODELS, "all")}
    for k, s in S.items():
        if (tuple(with18[k]), tuple(without[k])) != totals[k] or (s["found"], s["flaws"]) != tuple(without[k]):
            raise Stop("the found counts differ from the results opened on 2026-12-26")
    pc = lambda v: "n/a" if v is None else f"{100 * v:.1f}%"
    name = lambda k: MODELS.get(k, "All")
    out = ["PRECISION, RECALL, F1 AND UNMATCHED PROBLEMS (PILOT round). Same definitions as the free pilot. Pooled figures.", "",
           "1. RECALL, all 480 replies (judge 462, hand marks 18). Found = level 2 or 3.", f"{'':<24}{'replies':>8}{'flaws':>7}{'found':>7}{'recall':>9}"]
    out += [f"{name(k):<24}{with18[k][1] // 4:>8}{with18[k][1]:>7}{with18[k][0]:>7}{pc(with18[k][0] / with18[k][1]):>9}" for k in S]
    out += ["", f"2. PRECISION AND UNMATCHED, only the {len(replies)} judged replies. Matched = linked by the judge to a planted flaw (level 1 or higher).",
            f"{'':<24}{'replies':>8}{'listed':>8}{'matched':>9}{'unmatched':>11}{'precision':>11}"]
    out += [f"{name(k):<24}{s['n_replies']:>8}{s['listed']:>8}{s['matched']:>9}{s['unmatched']:>11}{pc(s['precision']):>11}" for k, s in S.items()]
    out += ["", *NOTE, "", f"3. F1, only the {len(replies)} judged replies, so precision and recall come from the same replies (as in the free pilot).",
            f"{'':<24}{'precision':>10}{'recall':>9}{'F1':>8}"]
    out += [f"{name(k):<24}{pc(s['precision']):>10}{pc(s['recall']):>9}{pc(s['f1']):>8}" for k, s in S.items()]
    out += ["", f"Judged replies with 0 problems listed (precision undefined for that reply, nothing added to the totals): {S['all']['n_zero_problems']}"]
    cols = ["n_replies", "n_prec_defined", "n_zero_problems", "flaws", "found", "missed", "listed", "matched", "unmatched", "matched_L2", "unmatched_L2",
            "recall", "precision", "f1", "precision_L2", "mean_recall", "sd_recall", "mean_precision", "sd_precision", "mean_f1", "sd_f1",
            "mean_fp", "sd_fp", "mean_listed"]
    cell = lambda v: "" if v is None else str(round(v, 4))
    head = ["study_model", "recall_480", "found_480", "flaws_480"] + [c + "_462" for c in cols] + ["note"]
    body = [[k, cell(with18[k][0] / with18[k][1]), *map(str, with18[k]), *(cell(s[c]) for c in cols), "unmatched does not mean proven false"] for k, s in S.items()]
    return {"metrics.txt": "\n".join(out) + "\n", "per_model.csv": "".join(",".join(r) + "\n" for r in [head, *body])}


def run(argv, marks=R.MARK_INPUTS, opened=OPEN_INPUTS, sealed=R.SEALED_INPUTS, out_dir=HERE / "out"):
    ap = argparse.ArgumentParser(description="Precision, recall, F1 and unmatched problems.", allow_abbrev=False)
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    if a.unseal not in (None, "UNSEAL"):
        print("STOP: --unseal must be exactly UNSEAL (nothing opened)"); return 2
    try:
        if out_dir.exists():
            raise Stop("out/ already exists; nothing is overwritten")
        flaws, hand, doc18 = R.prepare(marks)
        listed, totals = read_open(opened, doc18)
        print(f"[checked] {len(hand)} hand-marked replies; problem lists of {len(listed)} replies; free-pilot script and all open inputs match their hashes")
        if a.unseal is None:
            print("SEALED: judge answers and study model list not opened. Run with --unseal UNSEAL only after the user's OK for this job."); return 0
        data = {n: R.pinned(n, *v) for n, v in sealed.items()}
        validate = R.load_code("validator").validate
        rows = R.collect(data, flaws, hand, doc18, validate)
        files = report(rows, judged_replies(data, listed, validate), totals)
        files["hashes.csv"] = "file,sha256\n" + "".join(f"{n},{R.sha(t.encode('utf-8'))}\n" for n, t in files.items())
        out_dir.mkdir()
        for name, t in files.items():
            with open(out_dir / name, "xb") as fh:
                fh.write(t.encode("utf-8"))
    except Stop as e:
        print(f"STOP: {e} (no result shown)"); return 2
    except Exception as e:  # noqa: BLE001 - the message could hold data, so only its type is shown
        print(f"STOP: unexpected {type(e).__name__} (no result shown)"); return 2
    print("[checked] found counts equal the results opened on 2026-12-26\n\n" + files["metrics.txt"], end=""); return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
