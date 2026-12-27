"""Offline tests for results_round.py. Judge answers and study model list are MADE UP; the real ones are only hashed. The user's locked
sheets and the flaw list are real. Network blocked. Works in tests/_tmp/ (made and removed here).
Run from results_2026-12-26/: python -I -X utf8 tests/test_results_round.py"""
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
    RES.append(bool(c)); print(f"[{'PASS' if c else 'FAIL'}] {n}" + (f"  ({str(d)[:500]})" if not c and d != "" else ""))
sp = importlib.util.spec_from_file_location("rr", HC / "results_round.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir()
OPENED = []; _rb = Path.read_bytes
def spy(self): OPENED.append(str(self)); return _rb(self)
Path.read_bytes = spy
def go(argv=("--unseal", "UNSEAL"), **kw):
    s = io.StringIO()
    with contextlib.redirect_stdout(s), contextlib.redirect_stderr(s):
        try: c = P.run(list(argv), **kw)
        except SystemExit as e: c = e.code
    return c, s.getvalue()

FL = json.loads(_rb(P.MARK_INPUTS["flaws"][0])); BYDOC = {}
for f in FL: BYDOC.setdefault(f["doc"], []).append(f)
PICK = {r["code"]: r["doc"] for r in csv.DictReader(io.StringIO(_rb(P.MARK_INPUTS["pick18"][0]).decode()))}
import zipfile
def sheet_marks(name):                                   # own small reader, not the script's
    z = zipfile.ZipFile(P.MARK_INPUTS[name][0]); s = z.read("xl/worksheets/sheet1.xml").decode()
    ss = [re.sub("<[^>]+>", "", x) for x in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)]; out = {}
    for row in re.findall(r"<row .*?</row>", s, re.S):
        g = lambda c, t="": re.search(rf'<c r="{c}\d+"[^>]*{t}[^>]*><v>(\d+)</v>', row)
        a, b, m = g("A", 't="s"'), g("B", 't="s"'), g("F")
        if a and b and m and re.fullmatch(r"P-\w{4}", ss[int(a[1])]): out[(ss[int(a[1])], ss[int(b[1])])] = int(m[1])
    return out
M18, M24 = sheet_marks("sheet18"), sheet_marks("sheet24")
HAND = {(c, f["id"]): (M24 if c == "P-ZDVF" else M18)[(c, f["id"])] for c, d in PICK.items() for f in BYDOC[d]}
NAMES = list(P.MODELS)

def world(name, seed, edit=None, spread=True):
    """Made-up judge answers and model list, with the expected counts worked out here."""
    rng = random.Random(seed); recs, key, truth = [], [], []; left = dict(PICK); n = 0
    # each flaw gets its own chance of being found, from 0 to 1, so the swap list and the 30% / 80% edges are used
    chance = {f["id"]: (i / 95 if spread else .5) for i, f in enumerate(rng.sample(FL, 96))}
    for d in BYDOC:
        cells = [(m, k) for m in NAMES for k in range(5)]; special = dict(zip(rng.sample(cells, 20), [c for c in left if left[c] == d]))
        for m, k in cells:
            c = special.get((m, k)); hand = c is not None
            if not hand: c = f"Q-{n:04d}"; n += 1
            key.append((c, m, d)); items = []
            for lab, f in zip(("F1", "F2", "F3", "F4"), BYDOC[d]):
                lv = HAND[(c, f["id"])] if hand else (rng.choice((2, 3)) if rng.random() < chance[f["id"]] else rng.choice((0, 1)))
                items.append(dict(id=lab, L1=lv >= 1, L2=lv >= 2, L3=lv >= 3, problem_no=int(lv > 0))); truth.append((m, f["id"], f["slot"], lv >= 2, hand))
            rng.shuffle(items)
            recs.append(dict(code=c, status="invalid_json" if hand else "ok", model_returned=P.JUDGE, reply="SECRET" if hand else json.dumps({"flaws": items})))
    if edit: edit(recs, key)
    rng.shuffle(recs); rng.shuffle(key)
    fs = {"answers": "".join(json.dumps(r) + "\n" for r in recs), "codes": "code,call_id,model,doc,replica,attempt,raw_file\n" + "".join(f"{c},x,{m},{d},1,1,SECRET\n" for c, m, d in key)}
    sealed = {}
    for k, t in fs.items():
        p = TMP / f"{name}_{k}"; p.write_bytes(t.encode()); sealed[k] = (p, sha(t.encode()))
    return dict(sealed=sealed, prelim={}, out_dir=TMP / f"out_{name}"), truth

try:
    check("real judge file and model list have the pinned hashes (hashed only)", all(sha(_rb(p)) == h for p, h in P.SEALED_INPUTS.values()))
    check("flaw order is the one the judge saw", {d: [f["id"] for f in v] for d, v in BYDOC.items()} == (lambda o: [o.setdefault(r["doc"], []).append(r["flaw_id"]) for r in map(json.loads, (P.ROOT / "judge_2026-12-16" / "judge_inputs_2026-12-16.jsonl").read_text("utf-8").splitlines())] and o)({}))
    _, hand, _ = P.prepare(P.MARK_INPUTS)
    check("hand marks: 17 replies from the 18 sheet, P-ZDVF from the 24 sheet (09-D2 = 3, not 0)", {(c, i): m for c, v in hand.items() for i, m in v.items()} == HAND and hand["P-ZDVF"]["09-D2"] == 3 and M18[("P-ZDVF", "09-D2")] == 0)
    OPENED.clear(); c, o = go((), out_dir=TMP / "o0")
    check("without --unseal: SEALED, judge file and model list not opened, nothing written", c == 0 and "SEALED" in o and not any("calls.jsonl" in x or "code_key" in x for x in OPENED) and not (TMP / "o0").exists(), o)
    OPENED.clear(); c, o = go(("--unseal", "yes")); check("wrong unseal word: refused, nothing opened", c == 2 and not OPENED, o)
    seen_counts = set()
    for seed in (1, 2, 3, 4):
        w, T = world(f"w{seed}", seed); c, o = go(**w)
        n = lambda keep: (sum(t[3] for t in T if keep(t)), sum(1 for t in T if keep(t)))
        f = lambda x: f"{x[0]} of {x[1]} {100 * x[0] / x[1]:.1f}%"
        flat = [" ".join(x.split()) for x in o.splitlines()]
        def both(label, keep): return f"{label} {f(n(keep))} {f(n(lambda t: keep(t) and not t[4]))}" in flat
        check(f"seed {seed}: study models, with and without the 18", c == 0 and all(both(P.MODELS[m], lambda t: t[0] == m) for m in NAMES) and both("All", lambda t: True), o)
        check(f"seed {seed}: flaw types, with and without the 18", all(both(s, lambda t: t[2] == s) for s in P.SLOTS), o)
        check(f"seed {seed}: study model for each flaw type", all(both(f"{P.MODELS[m]} {s}", lambda t: t[0] == m and t[2] == s) for m in NAMES for s in P.SLOTS), o)
        k15 = {x["id"]: n(lambda t: t[1] == x["id"] and "lite" not in t[0])[0] for x in FL}; k5 = {x["id"]: n(lambda t: t[1] == x["id"] and "lite" in t[0])[0] for x in FL}
        seen_counts |= set(k15.values())
        want = {f"{x['doc']} {x['id']} {x['slot']} {k15[x['id']]} {100 * k15[x['id']] / 15:.0f}% {k5[x['id']]}" for x in FL}
        got = [x for x in flat if re.fullmatch(r"DOC-\d\d \S+ S\d \d+ \d+% \d", x)]
        check(f"seed {seed}: 96 flaws, out of 15 and Flash-Lite", set(got) == want and len(got) == 96, o)
        sw = re.findall(r"^  DOC-\d\d  (\S+) +S\d  (\d+) of 15   Flash-Lite (\d) of 5$", o, re.M)
        check(f"seed {seed}: swap list", sorted(sw) == sorted((i, str(v), str(k5[i])) for i, v in k15.items() if v in (0, 1, 14, 15)), sw)
        lo, hi = sum(v / 15 < .30 for v in k15.values()), sum(v in (13, 14, 15) for v in k15.values())
        check(f"seed {seed}: below 30% / above 80%", f"Below 30% (0 to 4 of 15): {lo}" in flat and f"Above 80% (13 to 15 of 15): {hi}" in flat and f"From 30% to 80%: {96 - lo - hi}" in flat, o)
        files = {p.name: p.read_text("utf-8") for p in w["out_dir"].iterdir()}
        pf = list(csv.DictReader(io.StringIO(files["per_flaw.csv"]))); tc = list(csv.DictReader(io.StringIO(files["totals.csv"])))
        check(f"seed {seed}: csv files agree", len(pf) == 96 and all(int(r["found_of_15"]) == k15[r["flaw_id"]] and int(r["flash_lite_of_5"]) == k5[r["flaw_id"]] and bool(r["swap_list"]) == (k15[r["flaw_id"]] in (0, 1, 14, 15)) for r in pf)
              and len(tc) == 25 and all((int(r["found_with_18"]), int(r["judged_with_18"])) == n(lambda t: r["study_model"] in ("all", t[0]) and r["flaw_type"] in ("all", t[2])) for r in tc))
        check(f"seed {seed}: no blind code or secret on screen or in files", not re.search(r"SECRET|Q-\d{4}|P-(?!ZDVF)[A-Z0-9]{4}\b", o + "".join(files.values())))
    check("made-up data reached the edges 0, 1, 2, 4, 5, 12, 13, 14, 15", {0, 1, 2, 4, 5, 12, 13, 14, 15} <= seen_counts, sorted(seen_counts))
    c, o = go(**w); check("second run refused, out/ exists", c == 2 and "already exists" in o, o)

    w, T = world("p1", 1); nh = [t for t in T if not t[4]]; cnt = lambda keep: (sum(t[3] for t in nh if keep(t)), sum(1 for t in nh if keep(t)))
    good = {s: cnt(lambda t: t[2] == s) for s in P.SLOTS} | {"all": cnt(lambda t: True)} | {m: int(100 * cnt(lambda t: t[0] == m)[0] / cnt(lambda t: t[0] == m)[1] + .5) for m in NAMES}
    c, o = go(**{**w, "prelim": good}); check("preliminary totals equal: runs", c == 0, o)
    for k in ("S3", "mistral-5-nano"):
        w, _ = world("p" + k[:2], 1); v = good[k]
        c, o = go(**{**w, "prelim": {**good, k: (v[0] + 1, v[1]) if k == "S3" else v + 1}}); check(f"preliminary totals differ ({k}): stops, nothing shown or written", c == 2 and "preliminary" in o and "of 15" not in o and not w["out_dir"].exists(), o)
    def bad(name, edit):
        w, _ = world(name, 1, edit); c, o = go(**w); return c == 2 and "no result shown" in o and "SECRET" not in o and not w["out_dir"].exists()
    ok = lambda recs: next(r for r in recs if r["status"] == "ok"); un = lambda recs: next(r for r in recs if r["status"] != "ok")
    check("stops: reply missing", bad("b1", lambda r, k: r.pop()))
    check("stops: reply twice", bad("b2", lambda r, k: r.append(dict(r[0]))))
    check("stops: a 19th unusable answer", bad("b3", lambda r, k: ok(r).update(status="invalid_json")))
    check("stops: a hand-marked reply marked usable", bad("b4", lambda r, k: un(r).update(status="ok")))
    check("stops: other judge", bad("b5", lambda r, k: ok(r).update(model_returned="x")))
    check("stops: broken answer", bad("b6", lambda r, k: ok(r).update(reply="{SECRET")))
    check("stops: model list not 5 per model and document", bad("b7", lambda r, k: k.__setitem__(0, (k[0][0], NAMES[1], k[0][2]))))
    w, _ = world("h", 1); w["sealed"]["codes"] = (w["sealed"]["codes"][0], "0" * 64); c, o = go(**w); check("stops: hash differs", c == 2 and "hash differs" in o, o)
    c, o = go((), marks={**P.MARK_INPUTS, "sheet18": (P.ROUND / "handcheck_locked_2026-12-26" / "handmark_unusable_18_easy_layout_LOCKED_2026-12-26.xlsx", "67c2448292488e190c472ccdebc0537eb270909704883559a97d59c8fea48675")}, out_dir=TMP / "o9")
    check("stops: unfinished 18 sheet", c == 2 and "not complete" in o, o)
except Exception:
    traceback.print_exc(); RES.append(False)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print(f"{sum(RES)}/{len(RES)}"); sys.exit(0 if all(RES) else 1)
