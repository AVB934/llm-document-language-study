"""Test parse_reply_2026-12-16.py (dated copy) against the frozen parse_reply.py on all 360 pilot 5 replies.
Reads the read-only snapshot pilot5_results_2026-12-16/calls.jsonl. Prints counts and call ids only, never reply text.
No network, no model calls."""
import importlib.util, json, re, statistics as st, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"d:\Documents\UNI-Year 5\Research_Proj_Code")
sys.dont_write_bytecode = True

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

old = load("frozen", ROOT / "pilot5_english_free" / "parse_reply.py")
new = load("fix", ROOT / "parser_fix_2026-12-16" / "parse_reply_2026-12-16.py")
FLAWED = ROOT / "corpus_main" / "flaw_build" / "flawed"
recs = [json.loads(l) for l in open(ROOT / "pilot5_results_2026-12-16" / "calls.jsonl", encoding="utf-8")]
short = lambda m: m.split("/")[-1].replace(":free", "")
fails = []

# ---------------------------------------------------------------- step 3: re-parse + regression
print("== step 3: parsed OK per model (frozen -> new copy)")
po, pn, cnt = Counter(), Counter(), Counter()
still_bad, diffs, prob_diffs, differs = [], [], [], []
newly = defaultdict(list)
P = {}
for r in recs:
    m = short(r["model_requested"]); cnt[m] += 1
    a, b = old.parse(r["reply"]), new.parse(r["reply"])
    P[r["key"]] = (r, b)
    po[m] += a["status"] == "ok"; pn[m] += b["status"] == "ok"
    if b["status"] != "ok": still_bad.append(r["key"])
    if a["status"] != "ok" and b["status"] == "ok": newly[m].append(r["key"])
    if b["total_differs"]: differs.append((r["key"], b["total"], b["stated_total"]))
    if a["problems"] != b["problems"]: prob_diffs.append(r["key"])
    if a["status"] == "ok":
        keys = ["status", "total", "scores", "problems", "n_problems", "names_used", "issues", "notes"]
        d = [k for k in keys if a[k] != b[k]]
        if b["stated_total"] != a["total"]: d.append("stated_total")
        if d: diffs.append((r["key"], d))
for m in cnt:
    print(f"   {m:28} {po[m]:3}/{cnt[m]} -> {pn[m]:3}/{cnt[m]}  ({100*pn[m]/cnt[m]:.1f}%)")
print(f"   {'ALL':28} {sum(po.values()):3}/360 -> {sum(pn.values()):3}/360")
print("\n== regression on the", sum(po.values()), "replies the frozen parser already accepted")
print("   compared: status, total, stated total, 5 scores, problems list, n_problems, names_used, issues, notes")
print("   differences:", len(diffs), *[f"\n     {k}: {d}" for k, d in diffs])
print("   problem lists differ (all 360, frozen vs new):", len(prob_diffs), prob_diffs or "")
if diffs or prob_diffs: fails.append("regression difference")
print("\n== still not parsed by the new copy:", len(still_bad), still_bad or "")
print("== stated total differs from the sum of the 5 scores:", len(differs))
for k, t, s in differs: print(f"     {k}: sum {t}, stated {s}")
nb = sum(any("square brackets" in n for n in P[k][1]["notes"]) for k in P)
print("== replies with bracketed scores (new note):", nb, Counter(short(P[k][0]["model_requested"]) for k in P if any("square brackets" in n for n in P[k][1]["notes"])))

g = [b["total"] for k, (r, b) in P.items() if short(r["model_requested"]).startswith("gemini") and b["status"] == "ok"]
print(f"== Gemini scores with the new copy (n={len(g)}): min {min(g)} | median {st.median(g):g} | max {max(g)} | mean {st.mean(g):.2f} | 18+: {sum(t >= 18 for t in g)}")

# ---------------------------------------------------------------- step 4: near-exact copies
SPLIT = re.compile(r'(?<=[.!?])["”)]?\s+')
def sentences(t):
    out = set()
    for line in t.split("\n"):
        line = line.strip()
        if not line: continue
        out.add(line); pos = 0
        for mm in SPLIT.finditer(line):
            out.add(line[pos:mm.end()].strip()); pos = mm.end()
        out.add(line[pos:].strip())
    return out
docs = {}
def doc(d):
    if d not in docs:
        t = (FLAWED / d / "document.txt").read_bytes().decode("utf-8").replace("\r\n", "\n")
        docs[d] = (t, sentences(t))
    return docs[d]

def strict_cuts(item):                                   # the line rule used on 2026-12-16 step 2
    quoted = item[:1] in '"“'
    body = item[1:] if quoted else item
    cuts = [x.start() for x in re.finditer(re.escape('" - ' if quoted else " - "), body)]
    if quoted: cuts += [x.start() for x in re.finditer(re.escape("” - "), body)]
    return [body[:c].strip() for c in sorted(cuts)]

SEP_KINDS = [("spaced en dash ' – '", r"\s–\s"), ("spaced em dash ' — '", r"\s—\s"), ("em dash no spaces '—'", r"—"),
             ("colon ':'", r":\s"), ("spaced hyphen after other punctuation", r"\s-\s"), ("double hyphen '--'", r"\s?--\s?")]
def loose(item):
    """For items the line rule could not cut: which separator follows the closing quote, and the copied part."""
    q = item[:1]
    if q in '"“':
        close = '”' if q == "“" else '"'
        for i in [x.start() for x in re.finditer(re.escape(close), item[1:])]:
            rest = item[1 + i + 1:]
            for name, pat in SEP_KINDS:
                if re.match(r"[.,;]?" + pat, rest):
                    return name, item[1:1 + i].strip()
        return ("quoted, nothing after closing quote" if item.rstrip().endswith(close) else "quoted, other separator"), None
    for name, pat in SEP_KINDS:
        mm = re.search(pat, item)
        if mm: return name, item[:mm.start()].strip()
    return "unquoted, no separator", None

def norm(s):
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().rstrip(".").strip().lower()

def classify(text, sents, c):
    if any(x in sents for x in c): return "exact"
    if any(x and any(x in s for s in sents) for x in c): return "a) partial, inside one sentence"
    if any(x and x in text for x in c): return "a2) verbatim but spans 2+ sentences"
    nt = norm(text)
    if any(x and norm(x) in nt for x in c): return "b1) not found; found after normalising quotes/dashes/spaces/case/end stop"
    return "b2) not found, even after normalising"

joined_lines = 0
print("\n== step 4: copied sentences that were not exact (new copy's problem lists)")
for m in ["gemini-3.5-flash-lite", "nemotron-3-ultra-550b-a55b", "muse-ember-1.1"]:
    cat, ids, sepk, loose_res, cont = Counter(), defaultdict(Counter), Counter(), Counter(), Counter()
    total_items = 0
    for k, (r, b) in P.items():
        if short(r["model_requested"]) != m: continue
        text, sents = doc(r["doc"])
        lines = {old._clean(l)[0] for l in r["reply"].replace("\r\n", "\n").split("\n")}
        for item in b["problems"]:
            total_items += 1
            c = strict_cuts(item)
            if c:
                k2 = classify(text, sents, c)
                if k2 == "exact": continue
            else:
                k2 = "c) not split by the line rule"
                name, part = loose(item)
                sepk[name] += 1
                loose_res[classify(text, sents, [part]) if part else "no copied part found"] += 1
                # did the frozen parser keep the item whole (one numbered line), or join continuation lines?
                whole = any(re.match(r"^(?:[-*]\s*)?[0-9]+[.)]\s+" + re.escape(item) + r"$", l) for l in lines)
                cont["one numbered line, kept whole" if whole else "joined from 2+ lines"] += 1
            cat[k2] += 1; ids[k2][k] += 1
    n = sum(cat.values())
    print(f"\n-- {m}: {n} not exact of {total_items} items")
    for k2 in sorted(cat):
        print(f"   {k2}: {cat[k2]}")
        print("      ids:", ", ".join(f"{k.split('|')[0]}|{k.split('|')[2]}" + (f" x{v}" if v > 1 else "") for k, v in sorted(ids[k2].items())))
    if sepk:
        print("   (c) separator actually used:", dict(sepk))
        print("   (c) frozen parser item split:", dict(cont))
        print("   (c) result if cut at that separator:", dict(loose_res))

print("\nFAILS:" if fails else "\nno check failures", *fails)
