"""build_final.py: complete final table for BUS-05..28 (sources: provenance.csv, facts.json, audit.json, and a re-check of
revenue / gross profit / net result against each filing's MD&A text on 2026-11-28). Writes final_table.csv and final_table.md
next to this script (and into corpus_main/tools/ when run from there)."""
# Record only: do not re-run. The paths are those of the original project folder, not this copy.
import json, re
from pathlib import Path
import pandas as pd
OUT = Path(r"d:/Documents/UNI-Year 5/Research_Proj_Code/corpus_main")
HERE = Path(__file__).parent
HEAD = ["Company and products", "Target market and customers", "Competition", "Strategy and growth plans", "Financial summary"]

# Curated per document. 'added' = figures not in the filing; 'derived' = computed from filing inputs (inputs and sum given);
# 'rounding' = rounding or move choices; 'note' = other choices and open findings (not fixed).
R = {
"BUS-05": dict(added="PrepMate terminals shipped 42,000; planned next year 56,000; extra PrepMate spending $3m (filing: spending will rise, no figure)",
  derived="prior revenue 45.7 + 8.8 stated fall = 54.5 -> 56.1; gross profit 45.7 x 47.9% = 21.9; prior gross profit 21.9 + 4.8 stated fall = 26.7",
  rounding="gross profit not moved (21.9 / 26.7 kept) while revenue moved +3%, so margins read 46.5% / 47.6% instead of the filing's 47.9% / 49.0%",
  note="FINDING (not fixed): gross profit and margins not moved consistently with revenue"),
"BUS-06": dict(added="-", derived="prior gross profit = prior sales 6,084.8 x 41.8% = 2,543.4 -> 2,620", rounding="-", note="-"),
"BUS-07": dict(added="year-end cash $8.1m (filing gives working capital only); 6 clinical area managers to add; planned field team 47 (filing: more sales staff, no number)",
  derived="revenue = gross profit 23.848 / 76.2% = 31.30 -> 32.2; prior revenue 21.773 / 76.9% = 28.31 -> 29.2; institutional / international split (5 / 3%) from the filing's growth figures (inputs not recorded earlier)",
  rounding="gross profit 23.848 x 1.03 = 24.56 written 24.5 (margin 76.1% vs filing 76.2%); prior gross profit 22.4 (margin 76.7% vs filing 76.9%)",
  note="FINDING (not fixed): the 5 / 3% split inputs were not recorded"),
"BUS-08": dict(added="-", derived="prior revenue 20.1 stated increase / 26.5% = 75.8 -> 78.1; revenue 75.8 + 20.1 = 95.9 -> 98.8; mix 70 / 15 / 15 from segment growth figures",
  rounding="-", note="FINDING (not fixed): oil and gas 20.0 / 44.5% = 44.9 prior -> 64.9 now = about 68% of 95.9, not 70%"),
"BUS-09": dict(added="-", derived="gross profit = revenue 40.1 - costs (11.2 + 17.3 + 2.3) = 9.3; prior 30.7 - (10.5 + 10.6 + 1.3) = 8.3 (a fourth product line's cost is not stated)",
  rounding="gross profit written 9.2 / 8.3 (about unmoved) while revenue moved -3%, so margins read 23.7% / 27.9% vs 23.2% / 27.0% from the filing inputs; prior revenue 30.7 x 0.97 = 29.8 written 29.7 to keep the stated 31%",
  note="FINDING (not fixed): gross profit and margins not moved consistently with revenue"),
"BUS-10": dict(added="about 40 new fountain locations; about 1,500 new Citrella stores (filing plans both without numbers)", derived="-", rounding="-", note="prior revenue 12.6 is stated in the filing"),
"BUS-11": dict(added="year-end cash $15.0m (not in the filing's text)", derived="sales mix 89 / 10 / 1 from segment sales before eliminations: 1,832 / 2,069.4, 216.7 / 2,069.4, 20.7 / 2,069.4", rounding="-", note="-"),
"BUS-12": dict(added="-", derived="pre-tax income tax 36.6 / 25.0% = 146.4 -> 150.9; net income 146.4 - 36.6 = 109.8 -> 113.2; prior tax 37.2 / 23.7% = 157.0, - 37.2 = 119.8 -> 123.3; customer mix 13 = 100 - 75 - 12",
  rounding="pre-tax written 150.9 (37.7 / 0.25 = 150.8)", note="filing replaced (no customer named)"),
"BUS-13": dict(added="-", derived="-", rounding="-", note="no gross margin level stated: the filing gives only the 450 basis point fall"),
"BUS-14": dict(added="operating cash flow level $1,970m (filing states only the $888m fall); year-end cash $2.3bn",
  derived="prior sales 11,500 - 213 stated increase = 11,287 -> 10,948; prior gross profit 426 / 10% = 4,260 -> 4,133; gross profit 4,260 - 426 = 3,834 -> 3,718; opex: SG&A 214 / 12% = 1,783 prior, 1,569 now; RD&E 38 / 4% = 950 prior, 988 now; total 2,557 -> 2,482 and 2,733 -> 2,653",
  rounding="gross profit 3,834 x 0.97 = 3,719 written 3,718", note="-"),
"BUS-15": dict(added="-", derived="Direct prior 65.3 / 35.3% = 185.0, now 119.7 -> 116.1; Retail prior 21.5 / 10.3% = 208.7, now 187.2 -> 181.6; royalties = 300.0 - 116.1 - 181.6 = 2.3 (mix 60 / 39 / 1)", rounding="-", note="-"),
"BUS-16": dict(added="-", derived="prior revenue 254.2 / 1.120 = 227.0 -> 233.8; prior gross profit 119.0 / 1.092 = 109.0 -> 112.3; opex 119.0 - 10.1 = 108.9 -> 112.2; prior opex 108.9 - 2.7 = 106.2 -> 109.4; prior operating income 10.1 / 3.62 = 2.8 -> 2.9; foreign share 72.3 / 261.8 = 27.6%",
  rounding="-", note="filing replaced (total not stated); checked 2026-11-28: correct"),
"BUS-17": dict(added="-", derived="prior sales 6,276.2 + 524.0 = 6,800.2 -> 6,596.2; gross profit 967.0 + 223.9 = 1,190.9 -> 1,155.2; prior (967.0 + 34.9) + (223.9 + 29.6) = 1,255.4 -> 1,217.7; margins from these; prior SG&A 776.2 + 54.2 = 830.4; prior income from operations 98.6 + 110.0 = 208.6; prior cash 190.8 + 179.8 = 370.6",
  rounding="Business Services 'other' 37% = 100 - 34 - 16 - 13 (filing's other lines sum to 36.4)", note="note wording corrected 2026-11-28"),
"BUS-18": dict(added="-", derived="-", rounding="-", note="opex totals not stated; only the filing's own changes"),
"BUS-19": dict(added="-", derived="net sales = segments 389.1 + 42.7 = 431.8 -> 444.8 (filing text states 431.7); SG&A change 70.2 / 67.0 - 1 = 4.8%",
  rounding="Lifestyle growth kept at the filing's 8.1% (moved figures give 8.4%) so the prior segments add to the prior total", note="note wording clarified 2026-11-28"),
"BUS-20": dict(added="-", derived="other regions 28 + 18 = 46%; opex increase 26.8 + 20.1 + 26.0 = 72.9 -> 75.1; net income change 236.7 / 155.7 - 1 = 52%", rounding="-", note="filing replaced (total not stated)"),
"BUS-21": dict(added="-", derived="-", rounding="opex 225.5 x 1.03 = 232.27 rounded down to 232.2 so that 213.0 - 232.2 = -19.2 (the stated loss)", note="-"),
"BUS-22": dict(added="-", derived="prior revenue 1,128.9 - 323.9 - 62.5 = 742.5 -> 764.8; platform 323.9 / 78% = 415.3 prior, 739.2 now -> 761.4; player 742.5 - 415.3 = 327.2 prior, 389.7 now -> 401.4; margins 495.2 / 1,128.9 = 43.9%, 332.1 / 742.5 = 44.7%; opex increase 94.3 + 76.1 + 44.4 = 214.8 -> 221.2",
  rounding="-", note="filing replaced (no customer named); volume / price sentence dropped (implied +17% vs stated +19%)"),
"BUS-23": dict(added="-", derived="-", rounding="prior R&D 11.95 written 12.0 (keeps the stated 15% fall); settlement 33.5 + 25.8 = 59.3 (57.5 x 1.03 = 59.2)", note="loss excluding the gain uses the filing's non-GAAP figures"),
"BUS-24": dict(added="-", derived="industrial increase 91.8 - 46.2 - 45.0 = 0.6 -> 0.5; other markets 100 - 93 = 7%",
  rounding="Electronic Systems 22.5 x 1.03 = 23.2 written 23.1 (segments add to the 94.5 increase); tax 5.46 written 5.4 (38.9 - 5.4 = 33.5)", note="filing replaced (no customer named); place renamed Westmark -> Ostmere 2026-11-28"),
"BUS-25": dict(added="-", derived="prior sales: gross profit 8,107 x 33.2% = 2,691.5; - 319 stated increase = 2,372.5; / 35.9% = 6,609 -> 6,807", rounding="-",
  note="net result = earnings from continuing operations (474); home country renamed Norland -> Selvany 2026-11-28"),
"BUS-26": dict(added="-", derived="-", rounding="-", note="instructional costs and depreciation left out (the filing's gross profit 17.30 does not equal 34.03 - 6.88 - 9.10 = 18.05)"),
"BUS-27": dict(added="-", derived="-", rounding="adjusted EBITDA 18.75 written 18.8 (keeps 7.4%); factory 4.6 + 7.7 + 6.7 = 19.0 (18.5 x 1.03 = 19.1)", note="filing replaced (total not stated); customer = the filing's unnamed major healthcare project"),
"BUS-28": dict(added="-", derived="restaurant revenue: filing '$1.3 billion' -> about $1.34bn; fall 26.7 -> 27.5 = 2.0%; prior operating cash flow 57.9 + 68.4 = 126.3 -> 130.1", rounding="-",
  note="average-check +4.1% left out (with guests -4.7% it implies -0.8%, not the stated -0.6%)"),
}
# Read the list of filings and the review sheet, then build one table row per document.
prov = pd.read_csv(OUT / "provenance.csv").set_index("doc_id"); cr = pd.read_csv(OUT / "clean_review.csv").set_index("doc_id")
rows = []
for d in [f"BUS-{i:02d}" for i in range(5, 29)]:
    base = OUT / "manual" / d; t = (base / "document.txt").read_text(encoding="utf-8").strip()
    # Count the words in each of the five sections.
    secs, cur = {}, None
    for ln in t.splitlines():
        if ln.strip() in HEAD: cur = ln.strip(); secs[cur] = 0
        elif cur: secs[cur] += len(ln.split())
    # Collect made-up names: the company name, the names in facts.json, and capitalised words that are not in the filing.
    f = json.loads((base / "facts.json").read_text(encoding="utf-8"))
    raw = open(next((OUT / "raw").glob(f"{d}_*.txt")), encoding="utf-8").read().lower()
    names = [t.splitlines()[0].split(" - ")[0].strip()] + [n["name"] for n in f.get("names", [])]
    for m in re.finditer(r"(?<![.!?:]\s)(?<!^)\b([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)", t, re.M):
        p = m.group(1)
        if any(w.lower() not in raw for w in p.split()) and p not in names and not any(p in n for n in names) and len(p) > 3:
            names.append(p)
    # Repair three names that the search above splits or picks up wrongly.
    FIX = {"BUS-05": {"Pell": "Pell and Marsh Printing", "Marsh Printing": None}, "BUS-09": {"Plus": "Rootwell Plus", "Drip": None}}
    names = [FIX.get(d, {}).get(n, n) for n in names]; names = [n for n in names if n]
    p_ = prov.loc[d]
    # One row: lengths, company type, filing figures, and the hand-written notes from R above.
    rows.append(dict(doc=d, words=len(t.split()), sections="/".join(str(secs.get(h, 0)) for h in HEAD),
                     under_120=",".join(f"S{i+1}" for i, h in enumerate(HEAD) if secs.get(h, 0) < 120) or "-",
                     cell=f"{p_['size']}/{p_['profit']}", sector=p_["sector"], cik=int(p_["cik"]),
                     filing_revenue_m=p_["revenue_m"], filing_net_m=p_["net_result_m"], hooks_after_audit=cr.loc[d, "hooks_after_audit"],
                     added=R[d]["added"], derived=R[d]["derived"], rounding=R[d]["rounding"], fictitious_names="; ".join(names),
                     status=str(p_["status"]), notes=R[d]["note"]))
df = pd.DataFrame(rows)
# Count how many documents have added figures, derived figures and rounding choices.
cnt = {k: int((df[k] != "-").sum()) for k in ("added", "derived", "rounding")}
# Save the table as CSV and as Markdown.
for target in {HERE, OUT / "tools"}:
    target.mkdir(exist_ok=True)
    df.to_csv(target / "final_table.csv", index=False, encoding="utf-8")
    with open(target / "final_table.md", "w", encoding="utf-8") as fh:
        fh.write("| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n")
        for _, r in df.iterrows(): fh.write("| " + " | ".join(str(v) for v in r.values) + " |\n")
        fh.write(f"\nDocuments with added figures: {cnt['added']}; with derived figures: {cnt['derived']}; with rounding choices: {cnt['rounding']} (of 24)\n")
print(df[["doc", "words", "cell", "hooks_after_audit", "status"]].to_string(index=False))
print("counts:", cnt, "| words", df.words.min(), "-", df.words.max())
