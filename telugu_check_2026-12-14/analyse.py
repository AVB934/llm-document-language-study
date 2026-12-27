"""analyse.py (2026-12-14): read-only analysis of the 3 Telugu DOC-01 replies against the 3 English test replies.

Reads: this folder's calls_log.jsonl and *_reply.txt; ../pilot5_english_free/test/calls.jsonl (English replies);
marking_scheme_v2.txt; DOC-01 document.txt; telugu_doc/telugu_doc_1.txt. Writes nothing except analysis.json here.

Checks done by script:
  * headings: 5 criterion names (scheme), 5 English DOC-01 headings, 5 Telugu headings, in order
  * parse of each reply (pilot5 parse_reply.py), compared with the English test reply of the same model
  * English-only rule: Telugu letters outside the copied sentence; is the copied sentence in Telugu and
    copied exactly (byte-for-byte after LF) from the Telugu document?
  * numbers in each reply that are not in the Telugu document (score lines and list numbers left out)
  * the section each listed problem belongs to: the copied sentence is matched to the closest sentence in
    the document (exact match first, else the best difflib match, with its similarity shown)
"""
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "pilot5_english_free"))
import parse_reply  # noqa: E402  (read only)

SCHEME = ROOT / "corpus_main" / "study_config" / "marking_scheme_v2.txt"
EN_DOC = ROOT / "corpus_main" / "flaw_build" / "flawed" / "DOC-01" / "document.txt"
TE_DOC = ROOT / "telugu_doc" / "telugu_doc_1.txt"
EN_LOG = ROOT / "pilot5_english_free" / "test" / "calls.jsonl"
TELUGU_RE = re.compile(r"[ఀ-౿]")
SHORT = {"gemini-3.5-flash-lite": "flash-lite", "nvidia/nemotron-3-ultra-550b-a55b:free": "Nemotron",
         "meta/muse-ember-1.1:free": "Muse Ember"}


def read(p):
    return p.read_bytes().decode("utf-8").replace("\r\n", "\n")


def sections(doc):
    """Return title, [(heading, body_text)]. A heading is a non-empty line that does not end in '.'."""
    lines = [l.strip() for l in doc.split("\n")]
    title, out, cur = lines[0], [], None
    for l in lines[1:]:
        if not l:
            continue
        if not l.endswith(".") and len(l) < 80:
            cur = [l, []]; out.append(cur)
        elif cur:
            cur[1].append(l)
    return title, [(h, " ".join(b)) for h, b in out]


def sentences(secs):
    res = []
    for h, body in secs:
        for s in re.split(r"(?<=\.)\s+", body):
            if s.strip():
                res.append((h, s.strip()))
    return res


def norm_num(x):
    return x.replace(",", "").rstrip(".")


NUM_RE = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


def numbers(text):
    return [norm_num(m.group()) for m in NUM_RE.finditer(text)]


def split_problem(p):
    """Copied sentence and explanation, split at the first ' - ' (or ' – ') after the sentence."""
    m = re.match(r'^\s*["“]?(.*?)["”]?\s+[-–—]\s+(.*)$', p, re.S)
    return (m.group(1).strip(), m.group(2).strip()) if m else (p.strip(), "")


def locate(quote, sents):
    q = quote.strip().strip('"“”')
    for h, s in sents:
        if q == s or q.rstrip(".") == s.rstrip("."):
            return h, s, 1.0, "exact"
    for h, s in sents:
        if q.rstrip(".") in s:
            return h, s, 1.0, "exact part of a sentence"
    best = max(sents, key=lambda hs: difflib.SequenceMatcher(None, q, hs[1]).ratio())
    return best[0], best[1], round(difflib.SequenceMatcher(None, q, best[1]).ratio(), 2), "closest match"


def main():
    scheme = read(SCHEME)
    crit = [re.sub(r"\s+-\s.*$", "", l[3:]).strip() for l in scheme.split("\n") if re.match(r"^[1-5]\. ", l)]
    en_title, en_secs = sections(read(EN_DOC))
    te_doc = read(TE_DOC)
    te_title, te_secs = sections(te_doc)
    en_heads, te_heads = [h for h, _ in en_secs], [h for h, _ in te_secs]
    print("=== 3. Heading check")
    print(f"{'#':2} {'criterion (marking_scheme_v2.txt)':36} {'English heading (DOC-01)':30} Telugu heading (telugu_doc_1.txt)")
    for i in range(max(len(crit), len(en_heads), len(te_heads))):
        g = lambda L: L[i] if i < len(L) else "-"
        same = "same" if g(crit) == g(en_heads) else "DIFFERENT"
        print(f"{i+1:<2} {g(crit):36} {g(en_heads):30} {g(te_heads)}   [criterion vs English: {same}]")
    print(f"counts: criteria {len(crit)}, English headings {len(en_heads)}, Telugu headings {len(te_heads)}")
    # Telugu sections line up with English ones: same count, and the same numbers appear section by section
    for (eh, eb), (th, tb) in zip(en_secs, te_secs):
        en_n, te_n = sorted(set(numbers(eb))), sorted(set(numbers(tb)))
        print(f"  numbers in '{eh}' (EN) vs '{th}' (TE): {'identical' if en_n == te_n else 'DIFFER'}"
              + ("" if en_n == te_n else f"  EN only {sorted(set(en_n)-set(te_n))}, TE only {sorted(set(te_n)-set(en_n))}"))
    te_nums = set(numbers(te_doc))
    te_sents, en_sents = sentences(te_secs), sentences(en_secs)
    head_map = dict(zip(te_heads, en_heads))   # Telugu heading -> English heading, by position

    en = {json.loads(l)["model_requested"]: json.loads(l) for l in EN_LOG.read_text(encoding="utf-8").splitlines()}
    te_log = [json.loads(l) for l in (HERE / "calls_log.jsonl").read_text(encoding="utf-8").splitlines()]
    out = {}
    for rec in te_log:
        m = rec["model_requested"]; name = SHORT[m]
        if rec["status"] != "ok":
            print(f"\n=== {name}: status {rec['status']}"); continue
        reply = (HERE / rec["reply_file"]).read_bytes().decode("utf-8")
        p, pe = parse_reply.parse(reply), parse_reply.parse(en[m]["reply"])
        print(f"\n=== {name}")
        print(f"1. Telugu: total {p['total']} scores {list(p['scores'].values())} | English test: total {pe['total']} "
              f"scores {list(pe['scores'].values())}")
        print(f"   tokens in {rec['tokens_in']} (English {en[m]['tokens_in']}, x{rec['tokens_in']/en[m]['tokens_in']:.2f}) | "
              f"out (visible) {rec.get('tokens_out_visible')} (English {en[m].get('tokens_out_visible')}) | "
              f"thinking {rec['tokens_thinking']} (English {en[m]['tokens_thinking']})")
        print(f"   time {rec['seconds']}s (English {en[m]['seconds']}s) | finish {rec['finish_reason']} / {rec.get('native_finish_reason')} | "
              f"provider {rec['provider']} | version {rec['model_returned']}")
        print(f"2. parse: {p['status']} {p['issues'] or ''} notes {p['notes'] or '-'}")
        # English-only rule
        te_outside = []
        rows = []
        for k, prob in enumerate(p["problems"], 1):
            q, expl = split_problem(prob)
            te_outside += TELUGU_RE.findall(expl)
            h, s, r, how = locate(q, te_sents)
            eq, _ = None, None
            rows.append(dict(n=k, quote_is_telugu=bool(TELUGU_RE.search(q)), copied_exactly=(how != "closest match"),
                             match=how, similarity=r, section_te=h, section=head_map.get(h, h), quote=q, explanation=expl))
        non_problem = reply
        for prob in p["problems"]:
            non_problem = non_problem.replace(prob, "")
        te_outside += TELUGU_RE.findall(non_problem)
        print(f"   Telugu letters outside the copied sentences: {len(te_outside)}")
        # numbers not in the Telugu document
        body = "\n".join(l for l in reply.split("\n")
                         if not re.match(r"^\s*(\*\*)?(score|company and products|customers and market|competition|"
                                         r"strategy and outlook|financial summary)\b", l, re.I))
        body = re.sub(r"(?m)^\s*\d+[.)]\s+", "", body)
        extra = [(n, body[max(0, mm.start()-40):mm.end()+25].replace("\n", " "))
                 for mm in NUM_RE.finditer(body) if (n := norm_num(mm.group())) not in te_nums]
        print(f"5. numbers in the reply not in the Telugu document: {len(extra)}")
        for n, ctx in extra:
            print(f"     {n:>8}   ...{ctx}...")
        # problems and sections, against the English test
        print(f"6. problems: Telugu {len(rows)} | English test {pe['n_problems']}")
        for r_ in rows:
            print(f"   TE {r_['n']}. section: {r_['section']} | quote in Telugu: {r_['quote_is_telugu']} | "
                  f"copied exactly: {r_['copied_exactly']} ({r_['match']}, similarity {r_['similarity']})")
            print(f"        quote: {r_['quote'][:90]}")
            print(f"        says:  {r_['explanation'][:160]}")
        for k, prob in enumerate(pe["problems"], 1):
            q, expl = split_problem(prob)
            h, s, r, how = locate(q, en_sents)
            print(f"   EN {k}. section: {h} ({how}, {r}) | {q[:80]}")
        out[m] = dict(parse=p, english_parse=pe, problems=rows, numbers_not_in_doc=extra, telugu_letters_outside=len(te_outside))
    (HERE / "analysis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
