"""check_candidates.py: read-only checks on the candidate flaw files (Job 1). Writes flaw_build/check_candidates_report.csv.
Fixes nothing. Reads corpus_main/manual/<doc>/document.txt only."""
import csv, re, sys, collections
from pathlib import Path
# COPY made 2026-12-13 for the S1 changes v2 (adds 21-C3) (original: corpus_main/flaw_build/check_candidates.py, not changed).
# Changes from the original: B is a fixed path; FILES = the 5 current candidate files in tools/ plus the S1 rewrites file
# in the backup inputs/ folder; the report is written to the path given as the first argument (not into flaw_build/).
B = Path(r"D:/Documents/UNI-Year 5/Research_Proj_Code/corpus_main")
FILES = [B/"tools"/"candidate_flaws_batch1_BUS-05_to_BUS-10_v5.csv",
         B/"tools"/"candidate_flaws_batch1_S4_additions_v1.csv",
         B/"tools"/"candidate_flaws_batch2_BUS-11_to_BUS-16_v1.csv",
         B/"tools"/"candidate_flaws_batch3_BUS-17_to_BUS-22_v1.csv",
         B/"tools"/"candidate_flaws_batch4_BUS-23_to_BUS-28_v1.csv",
         B.parent/"_backups"/"flaw_build_2026-12-13_before_s1_v2"/"inputs"/"candidate_flaws_s1_rewrites_v2.csv"]
ALT = {}  # v3 retired; v4 is read from tools/
DIR = {"rose": +1, "rise": +1, "increased": +1, "grew": +1, "fell": -1, "fall": -1, "declined": -1, "decreased": -1}
NUM = r"\$?([\d,]+(?:\.\d+)?)"
def col(r, start): return next(v for k, v in r.items() if k.startswith(start))
def strip_prefix(a): return re.sub(r"^S\d(?:\s*\([^)]*\))?:\s*", "", a.strip())
rows, out = [], []
for f in FILES:
    p = f if f.exists() else ALT.get(f.name)
    if p is None or not p.exists(): print("MISSING FILE", f.name); continue
    if p != f: print("NOTE: read", f.name, "from", p)
    for r in csv.DictReader(open(p, encoding="utf-8-sig")):
        rows.append(dict(file=f.name, doc=r["doc"], id=r["id"], type=r["type"], site=col(r, "site sentence"),
                         change=col(r, "proposed change"), anchor=col(r, "anchor"), slot=col(r, "suggested slot")))
docs = {}
for r in rows:
    if r["doc"] not in docs: docs[r["doc"]] = (B/"manual"/r["doc"]/"document.txt").read_text(encoding="utf-8")
    t = docs[r["doc"]]; res = []
    n = t.count(r["site"]); res.append(("site_once", n == 1, f"found {n}x"))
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
w = Path(sys.argv[1])   # report goes where the caller says (scratchpad), never into flaw_build/
with open(w, "w", newline="", encoding="utf-8-sig") as fh:
    cw = csv.DictWriter(fh, fieldnames=list(out[0])); cw.writeheader(); cw.writerows(out)
print("rows checked:", len(rows), collections.Counter(r["file"] for r in rows))
c = collections.Counter((o["check"], o["result"]) for o in out)
for k in sorted(c): print(k, c[k])
print("\nFAILURES / n/a / info:")
for o in out:
    if o["result"] != "pass": print(o["result"], o["doc"], o["id"], o["check"], "|", o["detail"][:150])
print("\ndirection rows:")
for o in out:
    if o["check"] in ("direction_ok", "stated_pct_ok", "change_flips_direction"): print(o["result"], o["id"], o["check"], "|", o["detail"])
