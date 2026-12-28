"""parse_reply_v3b.py (2026-12-27): the reply reader of prompt_v3, with two additions. NOT used by any finished round.

The old reader (prompt_v3_2026-12-21/parse_reply_v3.py) is loaded unchanged (hash-pinned) and runs first. Then:
  1. SPLIT: numbered problems written on ONE line ("1. ... 2. ... 3. ...") are counted one by one. A number starts a new
     problem only if (a) it is exactly the next number in order, (b) it is written "2. " or "2) ", (c) it comes straight
     after the end of a sentence (. ! ? and any closing quote mark or bracket), and (d) no real line already has that number.
     Any other number stays plain text. If the next number is there but fails (c) or (d), nothing is split there and a
     warning asks for a look.
  2. WARNING for a stray ending of the problem list, like "...grew”.”}XXX": JSON signs ({ } or ```) near the end, letters
     glued to the end of the last sentence, or no sentence end at all.
Text is never removed, repaired or guessed. A warning never changes the status, the scores or the count.

parse(text, finish_reason) returns the old reader's dict, with the same keys, plus "warnings" (a list, empty when nothing
is odd). When a list was split, a note says how many problems the old reader counted. Calls no model, reads no key, writes nothing.

Usage:  python -I -B -X utf8 parse_reply_v3b.py FILE [FILE ...]     (prints only)
"""
import hashlib, importlib.util, json, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
OLD_FILE = Path(__file__).resolve().parent.parent / "prompt_v3_2026-12-21" / "parse_reply_v3.py"
OLD_SHA = "be0f14c78082300f8b653493dd4dcaa2d106e3eeb20cf4c88247469821f352c4"
if hashlib.sha256(OLD_FILE.read_bytes()).hexdigest() != OLD_SHA:
    raise SystemExit("STOP: parse_reply_v3.py hash differs from the pinned value; nothing imported")
_s = importlib.util.spec_from_file_location("parse_reply_v3_readonly", OLD_FILE)
OLD = importlib.util.module_from_spec(_s)
_s.loader.exec_module(OLD)
KEYS, SCORE_KEYS = OLD.KEYS, OLD.SCORE_KEYS

CLOSERS = "\"'”’»)]"
SENTENCE_END = re.compile(r"[.!?…][" + re.escape(CLOSERS) + r"]*$")
GAP = re.compile(r"problem numbers are \[([0-9, ]+)\], not 1\.\.")
TAIL = 30


def _marker(k):
    return re.compile(rf"(?<!\S){k}[.)]\s+(?=\S)")


def _cut(text, k, last):
    """Cut text at the markers k, k+1, ... (up to number last, or as far as they run). Returns (pieces, first number not found)."""
    pieces = []
    while last is None or k <= last:
        m = next((m for m in _marker(k).finditer(text) if SENTENCE_END.search(text[:m.start()].rstrip())), None)
        if not m:
            break
        pieces.append(text[:m.start()].strip())
        text, k = text[m.end():], k + 1
    return pieces + [text.strip()], k


def split_problems(desc):
    """Returns (problems, no_problems, issues, notes, warnings)."""
    problems, no_problems, issues, notes = OLD.split_problems(desc)
    issues, notes, warnings = list(issues), list(notes), []
    if not problems:
        return problems, no_problems, issues, notes, warnings
    gap = next((i for i in issues if GAP.match(i)), None)
    numbers = [int(x) for x in GAP.match(gap).group(1).split(",")] if gap else list(range(1, len(problems) + 1))
    if numbers[0] != 1 or any(b <= a for a, b in zip(numbers, numbers[1:])):
        return problems, no_problems, issues, notes, warnings          # numbers out of order: the old "needs a look" stands
    new, complete = [], True
    for i, (n, p) in enumerate(zip(numbers, problems)):
        nxt = numbers[i + 1] if i + 1 < len(numbers) else None
        pieces, k = _cut(p, n + 1, None if nxt is None else nxt - 1)
        new += pieces
        if nxt is not None and k != nxt:
            complete = False
        if _marker(k).search(pieces[-1]):
            warnings.append(f'"{k}." is written inside problem {k - 1} but was not read as a new problem: please look')
    if not complete:                                                   # a number is really missing: keep the old result
        return problems, no_problems, issues, notes, warnings
    if gap:
        issues.remove(gap)
    if len(new) != len(problems):
        notes.append(f"numbered problems on one line: {len(problems)} counted before, {len(new)} now")
    return new, no_problems, issues, notes, warnings


def stray_ending(desc):
    """The reason if the problem list ends oddly, else None. The text itself is never changed."""
    s = desc.strip()
    end = s[-TAIL:]
    if re.search(r"[{}]|```", end):
        why = "JSON signs near the end"
    elif re.search(r"[.!?…][" + re.escape(CLOSERS) + r"]+\w+$", s) or re.search(r"[.!?…][A-Z]{2,}$", s):
        why = "letters glued to the end of the last sentence"
    elif not SENTENCE_END.search(s) and not re.search(r"[.!?…]?[" + re.escape(CLOSERS) + r"]$", s):
        why = "the last sentence has no end"
    else:
        return None
    return f"stray ending ({why}); the list may be incomplete: ...{end}"


def parse(text, finish_reason=None):
    out = OLD.parse(text, finish_reason)
    out["warnings"] = []
    if not isinstance(text, str) or not (out["problems"] or out["no_problems"]):
        return out
    desc = json.loads(text.strip())["flaw_description"]                # the old reader has already read this JSON
    problems, no_problems, issues, notes, warnings = split_problems(desc)
    old_issues, old_notes = OLD.split_problems(desc)[2:]
    keep = out["issues"][:len(out["issues"]) - len(old_issues)]        # the issues that are not about the list
    out["issues"] = keep + issues
    out["notes"] = out["notes"][:len(out["notes"]) - len(old_notes)] + notes
    out["problems"], out["n_problems"] = problems, len(problems)
    out["status"] = "ok" if not out["issues"] else "needs a look"
    out["warnings"] = warnings
    if not no_problems:
        stray = stray_ending(desc)
        if stray:
            out["warnings"].append(stray)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for f in sys.argv[1:]:
        print(json.dumps({"file": f, **parse(Path(f).read_bytes().decode("utf-8"))}, ensure_ascii=False, indent=1))
