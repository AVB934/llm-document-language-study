"""Offline tests for metrics_round.py. Judge answers, study model list, problem lists and opened totals are MADE UP. The user's locked sheets
and the flaw list are real (as in test_results_round.py). Network blocked. Works in tests/_tmp/ (made and removed here).
Run from metrics_round_2026-12-27/: python -I -X utf8 tests/test_metrics_round.py"""
import sys
sys.dont_write_bytecode = True
import contextlib, csv, hashlib, importlib.util, io, json, random, re, shutil, socket, traceback
from pathlib import Path
HC = Path(__file__).resolve().parent.parent; TMP = HC / "tests" / "_tmp"
def _no(*a, **k): raise RuntimeError("network blocked in tests")
socket.socket = _no
sha = lambda b: hashlib.sha256(b).hexdigest()
RES = []
def check(n, c, d=""):
    RES.append(bool(c)); print(f"[{'PASS' if c else 'FAIL'}] {n}" + (f"  ({str(d)[:600]})" if not c and d != "" else ""))
OPENED = []; _rb = Path.read_bytes
def spy(self): OPENED.append(str(self)); return _rb(self)
Path.read_bytes = spy
sp = importlib.util.spec_from_file_location("mr", HC / "metrics_round.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir()
def go(argv=("--unseal", "UNSEAL"), **kw):
    s = io.StringIO()
    with contextlib.redirect_stdout(s), contextlib.redirect_stderr(s):
        try: c = P.run(list(argv), **kw)
        except SystemExit as e: c = e.code
    return c, s.getvalue()
NAMES = list(P.MODELS); LITE = P.R.LITE
FLAWS, HAND, DOC18 = P.R.prepare(P.R.MARK_INPUTS)
def item(lab, lv, pn): return dict(id=lab, L1=lv >= 1, L2=lv >= 2, L3=lv >= 3, problem_no=pn)

def world(name, seed, edit=None):
    """Made-up files + the truth: [model, by hand, listed, [(level, problem number) x 4]]"""
    rng = random.Random(seed); recs, key, lists, truth = [], [], [], []; n = 0
    for d in FLAWS:
        cells = [(m, k) for m in NAMES for k in range(5)]; special = dict(zip(rng.sample(cells, 20), [c for c in DOC18 if DOC18[c] == d]))
        for m, k in cells:
            c = special.get((m, k)); hand = c is not None
            if not hand: c = f"Q-{n:04d}"; n += 1
            size = 0 if not hand and m == LITE and rng.random() < .15 else rng.randint(1, 9)
            if hand: got = [(v, None) for v in HAND[c].values()]
            else: got = [(lv, rng.randint(1, size) if lv else 0) for lv in (rng.choice((0, 0, 1, 2, 3)) if size else 0 for _ in range(4))]
            truth.append((m, hand, size, got)); key.append((c, m, d)); lists.append(dict(code=c, doc=d, n_problems=size, problems=["SECRET"] * size))
            fl = [item(f"F{i}", *g) for i, g in enumerate(got, 1)] if not hand else []; rng.shuffle(fl)
            recs.append(dict(code=c, status="invalid_json" if hand else "ok", model_returned=P.R.JUDGE, reply="SECRET" if hand else json.dumps({"flaws": fl})))
    tot = [["study_model", "flaw_type", "found_with_18", "judged_with_18", "found_without_18", "judged_without_18"]]
    for g in NAMES + ["all"]:
        T = [t for t in truth if g in ("all", t[0])]; J = [t for t in T if not t[1]]; F = lambda ts: sum(lv >= 2 for t in ts for lv, _ in t[3])
        tot.append([g, "all", F(T), 4 * len(T), F(J), 4 * len(J)])
    if edit: edit(recs, key, lists, tot)
    for x in (recs, key, lists): rng.shuffle(x)
    jl = lambda x: "".join(json.dumps(r) + "\n" for r in x)
    fs = {"answers": jl(recs), "listed": jl(lists), "totals": "".join(",".join(map(str, r)) + "\n" for r in tot),
          "codes": "code,call_id,model,doc,replica,attempt,raw_file\n" + "".join(f"{c},x,{m},{d},1,1,SECRET\n" for c, m, d in key)}
    f = {}
    for k, t in fs.items():
        p = TMP / f"{name}_{k}"; p.write_bytes(t.encode()); f[k] = (p, sha(t.encode()))
    return dict(sealed={k: f[k] for k in ("answers", "codes")}, opened={k: f[k] for k in ("listed", "totals")}, out_dir=TMP / f"out_{name}"), truth

try:
    # worked out by hand
    # A: 5 listed; F1 L3 problem 2, F2 L1 only problem 2 (same problem), F3 L2 problem 4, F4 missed
    a = P.per_reply([item("F1", 3, 2), item("F2", 1, 2), item("F3", 2, 4), item("F4", 0, 0)], 5)
    check("by hand A: matched 2 of 5 (shared problem once), unmatched 3, found 2, P .4 R .5 F1 .4444", (a["matched"], a["fp"], a["found"], a["matched_L2"], a["precision"], a["recall"]) == (2, 3, 2, 2, .4, .5) and abs(a["f1"] - 4 / 9) < 1e-12, a)
    # B: 3 listed; one flaw at L1 only -> matched 1, found 0
    b = P.per_reply([item("F1", 1, 3), item("F2", 0, 0), item("F3", 0, 0), item("F4", 0, 0)], 3)
    check("by hand B: L1 only is matched but not found; F1 0", (b["matched"], b["fp"], b["found"], b["matched_L2"], b["f1"]) == (1, 2, 0, 0, 0.0), b)
    z = P.per_reply([item(f"F{i}", 0, 0) for i in range(1, 5)], 0)
    check("by hand C: 0 listed: precision and F1 undefined, recall 0, unmatched 0", (z["precision"], z["f1"], z["recall"], z["fp"]) == (None, None, 0, 0), z)
    s = P.M.summarise([a, b, z])   # 8 listed, 3 matched, 2 of 12 found: P 3/8, R 1/6, F1 = 6/26
    check("by hand A+B+C pooled: P 3/8, R 1/6, F1 3/13, unmatched 5", (s["listed"], s["matched"], s["unmatched"], s["found"], s["flaws"]) == (8, 3, 5, 2, 12) and abs(s["f1"] - 3 / 13) < 1e-12, s)

    OPENED.clear(); c, o = go((), out_dir=TMP / "o0")
    check("real open inputs, no --unseal: SEALED, judge file and model list not opened, nothing written", c == 0 and "SEALED" in o and not any("calls.jsonl" in x or "code_key" in x for x in OPENED) and not (TMP / "o0").exists(), o)
    OPENED.clear(); c, o = go(("--unseal", "yes")); check("wrong unseal word: refused, nothing opened", c == 2 and not OPENED, o)

    for seed in (1, 2, 3):
        w, T = world(f"w{seed}", seed); c, o = go(**w); flat = [" ".join(x.split()) for x in o.splitlines()]; ok = {1: True, 2: True, 3: True}; csvok = True
        rows = {r["study_model"]: r for r in csv.DictReader(io.StringIO((w["out_dir"] / "per_model.csv").read_text("utf-8")))} if c == 0 else {}
        for g in NAMES + ["all"]:
            nm = P.MODELS.get(g, "All"); A = [t for t in T if g in ("all", t[0])]; J = [t for t in A if not t[1]]
            f480 = sum(lv > 1 for t in A for lv, _ in t[3]); f462 = sum(lv > 1 for t in J for lv, _ in t[3])
            li = sum(t[2] for t in J); ma = sum(len({pn for lv, pn in t[3] if lv}) for t in J); p, r = ma / li, f462 / (4 * len(J)); f = 2 * p * r / (p + r)
            ok[1] &= f"{nm} {len(A)} {4 * len(A)} {f480} {100 * f480 / (4 * len(A)):.1f}%" in flat
            ok[2] &= f"{nm} {len(J)} {li} {ma} {li - ma} {100 * p:.1f}%" in flat
            ok[3] &= f"{nm} {100 * p:.1f}% {100 * r:.1f}% {100 * f:.1f}%" in flat
            q = rows.get(g, {}); csvok &= bool(q) and (int(q["listed_462"]), int(q["matched_462"]), int(q["unmatched_462"]), int(q["found_480"])) == (li, ma, li - ma, f480) and abs(float(q["f1_462"]) - f) < 1e-4 and abs(float(q["precision_462"]) - p) < 1e-4
        for k, what in ((1, "recall on 480"), (2, "listed, matched, unmatched, precision on 462"), (3, "F1 on 462")): check(f"seed {seed}: {what}, 4 models and all", c == 0 and ok[k], o)
        check(f"seed {seed}: csv agrees", csvok)
        z = sum(not t[1] and t[2] == 0 for t in T); check(f"seed {seed}: replies with 0 problems counted ({z})", z > 0 and f"the totals): {z}" in o, o)
        allt = o + "".join(x.read_text("utf-8") for x in w["out_dir"].iterdir()) if c == 0 else "SECRET"
        check(f"seed {seed}: unmatched note there; no code or text shown", "UNMATCHED DOES NOT MEAN PROVEN FALSE" in o and not re.search(r"SECRET|Q-\d{4}|P-[A-Z0-9]{4}\b", allt))
    c, o = go(**w); check("second run refused, out/ exists", c == 2 and "already exists" in o, o)

    def bad(name, edit, word):
        w, _ = world(name, 1, edit); c, o = go(**w); return c == 2 and word in o and "no result shown" in o and "SECRET" not in o and "recall" not in o and not w["out_dir"].exists()
    okrec = lambda r: next(x for x in r if x["status"] == "ok")
    def beyond(r, k, l, t):
        x = next(x for x in r if x["status"] == "ok" and '"L1": true' in x["reply"]); j = json.loads(x["reply"]); next(i for i in j["flaws"] if i["L1"])["problem_no"] = 99; x["reply"] = json.dumps(j)
    check("stops: judge names a problem that is not listed", bad("b1", beyond, "not listed"))
    check("stops: found counts differ from the opened results", bad("b2", lambda r, k, l, t: t[2].__setitem__(2, t[2][2] + 1), "found counts differ"))
    check("stops: problem count differs from its list", bad("b3", lambda r, k, l, t: l[0].update(n_problems=50), "differs from its list"))
    check("stops: a problem list missing", bad("b4", lambda r, k, l, t: l.pop(), "480 replies"))
    check("stops: a 19th unusable answer", bad("b5", lambda r, k, l, t: okrec(r).update(status="invalid_json"), "18 hand-marked"))
    check("stops: reply missing from the judge file", bad("b6", lambda r, k, l, t: r.remove(okrec(r)), "480 replies"))
    for part, n in (("sealed", "answers"), ("sealed", "codes"), ("opened", "listed"), ("opened", "totals")):
        w, _ = world("h" + n, 1); w[part][n] = (w[part][n][0], "0" * 64); c, o = go(**w); check(f"stops: hash differs ({n})", c == 2 and "hash differs" in o, o)
except Exception:
    traceback.print_exc(); RES.append(False)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print(f"{sum(RES)}/{len(RES)}"); sys.exit(0 if all(RES) else 1)
