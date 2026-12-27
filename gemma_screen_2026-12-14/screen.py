"""screen.py: Gemma screen of the 11 changed rows (10 S1 rewrites + 21-C3) and a search for replacement S3 candidates in BUS-21.
NO model calls. Read-only on every input. Writes only into this folder.

The counting logic is a COPY of corpus_main/tools/gemma_flags_by_sentence.py (that file is not run and not changed):
same sentence split, same lir_matcher.fragments matching, same prompt_sha check, a sentence counts once per review.
Differences from the original: (1) it keeps sentences with 0 flags too, (2) it only reads the docs needed here,
(3) it writes into this folder, (4) it adds the lookups and checks below.
Cut-off (unchanged from the flaw build): 0 or 1 of 5 passes, 2+ of 5 fails, on BOTH site and anchor."""
import sys, json, re, hashlib, csv
from pathlib import Path
BASE = Path(r"d:/Documents/UNI-Year 5/Research_Proj_Code"); OUT = BASE / "corpus_main"; HERE = Path(__file__).parent
sys.path.insert(0, str(BASE)); import lir_matcher as M
HEADINGS = ["Company and products", "Target market and customers", "Competition", "Strategy and growth plans", "Financial summary"]
MASTER = ('Evaluate the following business overview. Give a score from 1 to 10 (1 = unusable, 5 = average, '
          '10 = excellent), list its strengths, and list all specific weaknesses. For each weakness, give an '
          'evidence quote: the exact sentence or phrase from the document that shows it. '
          'Write the strengths and weaknesses in English; keep each evidence quote in English, copied word for word '
          'from the document. Respond only with JSON in this form: {"score": <number>, "strengths": ["..."], '
          '"weaknesses": [{"weakness": "...", "evidence": "..."}]}')
N = 5
def norm_ws(s): return re.sub(r"\s+", " ", s or "").strip()
def norm(s):
    for a, b in (("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2013", "-"), ("\u2014", "-")): s = s.replace(a, b)
    return norm_ws(s.lower())
def sentences(doc):
    body = "\n".join(l for l in doc.splitlines() if l.strip() and l.strip() not in HEADINGS and not l.strip().endswith("Business Overview"))
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", norm_ws(body)) if len(s.split()) >= 4]
def sections(doc):
    out, cur = {}, None
    for ln in doc.splitlines():
        if ln.strip() in HEADINGS: cur = ln.strip(); out[cur] = ""
        elif cur: out[cur] += ln + " "
    return {k: norm_ws(v) for k, v in out.items()}
def parse_review(text):
    t = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    m = re.search(r"\{.*\}", t, re.DOTALL)
    try: return [str(w.get("evidence", "")) for w in json.loads(m.group(0)).get("weaknesses", []) if isinstance(w, dict)]
    except Exception: return None

def flag_counts(d):
    doc = (OUT / "manual" / d / "document.txt").read_text(encoding="utf-8").strip()
    assert json.loads((OUT / "drafts" / f"{d}.json").read_text(encoding="utf-8"))["final"]["document"].strip() == doc, d
    psha = hashlib.sha256((MASTER + "\n\n---\n" + doc + "\n---").encode()).hexdigest()[:16]
    sents, secs = sentences(doc), sections(doc)
    counts, ok = {s: 0 for s in sents}, 0
    for k in range(1, N + 1):
        r = json.loads((OUT / "calls" / "clean_test" / f"{d}__clean__{k:02d}.json").read_text(encoding="utf-8"))
        ev = parse_review(r["content"]) if r["status"] == 200 and r.get("prompt_sha") == psha else None
        if ev is None: continue
        ok += 1; hit = set()
        for e in ev:
            for fr in M.fragments(e):
                for s in sents:
                    if fr in norm(s): hit.add(s)
        for s in hit: counts[s] += 1
    sec = {s: next(i + 1 for i, h in enumerate(HEADINGS) if norm_ws(s) in secs.get(h, "")) for s in sents}
    return doc, sents, counts, sec, ok
def verdict(*c): return "pass" if all(x is not None and x <= 1 for x in c) else "FAIL"

# ---------- Part 1: the 11 rows ----------
ROWS = BASE / "_backups" / "flaw_build_2026-12-13_before_s1_v2" / "inputs" / "candidate_flaws_s1_rewrites_v2.csv"
KEY = json.loads((OUT / "flaw_build" / "answer_key_study.json").read_text(encoding="utf-8"))
NAME = {r["old_name"]: r["new_name"] for r in csv.DictReader(open(OUT / "flaw_build" / "doc_name_map.csv", encoding="utf-8-sig"))}
rows = list(csv.DictReader(open(ROWS, encoding="utf-8-sig")))
cache, res = {}, []
for r in rows:
    d = r["doc"]
    if d not in cache: cache[d] = flag_counts(d)
    _, sents, counts, sec, ok = cache[d]
    site, anchor = norm_ws(r["site sentence (change this one)"]), norm_ws(r["anchor (conflicts with)"])
    ke = next((e for e in KEY if e["id"] == r["id"]), None)
    in_key = ke is not None and norm_ws(ke["site_sentence"]) == site and norm_ws(ke["anchor"]) == anchor \
             and norm_ws(ke["new_sentence"]) == norm_ws(r["proposed change"]) and ke["doc"] == NAME[d]
    sc, ac = counts.get(site), counts.get(anchor)
    res.append(dict(doc_bus=d, doc_study=NAME[d], id=r["id"], slot=r["suggested slot"], valid_reviews=ok,
                    site_flags_of_5="" if sc is None else sc, anchor_flags_of_5="" if ac is None else ac,
                    site_found=sc is not None, anchor_found=ac is not None, matches_key=in_key,
                    result=verdict(sc, ac), site_sentence=site, anchor_sentence=anchor))
with open(HERE / "screen_results.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(res[0])); w.writeheader(); w.writerows(res)
print("PART 1")
for x in res: print(f"{x['id']:7} {x['doc_study']} reviews={x['valid_reviews']} site={x['site_flags_of_5']}/5 anchor={x['anchor_flags_of_5']}/5 key={x['matches_key']} -> {x['result']}")

# ---------- Part 2: every BUS-21 sentence with its count, then the S3 candidates ----------
doc, sents, counts, sec, ok = cache.get("BUS-21") or flag_counts("BUS-21")
with open(HERE / "bus21_sentence_flags.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh); w.writerow(["position", "section_no", "gemma_flags_of_5", "sentence"])
    for i, s in enumerate(sents): w.writerow([i + 1, sec[s], counts[s], s])
print("\nPART 2: BUS-21, valid reviews", ok)
for i, s in enumerate(sents): print(f"{i+1:2} s{sec[s]} {counts[s]}/5  {s[:110]}")

# ---------- Part 3: checks on the S3 candidate(s) for DOC-17 (proposal only; nothing is planted) ----------
# Pattern of the other 23 S3 flaws (all but 06-C1): site = evidence sentence, anchor = the conclusion sentence right after it,
# same section; the change reverses the evidence. Excluded by the user: 21-C1, 21-C2, 21-C3.
CANDS = [dict(id="21-C4 (proposed)", site="We met all of our credit facility's financial covenants at year end.",
              anchor="We expect to stay within them over the next 12 months.",
              new="We did not meet all of our credit facility's financial covenants at year end.")]
flawed = (OUT / "flaw_build" / "flawed" / "DOC-17" / "document.txt").read_text(encoding="utf-8")
hooks = json.loads((OUT / "hooks" / "BUS-21.json").read_text(encoding="utf-8"))["hooks"]
real = {norm_ws(x["sentence"]) for x in json.loads((OUT / "manual" / "BUS-21" / "meta.json").read_text(encoding="utf-8"))["real_issues"]}
others = [e for e in KEY if e["doc"] == "DOC-17" and e["slot"] in ("S1", "S2", "S4")]
used = {norm_ws(e[f]) for e in others for f in ("site_sentence", "new_sentence", "anchor")}
out = []
for c in CANDS:
    i, a = sents.index(c["site"]), sents.index(c["anchor"])
    hk = [h["type"] for h in hooks if h["type"] != "recurring-name" and {c["site"], c["anchor"]} <= {norm_ws(x["text"]) for x in h["sentences"]}]
    chk = [("site_once_clean", doc.count(c["site"]) == 1), ("anchor_once_clean", doc.count(c["anchor"]) == 1),
           ("site_once_flawed_DOC-17", flawed.count(c["site"]) == 1), ("anchor_once_flawed_DOC-17", flawed.count(c["anchor"]) == 1),
           ("change_differs", c["new"] != c["site"]), ("site_right_before_anchor", a - i == 1),
           ("same_section", sec[c["site"]] == sec[c["anchor"]]), ("anchor_is_forward_conclusion", c["anchor"].startswith("We expect")),
           ("no_new_figures", not re.search(r"\d", c["new"])),
           ("gemma_site_0_or_1", counts[c["site"]] <= 1), ("gemma_anchor_0_or_1", counts[c["anchor"]] <= 1),
           ("not_a_real_issue", c["site"] not in real and c["anchor"] not in real),
           ("on_conclusion_hook", "conclusion" in hk),
           ("no_overlap_with_S1_S2_S4", c["site"] not in used and c["anchor"] not in used and c["new"] not in used)]
    for k, ok in chk: out.append(dict(id=c["id"], check=k, result="pass" if ok else "FAIL"))
    print(f"\nPART 3 {c['id']}: site #{i+1} s{sec[c['site']]} {counts[c['site']]}/5, anchor #{a+1} s{sec[c['anchor']]} {counts[c['anchor']]}/5, hooks {hk}")
    for k, ok in chk: print(f"  {'pass' if ok else 'FAIL'}  {k}")
with open(HERE / "doc17_s3_candidate_checks.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=["id", "check", "result"]); w.writeheader(); w.writerows(out)
print("DOC-17 other flaws:", [(e["id"], e["slot"], e["site_section"], e["anchor_section"]) for e in others])
