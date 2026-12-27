"""replace_doc.py DOC OLDCIK NEWCIK SECTOR SIZE PROFIT REV NET "revquote" "netquote" "status" "note" : backup + raw swap + verified row."""
import sys; A = sys.argv[1:]; sys.argv = sys.argv[:1]
exec(open("pick_sim.py", encoding="utf8").read().split("cand = G")[0].replace("print(diff", "0 and print(diff"))
import shutil, pandas as pd
doc, old, new, sector, size, profit, rev, net, rq, nq, status, note = A
OUT = G["OUT"]; SUP = OUT / "_superseded_2026-11-28"; (SUP / "raw_replaced").mkdir(exist_ok=True)
shutil.copy(OUT / "provenance.csv", SUP / f"provenance_before_{doc}_replacement.csv")
oldraw = OUT / "raw" / f"{doc}_{old}.txt"
if oldraw.exists(): shutil.move(str(oldraw), str(SUP / "raw_replaced" / oldraw.name))
row = G["df"][G["df"].cik == int(new)].iloc[0]
(OUT / "raw" / f"{doc}_{new}.txt").write_text(row.section_1 + "\n\n=====\n\n" + row.section_7, encoding="utf-8")
w = row.section_7.split()
def where(q):
    qs = q.split()
    for i in range(len(w)):
        if w[i:i + len(qs)] == qs: return f"Item 7 (MD&A), word {i} of {len(w)}"
    raise SystemExit("quote not found: " + q)
p = pd.read_csv(OUT / "provenance.csv"); i = p.index[p.doc_id == doc][0]
p.loc[i, ["origin", "filename", "cik", "sector", "size", "profit", "structure", "parsed_size", "parsed_profit", "status", "revenue_m", "net_result_m",
          "revenue_quote", "revenue_where", "net_quote", "net_where", "verified", "verify_note"]] = [
 "EDGAR 2019", f"{new}_2019.htm", int(new), sector, size, profit, "financial", size, profit, status, float(rev), float(net),
 rq, where(rq), nq, where(nq), "2026-11-28 by reading the MD&A (Claude, research session)", note]
p.to_csv(OUT / "provenance.csv", index=False); print(p.loc[i].to_dict())
