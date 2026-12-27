"""plant_21C4.py (2026-12-15): retire 21-C3 and plant 21-C4 in DOC-17 (BUS-21). Approved by the user 2026-12-15.
No model calls. Does not read .env. Writes ONLY: a new backup folder and new files inside this folder.
The live key, live flawed docs, study_config, run_pilot.py and run_config.json are read, never written.
Stops at the first failed check (SystemExit) and writes nothing further.

Output in this folder:
  flaw_build/flawed/DOC-01..24/document.txt   23 byte-identical copies + the new DOC-17
  flaw_build/answer_key_study_2026-12-15.json (+ .sha256, _meta.json)
  study_config/  byte-identical copies of build_prompt.py, prompt_v2.txt, marking_scheme_v2.txt
                 (build_prompt.py reads ../flaw_build/flawed, so the copy builds prompts from the new DOC-17)
  prompt_hashes.csv, hashes_before_after.csv, report.txt"""
import csv, datetime as dt, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(r"d:/Documents/UNI-Year 5/Research_Proj_Code"); CM = ROOT / "corpus_main"; FB = CM / "flaw_build"
HERE = Path(__file__).resolve().parent; BK = ROOT / "_backups" / "flaw_build_2026-12-15_before_21-C4"
DOCS = [f"DOC-{i:02d}" for i in range(1, 25)]
OLD_KEY, BP, RP, RC = "6badb819", "59eb6dc3", "f4722ac7", "3a9c0df8"
C3_SITE = "A key beauty brand left us during the year, and the launch of a new major beauty brand was delayed until shortly before year end."
C3_NEW = "A key beauty brand left us during the year, and the launch of a new major beauty brand was cancelled."
C4_SITE = "We met all of our credit facility's financial covenants at year end."
C4_NEW = "We did not meet all of our credit facility's financial covenants at year end."
C4_ANCHOR = "We expect to stay within them over the next 12 months."
sha = lambda b: hashlib.sha256(b).hexdigest()
log = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)
def check(name, ok, detail=""):
    say(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    if not ok:
        (HERE / "report.txt").write_text("\n".join(log) + "\nSTOPPED at the failed check above.\n", encoding="utf-8")
        raise SystemExit(f"STOP: {name} failed")
def fsha(p): return sha(Path(p).read_bytes())
live_doc = lambda d: FB / "flawed" / d / "document.txt"
GUARD = {"live key": FB / "answer_key_study.json", "live key .sha256": FB / "answer_key_study.sha256",
         "live key meta": FB / "answer_key_study_meta.json", "run_pilot.py": ROOT / "pilot5_english_free" / "run_pilot.py",
         "run_config.json": ROOT / "pilot5_english_free" / "run_config.json",
         "build_prompt.py": CM / "study_config" / "build_prompt.py", "prompt_v2.txt": CM / "study_config" / "prompt_v2.txt",
         "marking_scheme_v2.txt": CM / "study_config" / "marking_scheme_v2.txt",
         **{f"live flawed {d}": live_doc(d) for d in DOCS}}
before = {k: fsha(p) for k, p in GUARD.items()}

# ---------- A. pre-checks ----------
say("== A. pre-checks")
check("live key hash starts 6badb819", before["live key"].startswith(OLD_KEY), before["live key"])
check("live .sha256 file matches key", (FB / "answer_key_study.sha256").read_text().strip() == before["live key"])
check("build_prompt.py starts 59eb6dc3", before["build_prompt.py"].startswith(BP))
check("run_pilot.py starts f4722ac7", before["run_pilot.py"].startswith(RP))
check("run_config.json starts 3a9c0df8", before["run_config.json"].startswith(RC))
key_bytes = (FB / "answer_key_study.json").read_bytes(); key = json.loads(key_bytes)
check("key re-serialises byte for byte (json.dumps ensure_ascii=False, indent=1)",
      json.dumps(key, ensure_ascii=False, indent=1).encode("utf-8") == key_bytes)
k17 = [e for e in key if e["doc"] == "DOC-17"]
check("DOC-17 has 21-D2, 21-L1, 21-C3, 21-W1", [e["id"] for e in k17] == ["21-D2", "21-L1", "21-C3", "21-W1"])
old17 = live_doc("DOC-17").read_bytes(); clean = (CM / "manual" / "BUS-21" / "document.txt").read_bytes()
check("live DOC-17 hash = key flawed_sha256", all(e["flawed_sha256"] == sha(old17) for e in k17), sha(old17)[:16])
check("clean BUS-21 hash = key clean_sha256", all(e["clean_sha256"] == sha(clean) for e in k17), sha(clean)[:16])

# ---------- B. backup (new folder; refuses to overwrite) ----------
say("== B. backup ->", BK)
check("backup folder does not exist yet", not BK.exists())
(BK / "flawed" / "DOC-17").mkdir(parents=True)
for n in ("answer_key_study.json", "answer_key_study.sha256", "answer_key_study_meta.json"): shutil.copy2(FB / n, BK / n)
shutil.copy2(live_doc("DOC-17"), BK / "flawed" / "DOC-17" / "document.txt")
man = [f"{fsha(p)}  {p.relative_to(BK).as_posix()}" for p in sorted(BK.rglob("*")) if p.is_file()]
(BK / "MANIFEST.sha256").write_text("\n".join(man) + "\n", encoding="utf-8")
(BK / "all_24_flawed_before.sha256").write_text("\n".join(f"{before[f'live flawed {d}']}  {d}/document.txt" for d in DOCS) + "\n", encoding="utf-8")
for ln in man:
    h, rel = ln.split("  ", 1); src = {"answer_key_study.json": FB / "answer_key_study.json", "answer_key_study.sha256": FB / "answer_key_study.sha256",
        "answer_key_study_meta.json": FB / "answer_key_study_meta.json", "flawed/DOC-17/document.txt": live_doc("DOC-17")}[rel]
    check(f"backup copy identical: {rel}", h == fsha(src))

# ---------- C. new DOC-17 ----------
say("== C. new DOC-17")
for s, n in ((C3_NEW, 1), (C3_SITE, 0), (C4_SITE, 1), (C4_NEW, 0), (C4_ANCHOR, 1)):
    check(f"live DOC-17 has {n}x: {s[:60]}", old17.count(s.encode()) == n)
new17 = old17.replace(C3_NEW.encode(), C3_SITE.encode(), 1).replace(C4_SITE.encode(), C4_NEW.encode(), 1)
keep = [e for e in k17 if e["id"] != "21-C3"]
indep = clean
for e in keep + [dict(site_sentence=C4_SITE, new_sentence=C4_NEW)]:
    check(f"clean BUS-21 has site once: {e['site_sentence'][:50]}", indep.count(e["site_sentence"].encode()) == 1)
    indep = indep.replace(e["site_sentence"].encode(), e["new_sentence"].encode(), 1)
check("new DOC-17 = clean BUS-21 + the 4 flaws (built two ways, byte-identical)", new17 == indep)
back = new17
for e in keep + [dict(site_sentence=C4_SITE, new_sentence=C4_NEW)]: back = back.replace(e["new_sentence"].encode(), e["site_sentence"].encode(), 1)
check("undo all 4 flaws gives the clean bytes", back == clean)
check("CRLF kept (same line endings as before)", new17.count(b"\r\n") == old17.count(b"\r\n") and new17.count(b"\n") == old17.count(b"\n"))
split = lambda b: re.split(r"(?<=[.!?])\s+(?=[A-Z])", re.sub(r"\s+", " ", b.decode("utf-8")))
o, n = split(old17), split(new17)
diff = [(i + 1, a, b) for i, (a, b) in enumerate(zip(o, n)) if a != b]
check("same number of sentences", len(o) == len(n))
check("exactly 2 sentences differ: the 21-C3 site and the 21-C4 site", len(diff) == 2 and {d[2] for d in diff} == {C3_SITE, C4_NEW}, str([d[0] for d in diff]))
for e in keep: check(f"{e['id']} new sentence still once in new DOC-17", new17.count(e["new_sentence"].encode()) == 1)
for e in keep:
    if not e["anchor_same_sentence"]: check(f"{e['id']} anchor still once in new DOC-17", new17.count(e["anchor"].encode()) == 1)
check("anchor 46 unchanged, once", new17.count(C4_ANCHOR.encode()) == 1 and (C4_SITE.encode() not in new17))
check("21-C4 new sentence right before anchor", (C4_NEW + " " + C4_ANCHOR).encode() in new17)
for w in ("covenant", "credit facilit", "complian"):
    hits = [s for s in n if w in s.lower()]
    say(f"  new DOC-17 sentences with '{w}':", hits)

# ---------- D. new key ----------
say("== D. new key")
c4 = dict(doc="DOC-17", id="21-C4", slot="S3", type="evidence reversed (conclusion no longer supported)",
          site_sentence=C4_SITE, new_sentence=C4_NEW, anchor=C4_ANCHOR, anchor_same_sentence=False, anchor_note="",
          anchor_verbatim=True, site_section=5, anchor_section=5, clean_sha256=sha(clean), flawed_sha256=sha(new17))
check("21-C4 has the same fields in the same order as 21-C3", list(c4) == list(next(e for e in k17 if e["id"] == "21-C3")))
newkey = []
for e in key:
    if e["id"] == "21-C3": newkey.append(c4)
    elif e["doc"] == "DOC-17": newkey.append({**e, "flawed_sha256": sha(new17)})
    else: newkey.append(e)
check("96 flaws", len(newkey) == 96)
check("4 flaws per document, 24 documents", sorted({d: sum(e["doc"] == d for e in newkey) for d in DOCS}.values()) == [4] * 24 and {e["doc"] for e in newkey} == set(DOCS))
check("ids unique; 21-C3 gone; 21-C4 present once", len({e["id"] for e in newkey}) == 96 and not any(e["id"] == "21-C3" for e in newkey) and sum(e["id"] == "21-C4" for e in newkey) == 1)
check("one S1, S2, S3, S4 per document", all(sorted(e["slot"] for e in newkey if e["doc"] == d) == ["S1", "S2", "S3", "S4"] for d in DOCS))
check("same order as old key (21-C4 in 21-C3's place)", [e["id"] for e in newkey] == [("21-C4" if e["id"] == "21-C3" else e["id"]) for e in key])
check("the 92 entries of the other 23 docs are identical", [e for e in newkey if e["doc"] != "DOC-17"] == [e for e in key if e["doc"] != "DOC-17"])
check("21-D2, 21-L1, 21-W1 identical except flawed_sha256",
      all({**a, "flawed_sha256": None} == {**b, "flawed_sha256": None} for a, b in zip([e for e in newkey if e["doc"] == "DOC-17" and e["id"] != "21-C4"], keep)))
blob = json.dumps(newkey, ensure_ascii=False, indent=1).encode("utf-8")
check("new key LF only", b"\r" not in blob)
OUT = HERE / "flaw_build"; (OUT / "flawed").mkdir(parents=True, exist_ok=False)
KN = "answer_key_study_2026-12-15"
(OUT / f"{KN}.json").write_bytes(blob)
(OUT / f"{KN}.sha256").write_text(sha(blob) + "\n", encoding="utf-8")
meta = json.loads((FB / "answer_key_study_meta.json").read_text(encoding="utf-8"))
meta.update(built_at=dt.datetime.now().isoformat(timespec="seconds"), sha256=sha(blob),
            change_2026_12_15="21-C3 retired (DOC-17 sentence 31 back to the clean wording); 21-C4 planted (S3, DOC-17 sentence 45, Financial summary; anchor sentence 46 unchanged). Approved by the user 2026-12-15. Built by replant_21-C4_2026-12-15/plant_21C4.py from the 6badb819 key; flawed_sha256 of the 3 other DOC-17 entries updated.",
            previous_key_sha256=before["live key"], previous_key_backup=str(BK))
(OUT / f"{KN}_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
check("written key hash = stored .sha256", fsha(OUT / f"{KN}.json") == (OUT / f"{KN}.sha256").read_text().strip())
say("  old key sha256:", before["live key"]); say("  new key sha256:", sha(blob))

# ---------- E. new flawed folder (23 copies + new DOC-17) ----------
say("== E. flawed docs")
for d in DOCS:
    (OUT / "flawed" / d).mkdir()
    if d == "DOC-17": (OUT / "flawed" / d / "document.txt").write_bytes(new17)
    else: shutil.copy2(live_doc(d), OUT / "flawed" / d / "document.txt")
rows = []
for d in DOCS:
    a, b = before[f"live flawed {d}"], fsha(OUT / "flawed" / d / "document.txt")
    rows.append(dict(doc=d, before=a, after=b, changed=a != b))
check("only DOC-17 differs among the 24 docs", [r["doc"] for r in rows if r["changed"]] == ["DOC-17"])
check("new DOC-17 hash = key flawed_sha256", fsha(OUT / "flawed" / "DOC-17" / "document.txt") == sha(new17))

# ---------- F/G. prompts: live builder (old) vs byte-identical copy reading the new folder (new) ----------
say("== F. prompts")
SC = HERE / "study_config"; SC.mkdir()
for nm in ("build_prompt.py", "prompt_v2.txt", "marking_scheme_v2.txt"): shutil.copy2(CM / "study_config" / nm, SC / nm)
for nm in ("build_prompt.py", "prompt_v2.txt", "marking_scheme_v2.txt"):
    check(f"copy identical: {nm}", fsha(SC / nm) == before[nm])
def build(folder, d):
    r = subprocess.run([sys.executable, "-B", str(folder / "build_prompt.py"), d], capture_output=True)
    if r.returncode: check(f"build {d} in {folder}", False, r.stderr.decode()[-300:])
    return r.stdout
template = (SC / "prompt_v2.txt").read_bytes().decode("utf-8"); scheme = (SC / "marking_scheme_v2.txt").read_bytes().decode("utf-8")
prow = []
for d in DOCS:
    po, pn = build(CM / "study_config", d), build(SC, d)
    txt = pn.decode("utf-8"); doc_lf = (OUT / "flawed" / d / "document.txt").read_bytes().decode("utf-8").replace("\r\n", "\n")
    ok = ("\r" not in txt) and txt == template.replace("[document]", doc_lf, 1) and scheme in txt
    prow.append(dict(doc=d, prompt_sha256_before=sha(po), prompt_sha256_after=sha(pn), changed=sha(po) != sha(pn),
                     chars_before=len(po.decode("utf-8")), chars_after=len(txt), lf_template_scheme_ok=ok))
    check(f"{d} prompt LF only, = template + document, scheme inside", ok)
check("only the DOC-17 prompt hash changed", [r["doc"] for r in prow if r["changed"]] == ["DOC-17"])
rep = subprocess.run([sys.executable, "-B", str(SC / "build_prompt.py"), "--report"], capture_output=True, text=True)
say(rep.stdout.strip()); check("build_prompt --report (new folder): 24 filled, scheme identical",
                               rep.stdout.count(" filled") == 24 and "identical" in rep.stdout and "PROBLEM" not in rep.stdout)
with open(HERE / "prompt_hashes.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(prow[0])); w.writeheader(); w.writerows(prow)
for r in prow: say(f"  {r['doc']}  {r['prompt_sha256_before'][:16]}  ->  {r['prompt_sha256_after'][:16]}  {'CHANGED' if r['changed'] else 'same'}  ({r['chars_before']} -> {r['chars_after']} chars)")

# ---------- H. nothing live changed ----------
say("== H. live files unchanged")
after = {k: fsha(p) for k, p in GUARD.items()}
for k in GUARD: check(f"unchanged: {k}", before[k] == after[k], after[k][:16])
with open(HERE / "hashes_before_after.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["file", "live_before", "live_after", "new_folder"])
    for k in GUARD:
        nf = ""
        if k.startswith("live flawed "): nf = fsha(OUT / "flawed" / k[12:] / "document.txt")
        elif k == "live key": nf = sha(blob)
        elif k in ("build_prompt.py", "prompt_v2.txt", "marking_scheme_v2.txt"): nf = fsha(SC / k)
        w.writerow([k, before[k], after[k], nf])
say("ALL CHECKS PASSED")
(HERE / "report.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
