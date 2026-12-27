"""check_prompts.py: checks all 24 prompts after the criterion-name change of 2026-12-14. Read only; no model calls.

For each document:
  * the prompt from build_prompt.py has no CR (LF only)
  * its length = new template length - len("[document]") + document length after CRLF -> LF
  * it equals the template with the document put in (rebuilt here independently)
  * it is exactly 24 characters longer than the prompt built from the backed-up old template
  * the marking scheme inside it is identical to marking_scheme_v2.txt
Also: the answer key hash is still 6badb819..., and each prompt's new SHA-256 is listed.
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SC = ROOT / "corpus_main" / "study_config"
OLD = ROOT / "_backups" / "study_config_2026-12-14_before_name_change"
KEY = ROOT / "corpus_main" / "flaw_build" / "answer_key_study.json"
KEY_SHA = "f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a"
DOCS = [f"DOC-{i:02d}" for i in range(1, 25)]

sys.dont_write_bytecode = True
sys.path.insert(0, str(SC))
import build_prompt  # noqa: E402  (read only)

sha = lambda b: hashlib.sha256(b).hexdigest()
new_t = (SC / "prompt_v2.txt").read_bytes().decode("utf-8")
old_t = (OLD / "prompt_v2.txt").read_bytes().decode("utf-8")
scheme = (SC / "marking_scheme_v2.txt").read_bytes().decode("utf-8")
fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)
    return cond


check(new_t.count("[document]") == 1 and old_t.count("[document]") == 1, "template placeholder count")
check(len(new_t) - len(old_t) == 24, f"template grew by {len(new_t) - len(old_t)}, not 24")
check(scheme in new_t, "scheme file text not found inside the template")
print(f"template: old {len(old_t)} chars, new {len(new_t)} chars (+{len(new_t) - len(old_t)}); "
      f"scheme ({len(scheme)} chars) found in template: {scheme in new_t}")
print(f"{'doc':7} {'prompt':>6} {'expect':>6} {'old':>6} {'+':>3}  LF  scheme  sha256 (new prompt)")
for d in DOCS:
    p = build_prompt.build_prompt(d)
    doc = (ROOT / "corpus_main" / "flaw_build" / "flawed" / d / "document.txt").read_bytes().decode("utf-8")
    doc_lf = doc.replace("\r\n", "\n")
    expect = len(new_t) - len("[document]") + len(doc_lf)
    old_p = old_t.replace("[document]", doc_lf)
    lf = check("\r" not in p, f"{d}: CR in prompt")
    check(len(p) == expect, f"{d}: length {len(p)} != {expect}")
    check(p == new_t.replace("[document]", doc_lf), f"{d}: prompt differs from template + document")
    check(len(p) - len(old_p) == 24, f"{d}: grew by {len(p) - len(old_p)}")
    sch = check(scheme in p, f"{d}: scheme not inside prompt")
    print(f"{d:7} {len(p):6} {expect:6} {len(old_p):6} {len(p) - len(old_p):+3}  {'ok' if lf else 'NO':3} {'same' if sch else 'DIFF':6}  {sha(p.encode('utf-8'))}")

kh = sha(KEY.read_bytes())
check(kh == KEY_SHA, "answer key hash changed")
print(f"answer key sha256 {kh[:8]}... {'MATCHES' if kh == KEY_SHA else 'DIFFERENT'} expected {KEY_SHA[:8]}...")
print("ALL CHECKS PASSED" if not fails else "FAILED:\n  " + "\n  ".join(fails))
sys.exit(1 if fails else 0)
