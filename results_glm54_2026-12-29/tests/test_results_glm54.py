"""Offline tests of results_glm54.py. Scores, problem lists and judge answers are MADE UP; the real judge files, .env and hand sheets cannot be
opened here. Network blocked. Works in tests/_tmp/ (removed at the end)."""
import builtins, contextlib, csv, hashlib, importlib.util, io, json, os, random, shutil, socket, statistics, sys
from pathlib import Path
sys.dont_write_bytecode = True
HC = Path(__file__).resolve().parent.parent; ROOT, TMP = HC.parent, HC / "tests" / "_tmp"
FORBID = {os.path.normcase(str(ROOT / p)) for p in ("glm54_judging_2026-12-28/judge_runs/glm54/calls.jsonl", "paid_round2_2026-12-27/judge_runs/round2/calls.jsonl",
          "paid_round_2026-12-22/judge_v9/runs/round480/calls.jsonl", "glm54_judging_2026-12-28/handmark_24_easy_layout.xlsx", ".env")}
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
sp = importlib.util.spec_from_file_location("rg", HC / "results_glm54.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
RES = []; sha = lambda b: hashlib.sha256(b).hexdigest(); GO = ("--unseal", "UNSEAL"); LAB = ("F1", "F2", "F3", "F4")
def check(n, c, d=""): RES.append(bool(c)); print("PASS" if c else "FAIL", n, "" if c else f"<-- {str(d)[-900:]}")
def go(*argv, **kw):
    o = io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o):
        try: c = P.run(list(argv), **kw)
        except SystemExit as e: c = e.code
    return c, o.getvalue()
KEY = {}; SENT = {f["flaw_id"]: f["changed_sentence"] for f in P.F.jsonl(P.OPEN_INPUTS["sentences"][0].read_bytes())}
for f in json.loads(P.OPEN_INPUTS["key"][0].read_text(encoding="utf-8")): KEY.setdefault(f["doc"], []).append((f["id"], f["slot"]))
def world(name, edit=None):
    d = TMP / name; d.mkdir(); rng = random.Random(3); W = dict(parsed=[], listed=[], messages=[], calls=[]); T = dict(found=dict.fromkeys(("S1", "S2", "S3", "S4"), 0), listed=0, matched=0, totals=[], per={})
    for i, (doc, rep) in enumerate((x, n) for x in sorted(KEY) for n in range(1, 6)):
        c = f"Q-{i:04d}"; n = 0 if i == 7 else rng.randint(1, 9); sc = {p: rng.randint(0, 4) for p in P.S1.PARTS}; items, used = [], set()
        for lab, (fid, slot) in zip(LAB, KEY[doc]):
            j = rng.choice((0, 1, 2, 3)) if n else 0; no = rng.randint(1, n) if j else 0
            if j: used.add(no)
            T["found"][slot] += j >= 2; T["per"][fid] = T["per"].get(fid, 0) + (j >= 2); items.append(dict(id=lab, L1=j >= 1, L2=j >= 2, L3=j >= 3, problem_no=no))
        T["listed"] += n; T["matched"] += len(used); T["totals"].append(sum(sc.values()))
        W["parsed"].append(dict(model="zai-glm-5-4", doc=doc, replica=rep, parse_status="ok", scores=sc, total=sum(sc.values())))
        W["listed"].append(dict(code=c, doc=doc, n_problems=n, problems=["p"] * n)); W["messages"].append(dict(code=c, user="\n".join(f"{lab}\nCHANGED SENTENCE: {SENT[f]}\nx" for lab, (f, _) in zip(LAB, KEY[doc]))))
        W["calls"].append(dict(code=c, status="ok", model_returned="zai-glm-5-3-flash", reply=json.dumps({"flaws": items})))
    if edit: edit(W)
    rng.shuffle(W["calls"]); pin = {}
    for k, v in W.items(): (d / k).write_text("".join(json.dumps(x) + "\n" for x in v), encoding="utf-8"); pin[k] = (d / k, sha((d / k).read_bytes()))
    return dict(opened={**P.OPEN_INPUTS, **{k: pin[k] for k in ("parsed", "listed", "messages")}}, answers=pin["calls"], out_dir=d / "out"), T
c, o = go(out_dir=TMP / "real_out")
check("real open inputs and saved results: checks pass, SEALED, nothing written", c == 0 and "SEALED" in o and not (TMP / "real_out").exists(), o)
w, T = world("good"); c, o = go(**w); check("made-up data, sealed: no result shown", c == 0 and "SEALED" in o and "Average" not in o, o)
check("wrong unseal word refused", go("--unseal", "yes", **w)[0] == 2)
c, o = go(*GO, **w); fo = sum(T["found"].values()); p, r = T["matched"] / T["listed"], fo / 480; f1 = 2 * p * r / (p + r)
check("scores", c == 0 and f"Average {statistics.mean(T['totals']):.2f}   SD {statistics.stdev(T['totals']):.2f}   lowest {min(T['totals'])}   highest {max(T['totals'])}" in o, o)
check("found by type", all(f"{s:<5}{n:>5} of 120" in o for s, n in T["found"].items()) and f"{fo:>5} of 480" in o, o)
check("listed, matched, unmatched", f"Problems listed {T['listed']}, matched {T['matched']}, unmatched {T['listed'] - T['matched']}" in o, o)
check("precision, recall, F1", f"Precision {100 * p:.1f}%   Recall {100 * r:.1f}%   F1 {100 * f1:.1f}%" in o, o)
if c == 0:
    per = {x["flaw_id"]: x for x in csv.DictReader(io.StringIO((w["out_dir"] / "per_flaw.csv").read_text()))}
    check("per flaw of 5, 96 flaws", {k: int(v["glm54_of_5"]) for k, v in per.items()} == T["per"])
    C = {x["figure"]: x for x in csv.DictReader(io.StringIO((w["out_dir"] / "comparison.csv").read_text()))}
    q = lambda f, m: C[f][m]
    check("other models equal their published figures", (q("Mean score (of 20)", "google/gemini-3.8-flash"), q("SD", "google/gemini-3.8-flash"), q("Mean score (of 20)", P.LITE), q("Mean score (of 20)", "mistral-5-nano"), q("SD", "mistral-5-nano"), q("Mean score (of 20)", P.FLASH), q("SD", P.FLASH)) == ("17.02", "1.62", "16.53", "16.69", "1.10", "16.06", "1.15")
          and [q("F1", m) for m in ("google/gemini-3.8-flash", "mistral-5-nano", "qwen/qwen4-35b-a3b", P.LITE, P.FLASH)] == ["89.6%", "79.5%", "39.8%", "59.0%", "72.5%"]
          and [q("Found all (of 480)", m) for m in ("google/gemini-3.8-flash", P.LITE, P.FLASH)] == ["410 85.4%", "223 46.5%", "417 86.9%"], C)
    check("GLM column of the table", q("Found all (of 480)", "zai-glm-5-4") == f"{fo} {100 * r:.1f}%" and q("F1", "zai-glm-5-4") == f"{100 * f1:.1f}%")
    hs = dict(x.split(",") for x in (w["out_dir"] / "hashes.csv").read_text().splitlines()[1:])
    check("hash list matches the files", len(hs) == 4 and all(sha((w["out_dir"] / n).read_bytes()) == h for n, h in hs.items()))
check("four markings shown", all(x in o for x in ("0.715", "strict JSON format off", "FAILED both hand checks", "NOT corrected")))
check("second run refused", go(*GO, **w)[0] == 2)
def stops(n, e):
    w, _ = world(n.replace(" ", "_"), e); c, o = go(*GO, **w); check("stops: " + n, c == 2 and "STOP" in o and "Average" not in o and not w["out_dir"].exists(), o)
stops("unusable judge answer", lambda W: W["calls"][3].update(status="invalid_json"))
stops("missing judge answer", lambda W: W["calls"].pop())
stops("double judge answer", lambda W: W["calls"].append(W["calls"][0]))
stops("another judge", lambda W: W["calls"][0].update(model_returned="x"))
stops("total not the sum", lambda W: W["parsed"][0].update(total=21))
w, _ = world("changed"); w["answers"] = (w["answers"][0], "0" * 64); check("stops: judge file hash differs", go(*GO, **w)[0] == 2)
old = P.second_count; P.second_count = lambda *a: (old(*a)[0], old(*a)[1], 0, 0); w, _ = world("second"); c, o = go(*GO, **w); P.second_count = old
check("stops: second count differs", c == 2 and "second count" in o, o)
check("no forbidden file touched", not bad, bad)
shutil.rmtree(TMP); print(f"{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
