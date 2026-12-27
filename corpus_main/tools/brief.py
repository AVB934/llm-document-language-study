"""brief.py DOC [n_item1_words]: Item 1 opening words + MD&A sentences with $, % or plan words -> scratchpad/brief_DOC.txt"""
import sys, re, glob
d = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
f = glob.glob(rf"d:/Documents/UNI-Year 5/Research_Proj_Code/corpus_main/raw/{d}_*.txt")[0]
a, b = open(f, encoding="utf8").read().split("=====", 1)
A = " ".join(a.split()); B = " ".join(b.split())
out = ["ITEM 1 (first %d words):" % n, " ".join(A.split()[:n]), "", "MD&A figure/plan sentences:"]
for s in re.split(r"(?<=[.])\s+(?=[A-Z•])", B):
    if re.search(r"\$\s?[0-9]|[0-9]%|we (plan|expect|intend|anticipate)|customer", s) and len(s) < 600: out.append("- " + s)
open(f"brief_{d}.txt", "w", encoding="utf8").write("\n".join(out)); print(d, len(" ".join(out).split()), "words")
