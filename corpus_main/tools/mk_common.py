# mk_common.py: shared helpers for the mk_busNN.py scripts: write one clean document and its audit file.
# Record only: do not re-run. The output path in mk_common.py is the original project folder, not this copy.
import json, hashlib, re
from pathlib import Path
MAN = Path(r"d:/Documents/UNI-Year 5/Research_Proj_Code/corpus_main/manual")
def rel(inputs, relation, tol, *sentences): return {"inputs": inputs, "relation": relation, "tolerance": tol, "sentences": list(sentences)}
def kf(name, value, unit, note=None): return {"name": name, "value": value, "unit": unit, **({"note": note} if note else {})}
def sha16(t): return hashlib.sha256(t.encode("utf-8")).hexdigest()[:16]
def write_doc(d, text, relations, real_issues, removed, facts, hooks):
    base = MAN / d; base.mkdir(parents=True, exist_ok=True)
    text = text.strip() + "\n"
    (base / "document.txt").write_text(text, encoding="utf-8")
    (base / "meta.json").write_text(json.dumps({"relations": relations, "real_issues": real_issues, "removed_identifiers": removed}, ensure_ascii=False, indent=1), encoding="utf-8")
    (base / "facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")
    (base / "hooks.json").write_text(json.dumps(hooks, ensure_ascii=False, indent=1), encoding="utf-8")
    print(d, "written | text_sha", sha16(text.strip()), "|", len(text.split()), "words")
def write_audit(d, version, checked, inconsistencies=()):
    t = (MAN / d / "document.txt").read_text(encoding="utf-8").strip()
    (MAN / d / "audit.json").write_text(json.dumps({"text_sha": sha16(t), "version": version,
        "auditor": "claude-opus-5-5 (Claude Code research session), separate pass after drafting, AUDIT_PROMPT instructions",
        "inconsistencies": list(inconsistencies), "checked": checked}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(d, "audit.json written for text_sha", sha16(t))
