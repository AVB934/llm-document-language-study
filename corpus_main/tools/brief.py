"""brief.py DOC [n_item1_words]: Item 1 opening words + MD&A sentences with $, % or plan words -> scratchpad/brief_DOC.txt"""
import sys, re, glob
# Record only: do not re-run. The paths are those of the original project folder, not this copy.
# Step 1: read the document name and how many opening words to keep (3,000 if not given).
d = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
# Step 2: open the saved filing. The part before ===== is Item 1 (business), the part after it is the MD&A.
f = glob.glob(rf"d:/Documents/UNI-Year 5/Research_Proj_Code/corpus_main/raw/{d}_*.txt")[0]
a, b = open(f, encoding="utf8").read().split("=====", 1)
# Put each part on one line, so sentences are not broken by line ends.
A = " ".join(a.split()); B = " ".join(b.split())
# Step 3: keep the first words of Item 1, then every MD&A sentence with a dollar amount, a percentage, a plan word or 'customer'.
out = ["ITEM 1 (first %d words):" % n, " ".join(A.split()[:n]), "", "MD&A figure/plan sentences:"]
for s in re.split(r"(?<=[.])\s+(?=[A-Z•])", B):
    if re.search(r"\$\s?[0-9]|[0-9]%|we (plan|expect|intend|anticipate)|customer", s) and len(s) < 600: out.append("- " + s)
# Step 4: save the short version and print its length.
open(f"brief_{d}.txt", "w", encoding="utf8").write("\n".join(out)); print(d, len(" ".join(out).split()), "words")
