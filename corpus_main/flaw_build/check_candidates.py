"""check_candidates.py: read-only checks on the candidate flaw files (Job 1). Writes flaw_build/check_candidates_report.csv.
Fixes nothing. Reads corpus_main/manual/<doc>/document.txt only."""
# Record only. In this copy the third file in FILES (batch1 ... v4) is missing: it was retired and replaced by v5.
import csv, re, sys, collections
from pathlib import Path
B = Path(__file__).resolve().parent.parent
FILES = [B/"tools"/"candidate_flaws_batch2_BUS-11_to_BUS-16_v1.csv",
         B/"tools"/"candidate_flaws_batch1_S4_additions_v1.csv",
         B/"tools"/"candidate_flaws_batch1_BUS-05_to_BUS-10_v4.csv"]
ALT = {}  # v3 retired; v4 is read from tools/
# Direction words: +1 = up, -1 = down. NUM finds a number, with or without a dollar sign.
DIR = {"rose": +1, "rise": +1, "increased": +1, "grew": +1, "fell": -1, "fall": -1, "declined": -1, "decreased": -1}
NUM = r"\$?([\d,]+(?:\.\d+)?)"
# col: get a column by the start of its name. strip_prefix: remove a leading 'S1:' or similar.
def col(r, start): return next(v for k, v in r.items() if k.startswith(start))
def strip_prefix(a): return re.sub(r"^S\d(?:\s*\([^)]*\))?:\s*", "", a.strip())
# Step 1: read all candidate flaws into one list.
rows, out = [], []
for f in FILES:
    p = f if f.exists() else ALT.get(f.name)
    if p is None or not p.exists(): print("MISSING FILE", f.name); continue
    if p != f: print("NOTE: read", f.name, "from", p.relative_to(B))
    for r in csv.DictReader(open(p, encoding="utf-8-sig")):
        rows.append(dict(file=f.name, doc=r["doc"], id=r["id"], type=r["type"], site=col(r, "site sentence"),
                         change=col(r, "proposed change"), anchor=col(r, "anchor"), slot=col(r, "suggested slot")))
# Step 2: check each candidate against the clean document.
docs = {}
for r in rows:
    if r["doc"] not in docs: docs[r["doc"]] = (B/"manual"/r["doc"]/"document.txt").read_text(encoding="utf-8")
    t = docs[r["doc"]]; res = []
    # The sentence to change must be in the document exactly once.
    n = t.count(r["site"]); res.append(("site_once", n == 1, f"found {n}x"))
    # The anchor (the sentence it will clash with) must also be there exactly once.
    a = r["anchor"].strip()
    if a.lower().startswith("same sentence"):
        res.append(("anchor_once", None, "anchor is the site sentence itself ('same sentence')"))
    else:
        n1 = t.count(a); a2 = strip_prefix(a); n2 = t.count(a2)
        if n1 == 1: res.append(("anchor_once", True, "found 1x as written"))
        elif n2 == 1: res.append(("anchor_once", True, "found 1x after removing the 'Sx:' prefix"))
        else:
            para = ("..." in a2 or ";" in a2 or "(" in a2 or not a2.endswith("."))
            res.append(("anchor_once", False, f"found {max(n1, n2)}x" + (" (anchor is a paraphrase/summary, not a verbatim sentence)" if para else "")))
    # The proposed sentence must differ from the original.
    res.append(("change_differs", r["change"].strip() != r["site"].strip(), ""))
    # direction-word rows: recompute from 'to X from Y' in the site sentence
    m = re.search(r"\b(rose|fell|increased|decreased|declined|grew)\b(?:\s+(?:by\s+)?(\$?[\d.,]+%?(?:\s(?:million|billion))?))?[^.]*?\bto\s+" + NUM + r"[^.]*?\bfrom\s+" + NUM, r["site"])
    if "direction word" in r["type"] or m:
        if not m: res.append(("direction_ok", False, "could not find 'rose/fell ... to X from Y' in site sentence"))
        else:
            w, pct, x, y = m.group(1), m.group(2), float(m.group(3).replace(",", "")), float(m.group(4).replace(",", ""))
            real = +1 if x > y else -1 if x < y else 0
            detail = f"'{w}' to {x:g} from {y:g}: actual change {100*(x-y)/y:+.1f}%" + (f", stated {pct}" if pct else "")
            res.append(("direction_ok", DIR[w] == real, detail))
            if pct and pct.endswith("%"):
                res.append(("stated_pct_ok", abs(abs(100*(x-y)/y) - float(pct[:-1].lstrip("$"))) < 0.6, detail))
            mc = re.search(r"\b(rose|fell|increased|decreased|declined|grew)\b", r["change"])
            if mc: res.append(("change_flips_direction", DIR[mc.group(1)] == -DIR[w], f"change uses '{mc.group(1)}'"))
    for k, ok, d in res: out.append(dict(file=r["file"], doc=r["doc"], id=r["id"], check=k, result={True: "pass", False: "FAIL", None: "n/a"}[ok], detail=d))
# same sentence used twice in one document (site vs site; also site of one row = anchor of another, for information)
by = collections.defaultdict(list)
for r in rows: by[(r["doc"], r["site"].strip())].append(r["id"])
for (d, s), ids in by.items():
    if len(ids) > 1: out.append(dict(file="(all)", doc=d, id=" + ".join(ids), check="same_site_sentence", result="FAIL", detail=s))
for r in rows:
    a = strip_prefix(r["anchor"])
    for q in rows:
        if q["doc"] == r["doc"] and q["id"] != r["id"] and q["site"].strip() == a:
            out.append(dict(file="(all)", doc=r["doc"], id=f"{q['id']} site = {r['id']} anchor", check="site_is_other_anchor", result="info", detail=a))
# Step 3: save every check as one row.
w = B/"flaw_build"/"check_candidates_report_v4.csv"   # first report (with v3) kept as check_candidates_report.csv
with open(w, "w", newline="", encoding="utf-8-sig") as fh:
    cw = csv.DictWriter(fh, fieldnames=list(out[0])); cw.writeheader(); cw.writerows(out)
# Step 4: print the counts, then everything that did not pass.
print("rows checked:", len(rows), collections.Counter(r["file"] for r in rows))
c = collections.Counter((o["check"], o["result"]) for o in out)
for k in sorted(c): print(k, c[k])
print("\nFAILURES / n/a / info:")
for o in out:
    if o["result"] != "pass": print(o["result"], o["doc"], o["id"], o["check"], "|", o["detail"][:150])
print("\ndirection rows:")
for o in out:
    if o["check"] in ("direction_ok", "stated_pct_ok", "change_flips_direction"): print(o["result"], o["id"], o["check"], "|", o["detail"])
