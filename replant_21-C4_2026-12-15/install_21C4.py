"""install_21C4.py (2026-12-15): install the new key and new DOC-17 (approved by the user 2026-12-15).
No model calls, no network, does not read .env. Stops at the first failed check.
Writes: a new backup folder, the old key as a dated copy in flaw_build/old_names/before_21-C4_2026-12-15/,
the live key (+ .sha256, meta), live flawed/DOC-17/document.txt, flaw_build/prompt_hashes_2026-12-15.csv,
and ONE value in pilot5_english_free/run_config.json (answer_key_sha256)."""
import csv, difflib, hashlib, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(r"d:/Documents/UNI-Year 5/Research_Proj_Code"); CM = ROOT / "corpus_main"; FB = CM / "flaw_build"
ST = ROOT / "replant_21-C4_2026-12-15"; SFB = ST / "flaw_build"
BK = ROOT / "_backups" / "install_21-C4_2026-12-15"; OLDC = FB / "old_names" / "before_21-C4_2026-12-15"
RC = ROOT / "pilot5_english_free" / "run_config.json"; RP = ROOT / "pilot5_english_free" / "run_pilot.py"; BP = CM / "study_config" / "build_prompt.py"
OLD_K = "6badb81926a4af3c56b8779c3f741267ff397b35df85a1cee3f5be654b1e499d"
NEW_K = "f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a"
DOCS = [f"DOC-{i:02d}" for i in range(1, 25)]
sha = lambda b: hashlib.sha256(b).hexdigest(); fsha = lambda p: sha(Path(p).read_bytes())
log = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)
def check(name, ok, detail=""):
    say(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    if not ok:
        (ST / "install_report.txt").write_text("\n".join(log) + "\nSTOPPED at the failed check above.\n", encoding="utf-8")
        raise SystemExit(f"STOP: {name}")
def prompt(d):
    r = subprocess.run([sys.executable, "-B", str(BP), d], capture_output=True)
    check(f"live build_prompt.py builds {d}", r.returncode == 0, r.stderr.decode()[-200:]); return r.stdout

say("== 0. pre-checks")
check("live key is 6badb819", fsha(FB / "answer_key_study.json") == OLD_K)
check("live DOC-17 is 69cd1d40", fsha(FB / "flawed/DOC-17/document.txt").startswith("69cd1d40"))
check("run_pilot.py f4722ac7", fsha(RP).startswith("f4722ac7")); check("build_prompt.py 59eb6dc3", fsha(BP).startswith("59eb6dc3"))
rc_old = RC.read_bytes(); check("run_config.json 3a9c0df8", sha(rc_old).startswith("3a9c0df8"))
check("run_config.json holds the old key hash exactly once (and nowhere the new one)", rc_old.count(OLD_K.encode()) == 1 and NEW_K.encode() not in rc_old)
new_key = (SFB / "answer_key_study_2026-12-15.json").read_bytes(); new17 = (SFB / "flawed/DOC-17/document.txt").read_bytes()
check("staged key is f20201b5 and matches its .sha256", sha(new_key) == NEW_K == (SFB / "answer_key_study_2026-12-15.sha256").read_text().strip())
import json
check("staged DOC-17 = flawed_sha256 in staged key", all(e["flawed_sha256"] == sha(new17) for e in json.loads(new_key) if e["doc"] == "DOC-17"))
doc_before = {d: fsha(FB / "flawed" / d / "document.txt") for d in DOCS}
for d in DOCS:
    if d != "DOC-17": check(f"staged {d} = live {d}", fsha(SFB / "flawed" / d / "document.txt") == doc_before[d])
p_before = {d: prompt(d) for d in DOCS}
check("live DOC-17 prompt is 5fc6b5e7", sha(p_before["DOC-17"]).startswith("5fc6b5e7"))
check("backup folder and dated old-key folder do not exist yet", not BK.exists() and not OLDC.exists())

say("== 1. backup ->", BK)
(BK / "flawed/DOC-17").mkdir(parents=True)
for n in ("answer_key_study.json", "answer_key_study.sha256", "answer_key_study_meta.json"): shutil.copy2(FB / n, BK / n)
shutil.copy2(FB / "flawed/DOC-17/document.txt", BK / "flawed/DOC-17/document.txt")
(BK / "DOC-17_prompt_before.txt").write_bytes(p_before["DOC-17"])
with open(BK / "prompt_hashes_24_before.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["doc", "prompt_sha256", "document_sha256"]); [w.writerow([d, sha(p_before[d]), doc_before[d]]) for d in DOCS]
shutil.copy2(ROOT / "names_check_2026-12-14/check_prompts_stdout.txt", BK / "check_prompts_stdout_2026-12-14.txt")
shutil.copy2(RC, BK / "run_config.json"); (BK / "run_config.json.sha256").write_text(sha(rc_old) + "  run_config.json\n", encoding="utf-8")
man = [f"{fsha(p)}  {p.relative_to(BK).as_posix()}" for p in sorted(BK.rglob("*")) if p.is_file()]
(BK / "MANIFEST.sha256").write_text("\n".join(man) + "\n", encoding="utf-8")
check("backup key/DOC-17/run_config identical to live", fsha(BK / "answer_key_study.json") == OLD_K and fsha(BK / "flawed/DOC-17/document.txt") == doc_before["DOC-17"] and fsha(BK / "run_config.json") == sha(rc_old))

say("== 2. old key kept as dated copy ->", OLDC)
OLDC.mkdir(parents=True)
for n in ("answer_key_study.json", "answer_key_study.sha256", "answer_key_study_meta.json"): shutil.copy2(FB / n, OLDC / n)
check("dated old key = 6badb819", fsha(OLDC / "answer_key_study.json") == OLD_K)

say("== 3. install")
(FB / "answer_key_study.json").write_bytes(new_key)
shutil.copy2(SFB / "answer_key_study_2026-12-15.sha256", FB / "answer_key_study.sha256")
shutil.copy2(SFB / "answer_key_study_2026-12-15_meta.json", FB / "answer_key_study_meta.json")
(FB / "flawed/DOC-17/document.txt").write_bytes(new17)
rc_new = rc_old.replace(OLD_K.encode(), NEW_K.encode(), 1)
RC.write_bytes(rc_new)
a, b = rc_old.decode("utf-8").splitlines(), rc_new.decode("utf-8").splitlines()
d = [x for x in difflib.unified_diff(a, b, "run_config.json (before)", "run_config.json (after)", n=0, lineterm="")]
say("\n".join(d))
changed = [(i, x, y) for i, (x, y) in enumerate(zip(a, b), 1) if x != y]
check("run_config.json: exactly one line differs, only the hash value, same length and line count",
      len(a) == len(b) and len(changed) == 1 and changed[0][1].replace(OLD_K, NEW_K) == changed[0][2] and len(rc_old) == len(rc_new), f"line {changed[0][0] if changed else '-'}")
json.loads(rc_new)

say("== 4. checks on the live files")
check("live key = f20201b5", fsha(FB / "answer_key_study.json") == NEW_K)
check("live .sha256 file = live key", (FB / "answer_key_study.sha256").read_text().strip() == NEW_K)
check("live meta sha256 field = live key", json.loads((FB / "answer_key_study_meta.json").read_text(encoding="utf-8"))["sha256"] == NEW_K)
check("live DOC-17 = staged DOC-17", fsha(FB / "flawed/DOC-17/document.txt") == sha(new17), sha(new17)[:16])
check("run_pilot.py unchanged (f4722ac7)", fsha(RP).startswith("f4722ac7")); check("build_prompt.py unchanged (59eb6dc3)", fsha(BP).startswith("59eb6dc3"))
rows = []
for doc in DOCS:
    pa = prompt(doc); da = fsha(FB / "flawed" / doc / "document.txt")
    rows.append(dict(doc=doc, document_sha256_before=doc_before[doc], document_sha256_after=da,
                     prompt_sha256_before=sha(p_before[doc]), prompt_sha256_after=sha(pa)))
for r in rows:
    if r["doc"] != "DOC-17":
        check(f"{r['doc']} document and prompt unchanged", r["document_sha256_before"] == r["document_sha256_after"] and r["prompt_sha256_before"] == r["prompt_sha256_after"])
r17 = rows[16]
check("live DOC-17 prompt = c665a7b4", r17["prompt_sha256_after"].startswith("c665a7b4"), r17["prompt_sha256_after"])
staged = {r["doc"]: r["prompt_sha256_after"] for r in csv.DictReader(open(ST / "prompt_hashes.csv", encoding="utf-8"))}
check("all 24 live prompt hashes = the ones built in the staging folder", all(staged[r["doc"]] == r["prompt_sha256_after"] for r in rows))
with open(FB / "prompt_hashes_2026-12-15.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
say("  saved 24-prompt hash list:", FB / "prompt_hashes_2026-12-15.csv")
for r in rows: say(f"  {r['doc']}  doc {r['document_sha256_before'][:12]} -> {r['document_sha256_after'][:12]}   prompt {r['prompt_sha256_before'][:12]} -> {r['prompt_sha256_after'][:12]}")
# runner's own read-only functions (no keys, no network): key hash vs run_config, and prompt building
sys.dont_write_bytecode = True; sys.path.insert(0, str(ROOT / "pilot5_english_free")); import run_pilot as rp
ok, h = rp.key_hash_ok(); check("run_pilot.key_hash_ok() with the new run_config", ok, h[:16])
bp = rp.load_build_prompt()
check("run_pilot.load_build_prompt() builds all 24 = the hashes above", all(sha(bp(d).encode("utf-8")) == r["prompt_sha256_after"] for d, r in zip(DOCS, rows)))
say("  run_config.json sha256 now:", fsha(RC))
say("ALL CHECKS PASSED")
(ST / "install_report.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
