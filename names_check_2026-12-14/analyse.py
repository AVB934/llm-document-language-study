"""analyse.py: summary of the 6 names-check calls. Read only (writes analysis.json in this folder only); no model calls.

Per call: status, scores (pilot5 parse_reply.py), names used, tokens in/out/thinking, provider and version, time,
finish reason, problems listed. Each problem's copied sentence is looked up in the document that was sent
(English DOC-01 or the Telugu text) and given the section it sits in: "exact" if found word for word (spaces and
quote marks normalised), "closest" if not (best character overlap, with the ratio), so the section is a guess.
Compared with the earlier English test (pilot5_english_free/test/calls.jsonl) and Telugu check (flash-lite).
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

SECTIONS = parse_reply.CRITERIA       # same 5 headings, same order, in both documents
DOCS = {"EN": ROOT / "corpus_main" / "flaw_build" / "flawed" / "DOC-01" / "document.txt",
        "TE": ROOT / "telugu_doc" / "telugu_doc_1.txt"}


def norm(s):
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    return re.sub(r"\s+", " ", s).strip().strip('"').strip()


def paragraphs(lang):
    lines = [l for l in DOCS[lang].read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n") if l.strip()]
    paras = lines[2::2]                # title, then heading / paragraph pairs
    assert len(paras) == 5, (lang, len(paras))
    return [norm(p) for p in paras]


def locate(problem, paras):
    quotes = [norm(q) for q in re.findall(r'["\u201c]([^"\u201d]{15,})["\u201d]', problem)]
    if len(quotes) > 1:                # a problem that copies more than one sentence: section of each
        hits = [locate_one(f'"{q}" -', paras) for q in quotes]
        if all(h[1] == "exact" for h in hits):
            return " + ".join(dict.fromkeys(h[0] for h in hits)), f"exact ({len(quotes)} sentences)", quotes
    return locate_one(problem, paras)


def locate_one(problem, paras):
    m = re.match(r'\s*["“](.+?)["”]\s*(?:[-–—:]|$)', problem) or re.match(r"\s*(.+?)\s+[-–—]\s+", problem)
    quote = norm(m.group(1)) if m else norm(problem)
    for i, p in enumerate(paras):
        if quote and quote in p:
            return SECTIONS[i], "exact", quote
    best = max(range(5), key=lambda i: difflib.SequenceMatcher(None, quote, paras[i]).find_longest_match(0, len(quote), 0, len(paras[i])).size)
    sm = difflib.SequenceMatcher(None, quote, paras[best])
    size = sm.find_longest_match(0, len(quote), 0, len(paras[best])).size
    if size < max(20, len(quote) // 2):
        return "not found", f"not found (longest run {size}/{len(quote)} chars)", quote
    return SECTIONS[best], f"closest ({size}/{len(quote)} chars match in a row)", quote


def load(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.is_file() else []


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    paras = {k: paragraphs(k) for k in DOCS}
    earlier = {}
    for r in load(ROOT / "pilot5_english_free" / "test" / "calls.jsonl"):
        if r.get("status") == "ok":
            earlier[("EN", r["model_requested"])] = (parse_reply.parse(r["reply"]), "English test 2026-12-14")
    for r in load(ROOT / "telugu_check_2026-12-14" / "calls_log.jsonl"):
        f = ROOT / "telugu_check_2026-12-14" / r.get("reply_file", "")
        if r.get("status") == "ok" and f.is_file():
            txt = f.read_text(encoding="utf-8")
            earlier[("TE", r["model_requested"])] = (parse_reply.parse(txt), "Telugu check 2026-12-14")
    out = []
    for r in load(HERE / "calls_log.jsonl"):
        lang, model = r["lang"], r["model_requested"]
        row = {"lang": lang, "model": model, "status": r["status"]}
        print(f"\n=== {lang} | {model} | status {r['status']}")
        if r["status"] in ("ok", "provider_mismatch"):
            p = parse_reply.parse((HERE / r["reply_file"]).read_text(encoding="utf-8"))
            row.update({k: r.get(k) for k in ("seconds", "tries", "provider", "model_returned", "tokens_in",
                                              "tokens_out_visible", "tokens_thinking", "tokens_total", "tokens_out_note",
                                              "finish_reason", "native_finish_reason", "finish_ok", "reasoning_chars")})
            row.update({"parse_status": p["status"], "total": p["total"], "scores": p["scores"],
                        "names_used": p["names_used"], "issues": p["issues"], "notes": p["notes"]})
            print(f"parse {p['status']} | total {p['total']} | scores {list(p['scores'].values())} | names {p['names_used']}")
            print(f"tokens in {r.get('tokens_in')} out {r.get('tokens_out_visible')} think {r.get('tokens_thinking')} "
                  f"| {r.get('provider')} / {r.get('model_returned')} | {r.get('seconds')} s, tries {r.get('tries')} "
                  f"| finish {r.get('finish_reason')} (native {r.get('native_finish_reason')})")
            for x in p["issues"]:
                print("  issue:", x)
            for x in p["notes"]:
                print("  note:", x)
            probs = []
            for k, pr in enumerate(p["problems"], 1):
                sec, how, quote = locate(pr, paras[lang])
                probs.append({"n": k, "section": sec, "match": how, "text": pr})
                print(f"  {k}. [{sec}; {how}] {pr}")
            row["problems"] = probs
            if (lang, model) in earlier:
                e, what = earlier[(lang, model)]
                row["earlier"] = {"what": what, "total": e["total"], "scores": list(e["scores"].values()),
                                  "n_problems": e["n_problems"]}
                print(f"  earlier ({what}): total {e['total']} scores {list(e['scores'].values())} problems {e['n_problems']}")
        else:
            row["failed_attempts"] = [{k: a.get(k) for k in ("kind", "error", "seconds", "reasoning_chars", "tokens_thinking",
                                                             "empty_reply_but_reasoning", "raw_file", "raw_note")}
                                      for a in r.get("failed_attempts", [])]
            for a in row["failed_attempts"]:
                print("  attempt:", a)
        out.append(row)
    (HERE / "analysis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
