"""plant_flaws.py: build flawed copies of the clean documents from a decisions file, and write the study answer key.

Usage:  python plant_flaws.py DECISIONS.csv [--out DIR] [--name-map CSV]
  DECISIONS.csv columns: id, decision (yes / maybe / no), slot (S1..S4). Only decision = yes is planted.
  Candidates are read from corpus_main/tools/candidate_flaws_*.csv (columns doc, id, type, site sentence, proposed change, anchor, ...).
  Output names: the decisions and candidate files use the BUS names (BUS-05..BUS-28, as in manual/); the output uses the
  study names from the name map (default corpus_main/flaw_build/doc_name_map.csv, columns new_name,old_name; DOC-01..DOC-24).
  The flawed folders, the key's doc field and so the key hash all use the new names.
  Output (default DIR = corpus_main/flaw_build):
    DIR/flawed/<new_name>/document.txt        clean text with only the chosen site sentences replaced (raw bytes kept otherwise)
    DIR/answer_key_study.json            one row per planted flaw
    DIR/answer_key_study.sha256          sha256 of the JSON text, same method as the pilot key (json.dumps ensure_ascii=False, indent=1)
    DIR/answer_key_study_meta.json       decisions file, its sha256, candidate files, time

Refuses (writes nothing) if: an id is unknown or listed twice; a chosen site sentence is not found exactly once in document.txt;
two chosen flaws touch the same sentence (same or overlapping site text, one flaw's site is another chosen flaw's anchor,
or two flaws share the same verbatim anchor);
a document with chosen flaws does not have exactly one flaw for each of S1, S2, S3, S4; the name map is missing, has a name twice,
or has no new name for a chosen document; or any output file already exists.
Never writes to corpus_main/manual/. Deletes nothing."""
import argparse, csv, datetime as dt, hashlib, json, re, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent                      # corpus_main
HEADINGS = ["Company and products", "Target market and customers", "Competition", "Strategy and growth plans", "Financial summary"]
SLOTS = ["S1", "S2", "S3", "S4"]

def col(r, start): return next((v for k, v in r.items() if k.strip().lower().startswith(start)), "")
def sha(b): return hashlib.sha256(b).hexdigest()

def section_of(text, sentence):
    """1-based section number of the first occurrence of sentence in text, or None."""
    i = text.find(sentence)
    if i < 0: return None
    sec = None
    for m in re.finditer(r"^(.*)$", text[:i], flags=re.M):
        if m.group(1).strip() in HEADINGS: sec = HEADINGS.index(m.group(1).strip()) + 1
    return sec

def resolve_anchor(text, anchor):
    """Return the anchor as a verbatim sentence if it (or it without an 'S2:' prefix) occurs exactly once, else None."""
    a = anchor.strip()
    if a.lower().startswith("same sentence"): return "SAME"
    for cand in (a, re.sub(r"^S\d(?:\s*\([^)]*\))?:\s*", "", a)):
        if cand and text.count(cand) == 1: return cand
    return None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("decisions"); ap.add_argument("--out", default=str(BASE / "flaw_build"))
    ap.add_argument("--candidates-dir", default=str(BASE / "tools"), help="folder holding candidate_flaws_*.csv (default corpus_main/tools)")
    ap.add_argument("--name-map", default=str(BASE / "flaw_build" / "doc_name_map.csv"), help="CSV new_name,old_name (output names)")
    args = ap.parse_args(); out = Path(args.out); errors = []

    names = {}                                                          # old (BUS) name -> new (DOC) name
    if not Path(args.name_map).exists(): errors.append(f"name map not found: {args.name_map}")
    else:
        rows = list(csv.DictReader(Path(args.name_map).read_bytes().decode("utf-8-sig").splitlines()))
        olds, news = [r["old_name"].strip() for r in rows], [r["new_name"].strip() for r in rows]
        if len(set(olds)) != len(olds) or len(set(news)) != len(news): errors.append("name map lists an old or new name twice")
        names = dict(zip(olds, news))

    cands, src = {}, {}
    files = sorted(Path(args.candidates_dir).glob("candidate_flaws_*.csv"))
    for f in files:
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            if r["id"] in cands: errors.append(f"candidate id {r['id']} is in both {src[r['id']]} and {f.name}")
            cands[r["id"]] = dict(doc=r["doc"].strip(), id=r["id"].strip(), type=col(r, "type"), site=col(r, "site sentence"),
                                  new=col(r, "proposed change"), anchor=col(r, "anchor")); src[r["id"]] = f.name

    dec_bytes = Path(args.decisions).read_bytes()
    dec = list(csv.DictReader(dec_bytes.decode("utf-8-sig").splitlines()))
    seen, chosen = set(), []
    for r in dec:
        i, d, s = r["id"].strip(), r["decision"].strip().lower(), r["slot"].strip().upper()
        if i in seen: errors.append(f"{i} is listed twice in the decisions file")
        seen.add(i)
        if d not in ("yes", "maybe", "no"): errors.append(f"{i}: decision '{r['decision']}' is not yes/maybe/no")
        if d != "yes": continue
        if i not in cands: errors.append(f"{i}: not found in any candidate file"); continue
        if s not in SLOTS: errors.append(f"{i}: slot '{r['slot']}' is not one of S1-S4")
        chosen.append(dict(cands[i], slot=s))

    by_doc = {}
    for c in chosen: by_doc.setdefault(c["doc"], []).append(c)
    texts = {}
    for d, fl in by_doc.items():
        p = BASE / "manual" / d / "document.txt"
        if not p.exists(): errors.append(f"{d}: {p} not found"); continue
        raw = p.read_bytes(); texts[d] = raw
        t = raw.decode("utf-8")
        slots = sorted(c["slot"] for c in fl)
        if slots != SLOTS: errors.append(f"{d}: slots chosen {slots}, need exactly one each of S1, S2, S3, S4")
        spans = []
        for c in fl:
            if c["new"].strip() == c["site"].strip(): errors.append(f"{c['id']}: proposed change equals the site sentence")
            n = t.count(c["site"])
            if n != 1: errors.append(f"{c['id']}: site sentence found {n} times in {d} (need exactly 1)"); continue
            b0 = raw.find(c["site"].encode("utf-8")); spans.append((b0, b0 + len(c["site"].encode("utf-8")), c["id"]))
            c["anchor_verbatim"] = resolve_anchor(t, c["anchor"])
        spans.sort()
        for (a0, a1, ai), (b0, b1, bi) in zip(spans, spans[1:]):
            if b0 < a1: errors.append(f"{d}: {ai} and {bi} touch the same sentence (overlapping site text)")
        for c in fl:
            for o in fl:
                av = o.get("anchor_verbatim")
                if o is not c and av and av != "SAME" and (c["site"] in av or av in c["site"]):
                    errors.append(f"{d}: {c['id']} changes the sentence that {o['id']} uses as its anchor")
        anchors = {}
        for c in fl:
            av = c.get("anchor_verbatim")
            if av and av != "SAME": anchors.setdefault(av, []).append(c["id"])
        errors += [f"{d}: {' and '.join(ids)} use the same anchor sentence" for ids in anchors.values() if len(ids) > 1]

    errors += [f"{d}: no new name in the name map" for d in sorted(by_doc) if d not in names]
    targets = [out / "flawed" / names.get(d, d) / "document.txt" for d in by_doc] + [out / n for n in
               ("answer_key_study.json", "answer_key_study.sha256", "answer_key_study_meta.json")]
    errors += [f"output already exists, refusing to overwrite: {t}" for t in targets if t.exists()]
    if not chosen: errors.append("no rows with decision = yes")
    if errors:
        print("REFUSED - nothing written:"); [print("  -", e) for e in errors]; sys.exit(1)

    key, flawed = [], {}
    for d in sorted(by_doc):
        raw, t = texts[d], texts[d].decode("utf-8")
        fl = sorted(by_doc[d], key=lambda c: raw.find(c["site"].encode("utf-8")))
        parts, pos = [], 0
        for c in fl:
            b0 = raw.find(c["site"].encode("utf-8"))
            parts += [raw[pos:b0], c["new"].encode("utf-8")]; pos = b0 + len(c["site"].encode("utf-8"))
        new = b"".join(parts + [raw[pos:]])
        back = new                                                   # byte-for-byte proof: undo every change, must give the clean bytes
        for c in fl: back = back.replace(c["new"].encode("utf-8"), c["site"].encode("utf-8"), 1)
        assert back == raw, f"{d}: text outside the site sentences changed"
        assert len(new) - len(raw) == sum(len(c["new"].encode()) - len(c["site"].encode()) for c in fl)
        flawed[names[d]] = new
        for c in sorted(fl, key=lambda c: c["slot"]):
            av = c.get("anchor_verbatim")
            key.append(dict(doc=names[d], id=c["id"], slot=c["slot"], type=c["type"],
                            site_sentence=c["site"], new_sentence=c["new"],
                            # "same sentence" rows: the scorer matches against the flawed sentence (new_sentence), not the clean site
                            anchor=c["new"] if av == "SAME" else (av or c["anchor"]),
                            anchor_same_sentence=(av == "SAME"), anchor_note=c["anchor"] if av == "SAME" else "",
                            anchor_verbatim=bool(av),
                            site_section=section_of(t, c["site"]),
                            anchor_section=section_of(t, c["site"]) if av == "SAME" else (section_of(t, av) if av else None),
                            clean_sha256=sha(raw), flawed_sha256=sha(new)))

    for d, b in flawed.items():
        (out / "flawed" / d).mkdir(parents=True, exist_ok=True); (out / "flawed" / d / "document.txt").write_bytes(b)
    blob = json.dumps(key, ensure_ascii=False, indent=1)
    (out / "answer_key_study.json").write_bytes(blob.encode("utf-8"))   # LF kept, so sha256sum of the file = stored hash
    # (pilot used write_text, which on Windows saved CRLF: its stored hash matches the LF text, not the file bytes)
    (out / "answer_key_study.sha256").write_text(sha(blob.encode("utf-8")) + "\n")
    (out / "answer_key_study_meta.json").write_text(json.dumps(dict(
        built_at=dt.datetime.now().isoformat(timespec="seconds"), sha256=sha(blob.encode("utf-8")),
        decisions_file=str(Path(args.decisions).resolve()), decisions_sha256=sha(dec_bytes),
        name_map_file=str(Path(args.name_map).resolve()), name_map_sha256=sha(Path(args.name_map).read_bytes()),
        candidate_files=[f.name for f in files], documents=sorted(flawed), flaws=len(key),
        method="site sentences replaced in the raw bytes of corpus_main/manual/<doc>/document.txt; all other bytes unchanged (checked)"),
        indent=1), encoding="utf-8")
    print(f"OK: {len(flawed)} documents, {len(key)} flaws -> {out}")
    print("answer_key_study.sha256:", sha(blob.encode("utf-8")))

if __name__ == "__main__":
    main()
