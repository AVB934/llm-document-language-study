"""report.py BUS-19 ...: hook validity after audit, Gemma flags, word counts; plus total-word range across all manual docs."""
# Record only: do not re-run. The paths are those of the original project folder, not this copy.
import sys, json, re
from pathlib import Path
import pandas as pd
OUT = Path(r"d:/Documents/UNI-Year 5/Research_Proj_Code/corpus_main")
HEAD = ["Company and products", "Target market and customers", "Competition", "Strategy and growth plans", "Financial summary"]
# Count the words in each of the five sections of one document.
def secs(doc):
    out, cur = {}, None
    for ln in doc.splitlines():
        if ln.strip() in HEAD: cur = ln.strip(); out[cur] = ""
        elif cur: out[cur] += ln + " "
    return {k: len(v.split()) for k, v in out.items()}
# Table 1: words per document and section, for all documents. Sections under 120 words are listed under 'short'.
rows = []
for p in sorted((OUT / "manual").glob("BUS-*/document.txt")):
    d = p.parent.name; t = p.read_text(encoding="utf-8").strip(); s = secs(t)
    rows.append(dict(doc=d, total=len(t.split()), **{f"S{i+1}": s.get(h) for i, h in enumerate(HEAD)},
                     short=",".join(f"S{i+1}" for i, h in enumerate(HEAD) if s.get(h, 0) < 120)))
W = pd.DataFrame(rows)
print(W.to_string(index=False)); print(f"\nrange BUS-05..{W.doc.iloc[-1]}: {W.total.min()}-{W.total.max()} words (max/min-1 = {W.total.max()/W.total.min()-1:.1%})")
# Part 2: details for each document named on the command line.
ca = pd.read_csv(OUT / "clean_audit.csv")
for d in sys.argv[1:]:
    h = json.loads((OUT / "hooks" / f"{d}.json").read_text(encoding="utf-8"))
    print(f"\n===== {d} | below minimum after audit: {h['below_minimum_after_audit'] or 'none'} | problems: {h['problems'] or 'none'}")
    # Each hook (a place where a flaw could be planted): its sections, and whether it is still valid after the audit.
    for r in h["hooks"]:
        nos = [x.get("section_no") for x in r["sentences"]] if r["type"] != "recurring-name" else [x["section"][:6] for x in r["sentences"]]
        print(f"  {r['type']:20s} secs={nos} gap={r.get('gap','')} valid_after_audit={r['valid_after_audit']} {'FLAGGED: ' + str([f[:70] for f in r['flagged_sentences']]) if r['flagged_sentences'] else ''}")
    # Sentences that Gemma flagged in at least 2 of 5 reviews of the clean text.
    g = ca[(ca.doc_id == d) & ca.source.str.contains("Gemma")]
    print(f"  Gemma 2+/5 flags ({len(g)}):")
    for _, x in g.iterrows(): print(f"    [{x.section[:10]}] {x.description[13:30]} | {x.sentence[:110]} | src={x.source}")
