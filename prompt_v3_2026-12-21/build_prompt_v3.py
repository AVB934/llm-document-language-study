"""build_prompt_v3.py: print the final prompt_v3 prompt for one flawed document. Calls no model, writes no file.

Usage:
  python build_prompt_v3.py DOC-01      print the prompt for DOC-01
  python build_prompt_v3.py --report    for all documents in corpus_main/flaw_build/flawed/: prompt length, sha256 of
                                        the built prompt, any unfilled placeholder; whether the marking scheme inside
                                        prompt_v3.txt is identical to marking_scheme_v3.txt; anything copyable in it

Same rules as corpus_main/study_config/build_prompt.py (not changed): prompt_v3.txt with its one placeholder
[document] replaced by flaw_build/flawed/<DOC>/document.txt; the document's CRLF become LF in the prompt only;
files read as UTF-8 bytes, nothing else changed. The documents and study_config are only read.
rev1 (2026-12-21): the scheme is marking_scheme_v3.txt (= v2 without the sentence about adding a total).
"""
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TEMPLATE = HERE / "prompt_v3.txt"
SCHEME = HERE / "marking_scheme_v3.txt"
FLAWED = ROOT / "corpus_main" / "flaw_build" / "flawed"
PLACEHOLDER = "[document]"


def read_text(path):
    return path.read_bytes().decode("utf-8")  # bytes as saved: no newline translation


def build_prompt(doc):
    template = read_text(TEMPLATE)
    n = template.count(PLACEHOLDER)
    if n != 1:
        raise SystemExit(f"prompt_v3.txt has {n} copies of {PLACEHOLDER}, expected exactly 1")
    doc_path = FLAWED / doc / "document.txt"
    if not doc_path.is_file():
        raise SystemExit(f"no such document: {doc_path}")
    document = read_text(doc_path)
    if PLACEHOLDER in document:
        raise SystemExit(f"{doc} itself contains the text {PLACEHOLDER}; cannot check the fill")
    document = document.replace("\r\n", "\n")  # LF line endings in the prompt only; the file is not changed
    prompt = template.replace(PLACEHOLDER, document, 1)
    if PLACEHOLDER in prompt:
        raise SystemExit(f"{doc}: placeholder left unfilled")
    if "\r" in prompt:
        raise SystemExit(f"{doc}: carriage-return character left in the prompt")
    return prompt


def check_scheme():
    """Return (identical, message). The scheme in the prompt is the text after 'Marking scheme:'
    and before the blank line and 'Overview:' (plus the scheme file's one final newline)."""
    template = read_text(TEMPLATE)
    scheme = read_text(SCHEME)
    start_mark, end_mark = "Marking scheme:\n", "\n\nOverview:"
    if template.count(start_mark) != 1 or template.count(end_mark) != 1:
        return False, "could not find exactly one 'Marking scheme:' and one 'Overview:' in prompt_v3.txt"
    start = template.index(start_mark) + len(start_mark)
    inside = template[start:template.index(end_mark)] + "\n"
    if inside == scheme:
        return True, f"identical ({len(scheme)} characters)"
    return False, "different"


def check_template():
    """List anything in prompt_v3.txt (placeholder aside) that a model could copy as a layout: square brackets,
    braces, angle brackets, 'N/4'-like patterns, code fences, a JSON key-value example, 'Score:' or 'Problems:' lines."""
    rest = read_text(TEMPLATE).replace(PLACEHOLDER, "")
    found = [m.group(0) for m in re.finditer(r".{0,15}[\[\]{}<>].{0,15}", rest)]
    found += [m.group(0) for m in re.finditer(r".{0,15}[0-9N]\s*/\s*[0-9].{0,15}", rest)]
    found += ["```"] * ("```" in rest) + ['":'] * ('":' in rest)
    found += re.findall(r"(?m)^(?:Score|Problems)\s*:.*$", rest)
    return found


def report():
    docs = sorted(p.name for p in FLAWED.iterdir() if (p / "document.txt").is_file())
    print(f"{'doc':8} {'prompt chars':>12}  sha256 of built prompt")
    for doc in docs:
        try:
            prompt = build_prompt(doc)
            print(f"{doc:8} {len(prompt):>12}  {hashlib.sha256(prompt.encode('utf-8')).hexdigest()}")
        except SystemExit as e:
            print(f"{doc:8} {'-':>12}  PROBLEM: {e}")
    print(f"{len(docs)} documents")
    print("Marking scheme in prompt_v3.txt vs marking_scheme_v3.txt:", check_scheme()[1])
    print("Copyable layout in prompt_v3.txt:", check_template() or "none")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--report":
        report()
    else:
        sys.stdout.buffer.write(build_prompt(sys.argv[1]).encode("utf-8"))
