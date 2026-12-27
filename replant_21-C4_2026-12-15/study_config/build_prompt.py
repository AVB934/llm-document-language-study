"""build_prompt.py: print the final prompt for one flawed document. Calls no model.

Usage:
  python build_prompt.py DOC-01      print the prompt for DOC-01
  python build_prompt.py --report    for all documents in flaw_build/flawed/: prompt length in characters,
                                     any unfilled placeholder, and whether the marking scheme inside
                                     prompt_v2.txt is identical to marking_scheme_v2.txt

The prompt is prompt_v2.txt with its one placeholder [document] replaced by the text of
flaw_build/flawed/<DOC>/document.txt. The prompt uses LF line endings throughout: the document's
CRLF line endings are turned into LF in the prompt only (the document file is not changed).
Nothing else is changed: files are read as UTF-8 bytes and the prompt is written out as UTF-8 bytes.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "prompt_v2.txt"
SCHEME = HERE / "marking_scheme_v2.txt"
FLAWED = HERE.parent / "flaw_build" / "flawed"
PLACEHOLDER = "[document]"


def read_text(path):
    return path.read_bytes().decode("utf-8")  # bytes as saved: no newline translation


def build_prompt(doc):
    template = read_text(TEMPLATE)
    n = template.count(PLACEHOLDER)
    if n != 1:
        raise SystemExit(f"prompt_v2.txt has {n} copies of {PLACEHOLDER}, expected exactly 1")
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
    and before the blank line and 'Overview:'."""
    template = read_text(TEMPLATE)
    scheme = read_text(SCHEME)
    start_mark, end_mark = "Marking scheme:\n", "\nOverview:"
    if template.count(start_mark) != 1 or template.count(end_mark) != 1:
        return False, "could not find exactly one 'Marking scheme:' and one 'Overview:' in prompt_v2.txt"
    start = template.index(start_mark) + len(start_mark)
    inside = template[start:template.index(end_mark)]
    if inside == scheme:
        return True, f"identical ({len(scheme)} characters)"
    a, b = inside.split("\n"), scheme.split("\n")
    for i, (x, y) in enumerate(zip(a, b), 1):
        if x != y:
            return False, f"first difference at scheme line {i}:\n  prompt: {x!r}\n  file:   {y!r}"
    return False, f"same lines but different length: prompt {len(a)} lines, file {len(b)} lines"


def report():
    docs = sorted(p.name for p in FLAWED.iterdir() if (p / "document.txt").is_file())
    print(f"{'doc':8} {'prompt chars':>12} {'document chars':>15}  placeholder")
    for doc in docs:
        doc_chars = len(read_text(FLAWED / doc / "document.txt"))
        try:
            prompt = build_prompt(doc)
            print(f"{doc:8} {len(prompt):>12} {doc_chars:>15}  filled")
        except SystemExit as e:
            print(f"{doc:8} {'-':>12} {doc_chars:>15}  PROBLEM: {e}")
    print(f"{len(docs)} documents")
    ok, msg = check_scheme()
    print("Marking scheme in prompt_v2.txt vs marking_scheme_v2.txt:", msg)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--report":
        report()
    else:
        sys.stdout.buffer.write(build_prompt(sys.argv[1]).encode("utf-8"))
