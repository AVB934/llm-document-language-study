"""precheck.py BUS-19 [BUS-20 ...]: run the notebook's validate_doc / check_hooks on manual files (no model calls).
Also: words per section (flag < 120), hook table, hook sentences that are real_issues sentences, text_sha."""
# Record only: do not re-run. The paths are those of the original project folder, not this copy.
# When run, it also loads the .env file of the original project, because the notebook cell does so.
import sys, os, json, re
PROJ = r"d:/Documents/UNI-Year 5/Research_Proj_Code"; os.chdir(PROJ); sys.path.insert(0, PROJ)
# Load the notebook and run only the cells with the shared helpers and the checks (1, 3 and 10).
nb = json.load(open("document_builder.ipynb", encoding="utf8"))
src = lambda i: "".join(nb["cells"][i]["source"])
c1 = src(1).split("from IPython.core.magic")[0].replace("load_dotenv(override=True)", "load_dotenv(PROJ_ENV, override=True)")
G0 = {"PROJ_ENV": os.path.join(PROJ, ".env")}
G = {"__name__": "precheck", **G0}
for code in (c1, src(3), src(10)): exec(code, G)
import pandas as pd
prov = pd.read_csv(G["OUT"] / "provenance.csv"); G["prov"] = prov
# Check each document named on the command line.
for d in sys.argv[1:]:
    r = prov.set_index("doc_id").loc[d]
    raw = (G["OUT"] / "raw" / f"{d}_{r.cik}.txt").read_text(encoding="utf-8")
    # This line does nothing (its condition is always False). It is kept as it was.
    try: rec, sha = G["manual_reply"](f"draft {d}") if False else (None, None)
    except Exception: pass
    # Put the saved parts of the document together, as the notebook expects them.
    base = G["OUT"] / "manual" / d
    out = json.loads((base / "meta.json").read_text(encoding="utf-8"))
    out.update(document=(base / "document.txt").read_text(encoding="utf-8").strip(),
               facts=json.loads((base / "facts.json").read_text(encoding="utf-8")), hooks=json.loads((base / "hooks.json").read_text(encoding="utf-8")))
    doc = out["document"]
    # Run the notebook's own checks on the text and on the hooks (places where a flaw could be planted).
    errs, warns = G["validate_doc"](out, raw)
    probs, rows = G["check_hooks"](out, doc)
    # Print the words per section; sections under 120 words are marked.
    secs = G["sections"](doc)
    print(f"===== {d}: {G['wc'](doc)} words | text_sha {G['sha16'](doc)}")
    print("  sections:", " / ".join(f"{G['SECTION_NO'][h]}:{G['wc'](t)}{'(<120)' if G['wc'](t) < 120 else ''}" for h, t in secs.items()))
    print("  we believe:", len(re.findall(r"\bwe believe\b", doc, re.I)))
    print("  ERRORS:", errs or "none"); print("  warnings:", warns or "none")
    # Mark hooks that use a sentence already listed as a real issue of the filing.
    ri = {G["norm_ws"](x["sentence"]) for x in out.get("real_issues", [])}
    for h in rows:
        ss = h["sentences"]
        bad = [x["text"][:50] for x in ss if h["type"] != "recurring-name" and G["norm_ws"](x["text"]) in ri]
        print(f"  {h['type']:20s} valid={h['valid']!s:5s} secs={[x.get('section_no') or x.get('section') for x in ss]} gap={h.get('gap','')} "
              f"{h['detail'][:40]} {h['problems']} {'REAL-ISSUE OVERLAP: ' + str(bad) if bad else ''}")
