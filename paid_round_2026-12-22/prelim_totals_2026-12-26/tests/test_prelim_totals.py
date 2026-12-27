"""Offline tests for prelim_totals.py on made-up data only, in tests/_tmp/ (removed at the end). Network blocked. The real files are only
hashed; the real judge answers are never read as data. Run from prelim_totals_2026-12-26/: python -I -X utf8 tests/test_prelim_totals.py"""
import sys
sys.dont_write_bytecode = True
import contextlib, hashlib, importlib.util, io, json, random, re, shutil, socket, traceback
from pathlib import Path
HC = Path(__file__).resolve().parent.parent; TMP = HC / "tests" / "_tmp"
def _no(*a, **k): raise RuntimeError("network blocked in tests")
socket.socket = _no
sha = lambda b: hashlib.sha256(b).hexdigest()
RES = []
def check(n, c, d=""):
    RES.append(bool(c)); print(f"[{'PASS' if c else 'FAIL'}] {n}" + (f"  ({str(d)[:600]})" if not c and d != "" else ""))
files = lambda: sorted((str(p), sha(p.read_bytes())) for p in HC.rglob("*") if p.is_file() and "_tmp" not in p.parts and "test_output" not in p.name)
BEFORE = files()
shutil.rmtree(TMP, ignore_errors=True)
DOCS = [f"DOC-{i:02d}" for i in range(1, 25)]

def fake(name, edit=None):
    """480 made-up answers; returns inputs and the expected counts, worked out here while the data is made."""
    d = TMP / name; d.mkdir(parents=True); rng = random.Random(name)
    p_model = dict(zip([m for m, _ in P.MODELS], (.9, .3, .5, .7)))
    order = {doc: rng.sample(P.SLOTS, 4) for doc in DOCS}             # slot order differs per document, so a wrong mapping shows
    reps = [(m, doc) for m in p_model for doc in DOCS for _ in range(5)]
    codes = rng.sample([f"P-{a}{b}{c}{e}" for a in "ABCDEFGHJK" for b in "MNPQRSTU" for c in "23456789" for e in "XYZ"], 480)
    bad = set(rng.sample(range(480), 18)); exp = {"f": {}, "j": {}, "lost": {}}; ans = []
    add = lambda t, k, v: exp[t].__setitem__(k, exp[t].get(k, 0) + v)
    for i, (m, doc) in enumerate(reps):
        fl = []
        for lab, s in zip(P.LABELS, order[doc]):
            lv = 0 if rng.random() > p_model[m] * (1 if s != "S3" else .4) else rng.choice((1, 2, 3))
            fl.append(dict(id=lab, L1=lv >= 1, L2=lv >= 2, L3=lv >= 3, problem_no=int(lv > 0)))
            if i not in bad:
                for k in (m, s, "all"): add("j", k, 1); add("f", k, int(lv >= 2))
        if i in bad: add("lost", m, 1)
        rng.shuffle(fl)
        ans.append(dict(code=codes[i], status="invalid_json" if i in bad else "ok", model_returned="zai-glm-5-3-flash", reply=json.dumps({"flaws": fl}), raw_response="SECRET-TEXT"))
    key = [dict(code=c, model=m, doc=doc) for c, (m, doc) in zip(codes, reps)]
    fls = [dict(doc=doc, id=f"{doc[-2:]}-X{k}", slot=s, new_sentence="SECRET-SENTENCE") for doc in DOCS for k, s in enumerate(order[doc])]
    rng.shuffle(ans)
    if edit: edit(ans, key, fls)
    inp = {}
    for n, b in (("answers", "".join(json.dumps(x) + "\n" for x in ans)), ("codes", "code,call_id,model,doc,replica,attempt,raw_file\n" + "".join(f"{k['code']},x,{k['model']},{k['doc']},1,1,raw/x\n" for k in key)), ("flaws", json.dumps(fls))):
        (d / n).write_bytes(b.encode()); inp[n] = (d / n, sha(b.encode()))
    return inp, exp, codes

def go(inp, argv=("--unseal", "UNSEAL")):
    s = io.StringIO()
    with contextlib.redirect_stdout(s), contextlib.redirect_stderr(s):
        try: c = P.run(list(argv), inp)
        except SystemExit as e: c = e.code
    return c, s.getvalue()

LEAK = re.compile(r"P-[A-Z0-9]{4}|DOC-|\d\d-[A-Z]+\d|SECRET|F[1-4]\b")
try:
    sp = importlib.util.spec_from_file_location("pt", HC / "prelim_totals.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    check("real inputs have the pinned hashes (hashed only)", all(sha(p.read_bytes()) == h for p, h in P.REAL_INPUTS.values()))
    for name in ("one", "two", "three"):
        inp, e, codes = fake(name); c, o = go(inp)
        rows = {m.group(1).strip(): (int(m.group(2)), int(m.group(3)), float(m.group(4))) for m in re.finditer(r"^(S\d|All)\s+(\d+) of (\d+)\s+([\d.]+)%$", o, re.M)}
        want = {n: (e["f"].get(k, 0), e["j"][k], round(100 * e["f"].get(k, 0) / e["j"][k], 1)) for k, n in [(s, s) for s in P.SLOTS] + [("all", "All")]}
        check(f"{name}: every type total and the overall total equal the counts kept while making the data", c == 0 and rows == want, (rows, want))
        lines = o.splitlines(); mine = [x for x in lines if any(x.startswith(n) for _, n in P.MODELS)]
        pct = {n: int(100 * e["f"].get(m, 0) / e["j"][m] + .5) for m, n in P.MODELS}
        check(f"{name}: each model line is only the name and the right whole-number percentage", mine == [f"{n:<24}{pct[n]:>3}%" for _, n in P.MODELS], mine)
        rest = [x for x in lines if x not in mine]
        check(f"{name}: no model name on any other line; left-out replies only as '18 of 480'", not any(n in x for x in rest for m, n2 in P.MODELS for n in (m, n2)) and [x for x in lines if "left out:" in x] == ["Replies left out: 18 of 480"], rest)
        check(f"{name}: no code, document, flaw or text on the screen", not LEAK.search(o) and not any(x in o for x in codes), o)
        check(f"{name}: exactly 9 result lines (4 models, 4 types, all)", len(rows) == 5 and len(mine) == 4 and o.count("%") == 9)
    fk, jk = {m: 0 for m, _ in P.MODELS}, {m: 200 for m, _ in P.MODELS}
    fk[P.MODELS[0][0]], fk[P.MODELS[1][0]], fk[P.MODELS[2][0]], fk[P.MODELS[3][0]] = 0, 200, 101, 100      # 0, 100, 50.5 and 50 percent
    t = P.show({**fk, **{s: 1 for s in P.SLOTS}, "all": 4}, {**jk, **{s: 2 for s in P.SLOTS}, "all": 8}, {"x": 18})
    check("rounding: 0, 100, 50.5 -> 51, 50", [int(re.search(r"(\d+)%", x).group(1)) for x in t.splitlines() if any(x.startswith(n) for _, n in P.MODELS)] == [0, 100, 51, 50], t)
    check("no file written next to the data", sorted(p.name for p in (TMP / "one").iterdir()) == ["answers", "codes", "flaws"])
    gone = {k: (TMP / "missing" / k, "0") for k in ("answers", "codes", "flaws")}
    for a in ((), ("--unseal", "yes"), ("--unseal", "unseal")):
        c, o = go(gone, a); check(f"sealed with {a}: refused before any file is opened", c == 2 and "SEALED: nothing opened" in o, o)
    c, o = go(gone); check("missing file: stopped, no totals", c == 2 and "%" not in o, o)
    def stops(name, edit, expect):
        inp, _, codes = fake(name, edit); c, o = go(inp)
        check(f"{name}: stopped, no totals, nothing leaked", c == 2 and expect in o and "%" not in o and not LEAK.search(o) and not any(x in o for x in codes), o)
    first = lambda a: next(x for x in a if x["status"] == "ok")
    stops("other_judge", lambda a, k, f: a[0].update(model_returned="glm-other"), "another judge")
    stops("reply_twice", lambda a, k, f: a.append(a[0]), "exactly once")
    stops("reply_missing", lambda a, k, f: a.pop(), "exactly once")
    stops("too_many_unusable", lambda a, k, f: first(a).update(status="invalid_json"), "not 18")
    stops("odd_status", lambda a, k, f: first(a).update(status="failed"), "unexpected status")
    stops("broken_answer", lambda a, k, f: first(a).update(reply="SECRET-TEXT {"), "unexpected JSONDecodeError")
    stops("wrong_labels", lambda a, k, f: first(a).update(reply=first(a)["reply"].replace("F4", "F3")), "right form")
    stops("levels_contradict", lambda a, k, f: first(a).update(reply=json.dumps({"flaws": [dict(id=x, L1=False, L2=True, L3=False, problem_no=1) for x in P.LABELS]})), "contradict")
    stops("model_count_wrong", lambda a, k, f: k[0].update(model=P.MODELS[3][0]), "120 different")
    stops("flaw_list_wrong", lambda a, k, f: f[0].update(slot=f[1]["slot"]), "24 documents")
    for n in ("answers", "codes", "flaws"):
        inp, _, _ = fake("pin_" + n); inp[n] = (inp[n][0], "0" * 64); c, o = go(inp); check(f"changed {n} file: stopped", c == 2 and "hash differs" in o and "%" not in o, o)
except (Exception, SystemExit):
    traceback.print_exc(file=sys.stdout); check("no crash", False)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
check("no other file written or changed, temp folder removed", files() == BEFORE and not TMP.exists())
print(f"\n{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
