"""Offline tests of results_flash.py. Scores, problem lists and judge answers are MADE UP; the real judge file, marking key, code key and .env
cannot be opened here. The real open inputs are used once, without --unseal. Network blocked. Works in tests/_tmp/ (removed at the end)."""
import builtins, contextlib, csv, hashlib, importlib.util, io, json, os, random, shutil, socket, statistics, sys
from pathlib import Path
sys.dont_write_bytecode = True
HC = Path(__file__).resolve().parent.parent; ROUND, TMP = HC.parent, HC / "tests" / "_tmp"; ONE = ROUND.parent / "paid_round_2026-12-22"
FORBID = {os.path.normcase(str(p)) for p in (ROUND / "judge_runs/round2/calls.jsonl", ROUND / "handcheck_flash10/handcheck_flash10_pick.csv", ROUND / "parsed/code_key_round.csv", ONE / "judge_v9/runs/round480/calls.jsonl", ONE / "parsed/code_key_round.csv", ROUND.parent / ".env")}
bad = []
def guard(real):
    def f(file, mode="r", *a, **k):
        if isinstance(file, (str, os.PathLike)):
            p = os.path.normcase(os.path.abspath(file))
            if p in FORBID or (set(mode) & set("wax+") and not p.startswith(os.path.normcase(str(TMP)))): bad.append(p); raise RuntimeError("forbidden file")
        return real(file, mode, *a, **k)
    return f
def no_net(*a, **k): raise OSError("network blocked")
TMP.mkdir(); builtins.open = guard(builtins.open); io.open = guard(io.open); socket.socket.connect = no_net; socket.getaddrinfo = no_net
sp = importlib.util.spec_from_file_location("rf", HC / "results_flash.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
RES = []; sha = lambda b: hashlib.sha256(b).hexdigest(); GO = ("--unseal", "UNSEAL"); LAB = ("F1", "F2", "F3", "F4")
def check(n, c, d=""): RES.append(bool(c)); print("PASS" if c else "FAIL", n, "" if c else f"<-- {str(d)[-600:]}")
def go(*argv, **kw):
    o = io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o):
        try: c = P.run(list(argv), **kw)
        except SystemExit as e: c = e.code
    return c, o.getvalue()
KEY = {}; SENT = {f["flaw_id"]: f["changed_sentence"] for f in P.jsonl(P.OPEN_INPUTS["sentences"][0].read_bytes())}
for f in json.loads(P.OPEN_INPUTS["key"][0].read_text(encoding="utf-8")): KEY.setdefault(f["doc"], []).append((f["id"], f["slot"]))
def world(name, seed=1, edit=None):
    d = TMP / name; d.mkdir(); rng = random.Random(seed); W = dict(parsed=[], listed=[], messages=[], calls=[]); T = dict(found={s: 0 for s in ("S1", "S2", "S3", "S4")}, listed=0, matched=0, zero=0, totals=[], per={})
    for i, (doc, rep) in enumerate((x, n) for x in sorted(KEY) for n in range(1, 6)):
        c = f"Q-{i:04d}"; n = 0 if i in (7, 50) else rng.randint(1, 9); sc = {p: rng.randint(0, 4) for p in P.S.PARTS}; items, used = [], set()
        for lab, (fid, slot) in zip(LAB, KEY[doc]):
            j = rng.choice((0, 1, 2, 3)) if n else 0; no = rng.randint(1, n) if j else 0
            if j: used.add(no)
            T["found"][slot] += j >= 2; T["per"][fid] = T["per"].get(fid, 0) + (j >= 2); items.append(dict(id=lab, L1=j >= 1, L2=j >= 2, L3=j >= 3, problem_no=no))
        T["listed"] += n; T["matched"] += len(used); T["zero"] += n == 0; T["totals"].append(sum(sc.values()))
        W["parsed"].append(dict(model="mistral-5-flash", doc=doc, replica=rep, parse_status="ok", scores=sc, total=sum(sc.values())))
        W["listed"].append(dict(code=c, doc=doc, n_problems=n, problems=["p"] * n)); W["messages"].append(dict(code=c, user="\n".join(f"{lab}\nCHANGED SENTENCE: {SENT[f]}\nx" for lab, (f, _) in zip(LAB, KEY[doc]))))
        W["calls"].append(dict(code=c, status="ok", model_returned="zai-glm-5-3-flash", reply=json.dumps({"flaws": items}), note="SECRET"))
    if edit: edit(W)
    rng.shuffle(W["calls"]); pin = {}
    for k, v in W.items(): (d / k).write_text("".join(json.dumps(x) + "\n" for x in v), encoding="utf-8"); pin[k] = (d / k, sha((d / k).read_bytes()))
    return dict(opened={**P.OPEN_INPUTS, **{k: pin[k] for k in ("parsed", "listed", "messages")}}, answers=pin["calls"], out_dir=d / "out"), T
w, T = world("good"); c, o = go(**w)
check("without --unseal: SEALED, no score, nothing written", c == 0 and "SEALED" in o and "Average" not in o and not w["out_dir"].exists(), o)
check("wrong unseal word refused", go("--unseal", "yes", **w)[0] == 2 and not w["out_dir"].exists())
c, o = go(*GO, **w); found = sum(T["found"].values()); p, r = T["matched"] / T["listed"], found / 480; f1 = 2 * p * r / (p + r)
check("average score and SD equal a separate calculation", c == 0 and f"Average {statistics.mean(T['totals']):.2f}   SD {statistics.stdev(T['totals']):.2f}   lowest {min(T['totals'])}   highest {max(T['totals'])}" in o, o)
check("found by type equal a separate count, 120 flaws each", all(f"{s:<5}{n:>5} of 120  {100 * n / 120:>5.1f}%" in o for s, n in T["found"].items()) and f"All  {found:>5} of 480" in o, o)
check("listed, matched, unmatched; one problem linked to two flaws counts once", f"Problems listed {T['listed']}, matched {T['matched']}, unmatched {T['listed'] - T['matched']}" in o, o)
check("precision, recall and F1", f"Precision {100 * p:.1f}%   Recall {100 * r:.1f}%   F1 {100 * f1:.1f}%" in o, o)
check("replies with 0 problems counted", o.rstrip().endswith(f": {T['zero']}") and T["zero"] == 2, o)
check("the note 'unmatched does not mean proven false' is shown", "UNMATCHED DOES NOT MEAN PROVEN FALSE" in o)
q = list(csv.DictReader((w["out_dir"] / "per_flaw.csv").open())); check("per_flaw.csv: 96 flaws, right counts", len(q) == 96 and all(int(x["found_of_5"]) == T["per"][x["flaw_id"]] for x in q))
check("no blind code or answer text on screen", "Q-0" not in o and "SECRET" not in o); check("a second run never overwrites", go(*GO, **w)[0] == 2)
# the same made-up replies through the round 1 code itself: same precision, recall, F1 and matched count
v = P.R.load_code("validator").validate; L = {x["code"]: (x["doc"], x["n_problems"]) for x in P.jsonl((TMP / "good/listed").read_bytes())}
codes = "code,model,doc\n" + "".join(f"{k},mistral-5-flash,{x[0]}\n" for k, x in L.items())
old = P.M.summarise([b for _, b in P.MR.judged_replies({"codes": codes.encode(), "answers": (TMP / "good/calls").read_bytes()}, L, v)]); m = next(csv.DictReader((w["out_dir"] / "metrics.csv").open()))
check("same figures as round 1's own judged_replies() and summarise()", all(m[k] == str(round(old[k], 4)) for k in ("precision", "recall", "f1", "matched", "listed", "found", "mean_f1", "sd_precision")), (m, old))
def stops(name, word, edit):
    w, _ = world(name, 2, edit); c, o = go(*GO, **w); return c == 2 and word in o and "no result shown" in o and "SECRET" not in o and "Average" not in o and not w["out_dir"].exists()
def swap(W): u = W["messages"][3]; u["user"] = u["user"].replace("F1\n", "F9\n").replace("F2\n", "F1\n").replace("F9\n", "F2\n")
for nm, word, e in (("119 judge answers", "all 120", lambda W: W["calls"].pop()), ("a double judge answer", "double", lambda W: W["calls"].append(W["calls"][0])), ("another judge model", "another judge", lambda W: W["calls"][0].update(model_returned="x")),
        ("an unusable judge answer", "not usable", lambda W: W["calls"][0].update(status="invalid_json")), ("a judge answer of the wrong form", "not usable", lambda W: W["calls"][0].update(reply='{"flaws": []}')),
        ("F1 and F2 swapped in a message", "order of the flaw list", swap), ("a total that is not the sum", "add up", lambda W: W["parsed"][0].update(total=99)), ("another study model", "add up", lambda W: W["parsed"][0].update(model="x")),
        ("a missing reply", "5 replies", lambda W: W["listed"].pop()), ("a wrong problem count", "count that differs", lambda W: W["listed"][9].update(n_problems=99)), ("other score names", "score names", lambda W: W["parsed"][0].update(scores={"a": 1}))):
    check(f"{nm}: STOP, no result", stops("x" + str(len(RES)), word, e))
w, _ = world("h"); w["answers"] = (w["answers"][0], "0" * 64); c, o = go(*GO, **w); check("changed judge file: STOP", c == 2 and "answers: hash differs" in o, o)
check("nothing forbidden touched so far", not bad, bad)
c, o = go(out_dir=TMP / "real"); check("REAL open inputs, no --unseal: checks pass, SEALED, judge file not opened", c == 0 and "120 replies" in o and "SEALED" in o and "Average" not in o and not bad, o)
shutil.rmtree(TMP); print(f"{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
