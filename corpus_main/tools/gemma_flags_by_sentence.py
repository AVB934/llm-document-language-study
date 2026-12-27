"""gemma_flags_by_sentence.py: one row per sentence of BUS-05..28 flagged by at least 1 of the 5 Gemma clean reviews.
Read-only on every input. Same matching as document_builder.ipynb cell 15 (lir_matcher.fragments of each evidence quote,
contained in the normalised sentence; a sentence counts once per review). Only replies whose prompt_sha matches the
current text are used. Output: corpus_main/tools/gemma_flags_by_sentence.csv"""
import sys, json, re, hashlib
from pathlib import Path
import pandas as pd
BASE = Path(r"d:/Documents/UNI-Year 5/Research_Proj_Code"); OUT = BASE / "corpus_main"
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

rows, used = [], {}
for d in [f"BUS-{i:02d}" for i in range(5, 29)]:
    doc = (OUT / "manual" / d / "document.txt").read_text(encoding="utf-8").strip()
    assert json.loads((OUT / "drafts" / f"{d}.json").read_text(encoding="utf-8"))["final"]["document"].strip() == doc, d
    psha = hashlib.sha256((MASTER + "\n\n---\n" + doc + "\n---").encode()).hexdigest()[:16]
    sents, secs = sentences(doc), sections(doc)
    real = {norm_ws(x["sentence"]) for x in json.loads((OUT / "manual" / d / "meta.json").read_text(encoding="utf-8"))["real_issues"]}
    hk = json.loads((OUT / "hooks" / f"{d}.json").read_text(encoding="utf-8"))["hooks"]
    hook_of, hook_ok = {}, {}
    for h in hk:
        if h["type"] == "recurring-name": continue
        for x in h["sentences"]:
            hook_of.setdefault(norm_ws(x["text"]), []).append(h["type"])
            hook_ok.setdefault(norm_ws(x["text"]), []).append(h["valid_after_audit"])
    counts, ok = {}, 0
    for k in range(1, N + 1):
        r = json.loads((OUT / "calls" / "clean_test" / f"{d}__clean__{k:02d}.json").read_text(encoding="utf-8"))
        ev = parse_review(r["content"]) if r["status"] == 200 and r.get("prompt_sha") == psha else None
        if ev is None: continue
        ok += 1; hit = set()
        for e in ev:
            for fr in M.fragments(e):
                for s in sents:
                    if fr in norm(s): hit.add(s)
        for s in hit: counts[s] = counts.get(s, 0) + 1
    used[d] = ok
    for s in sents:
        if counts.get(s, 0) < 1: continue
        sec = next(i + 1 for i, h in enumerate(HEADINGS) if norm_ws(s) in secs.get(h, ""))
        rows.append(dict(doc=d, sentence=s, section_no=sec, gemma_flags_of_5=counts[s],
                         real_issue=norm_ws(s) in real, hook=norm_ws(s) in hook_of,
                         hook_types="; ".join(hook_of.get(norm_ws(s), [])),
                         hook_counts_after_audit="" if norm_ws(s) not in hook_ok else all(hook_ok[norm_ws(s)])))
T = pd.DataFrame(rows)
T.to_csv(OUT / "tools" / "gemma_flags_by_sentence.csv", index=False, encoding="utf-8-sig")
print("valid replies per doc:", used)
print(len(T), "rows |", T.groupby("gemma_flags_of_5").size().to_dict(), "| real_issue", int(T.real_issue.sum()), "| hook", int(T.hook.sum()))
print(T[T.hook].groupby("gemma_flags_of_5").size().to_dict(), "hook rows by flag count")
print(T[T.hook][["doc", "section_no", "gemma_flags_of_5", "hook_types", "sentence"]].to_string(max_colwidth=70))
