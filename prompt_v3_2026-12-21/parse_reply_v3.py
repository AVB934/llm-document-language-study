"""parse_reply_v3.py: read one saved prompt_v3 reply (a JSON object) and pull out its scores and problems list.

Calls no model, reads no key, writes no file. It does NOT decide which planted flaws were found.

Expected reply (prompt_v3.txt, schema_v3.json): ONE JSON object and nothing else, with exactly six keys:
    company_and_products, target_market_and_customers, competition, strategy_and_growth_plans,
    financial_summary      each a whole number 0 to 4 (a JSON integer: not "3", 3.5, 3.0, true or null)
    flaw_description       one non-empty string: the problems numbered 1., 2., 3. ... one per line, or "None"
The model writes NO total: total = the sum of the five scores (only when all five are valid).

flaw_description is split into problems EXACTLY as the v2 parser (parser_fix_2026-12-16/parse_reply_2026-12-16.py)
splits the lines after "Problems:"; the code of that part is copied unchanged (split_problems below), so the
judge gets the same problem list from a v3 reply as from a v2 reply with the same problems.

"needs a look" (with the reason) for: an empty reply; JSON in ``` code fences; text before or after the JSON;
broken or cut-off JSON; finish_reason "length" (or another cut-off reason) when given; a JSON value that is not an
object; a key written twice; a missing or extra key; a score that is not a whole number 0 to 4; a flaw_description
that is not a string or is empty; a problem list that v2 would also reject (not numbered 1, 2, 3 ... with no gaps,
text before item 1, "None" followed by more text).
Nothing is ever guessed: a bad score is None, and when the JSON cannot be read nothing at all is taken from it.
Allowed with a note: blank space or newlines around the JSON; keys in another order; "none." for "None";
markdown ** or # removed from problem lines (as v2).

Output (a dict): status ("ok" / "needs a look"), total, scores {key: int or None}, problems (list of texts,
numbers removed), n_problems, no_problems (True if the string was "None"), issues, notes.

Usage:  python parse_reply_v3.py FILE [FILE ...]   print the parse of each reply file as JSON (prints only)
"""
import json
import re
import sys
from pathlib import Path

KEYS = ("company_and_products", "target_market_and_customers", "competition",
        "strategy_and_growth_plans", "financial_summary", "flaw_description")
SCORE_KEYS = KEYS[:5]
CUT_OFF_REASONS = {"length", "max_tokens", "max_output_tokens"}       # compared in lower case


class _Duplicate(Exception):
    pass


def _pairs(pairs):
    """object_pairs_hook: keep the pairs, note any key written twice (json.loads would silently keep the last)."""
    seen, dups = set(), []
    for k, _ in pairs:
        if k in seen:
            dups.append(k)
        seen.add(k)
    d = dict(pairs)
    if dups:
        d = _DupDict(d)
        d.dups = dups
    return d


class _DupDict(dict):
    dups = ()


def _no_constant(name):
    raise ValueError(f"{name} is not allowed in JSON")


# ---------------------------------------------------------------- copied from the v2 parser (problems part).
# Same cleaning, same "None" test, same item pattern, same joining and numbering check. Only differences: the
# issue texts say flaw_description instead of "Problems:", and a note when no-problems is not written "None".
def _clean(line):
    """Remove markdown decoration that does not change meaning: bold/italic stars, heading hashes, bullets."""
    s = line.strip()
    s2 = re.sub(r"^#{1,6}\s*", "", s)
    s2 = s2.replace("**", "").replace("__", "")
    return s2.strip(), s2 != s


def split_problems(desc):
    """Split flaw_description into problems exactly as v2 splits the lines after "Problems:".
    Returns (problems, no_problems, issues, notes). Issue texts name flaw_description instead of "Problems:"."""
    issues, notes = [], []
    lines = desc.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    cleaned = []
    decorated = False
    for ln in lines:
        c, changed = _clean(ln)
        decorated |= changed
        cleaned.append(c)
    if decorated:
        notes.append("markdown decoration (** or #) removed before splitting")
    problems, no_problems = [], False
    body = cleaned
    nonblank = [b for b in body if b]
    if len(nonblank) >= 1 and re.fullmatch(r'"?none\.?"?', nonblank[0], re.I):
        no_problems = True
        if len(nonblank) > 1:
            issues.append('"None" is followed by more text')
        elif nonblank[0] != "None":
            notes.append(f'no problems written as {nonblank[0]!r}, not "None"')
    else:
        numbers, current = [], None
        item_pat = re.compile(r"^(?:[-*]\s*)?([0-9]+)[.)]\s+(.*)$")
        for b in body:
            m = item_pat.match(b)
            if m:
                if current is not None:
                    problems.append(current.strip())
                numbers.append(int(m.group(1)))
                current = m.group(2)
            elif b and current is not None:
                current += " " + b          # continuation line of the same problem
            elif b and current is None:
                issues.append("text in flaw_description that is not a numbered item: " + b[:80])
        if current is not None:
            problems.append(current.strip())
        if not problems:
            issues.append('flaw_description has neither "None" nor a numbered list')
        elif numbers != list(range(1, len(numbers) + 1)):
            issues.append(f"problem numbers are {numbers}, not 1..{len(numbers)} in order")
    return problems, no_problems, issues, notes
# ---------------------------------------------------------------- end of the copied part


def _score_problem(v):
    """None if v is a whole number 0 to 4 written as a JSON integer, else the reason."""
    if type(v) is int and 0 <= v <= 4:
        return None
    if isinstance(v, str):
        return f"is the text {json.dumps(v, ensure_ascii=False)}, not a number"
    return f"is {json.dumps(v, ensure_ascii=False)}, not a whole number from 0 to 4"


def parse(text, finish_reason=None):
    issues, notes = [], []
    out = {"status": None, "total": None, "scores": {k: None for k in SCORE_KEYS}, "problems": [],
           "n_problems": 0, "no_problems": False, "issues": issues, "notes": notes}

    def done():
        out["n_problems"] = len(out["problems"])
        out["status"] = "ok" if not issues else "needs a look"
        return out

    if finish_reason is not None and str(finish_reason).lower() in CUT_OFF_REASONS:
        issues.append(f'reply cut off (finish_reason "{finish_reason}")')
    if not isinstance(text, str) or not text.strip():
        issues.append("empty reply")
        return done()
    s = text.strip()
    if s.startswith("```") or s.endswith("```"):
        issues.append("JSON inside ``` code fences (not read)")
        return done()
    if s.startswith("["):
        issues.append("the JSON is not an object (it is a list)")
        return done()
    if not s.startswith("{"):
        if "{" in s:
            issues.append("text before the JSON (not read)")
        else:
            issues.append("no JSON object in the reply")
        return done()
    try:
        obj, end = json.JSONDecoder(object_pairs_hook=_pairs, parse_constant=_no_constant).raw_decode(s)
    except ValueError as e:
        pos = getattr(e, "pos", None)
        if (pos is not None and pos >= len(s)) or "Unterminated string" in str(e):
            issues.append("broken JSON: the reply ends before the JSON is closed (cut off?)")
        else:
            issues.append(f"broken JSON: {str(e)[:120]}")
        return done()
    if s[end:].strip():
        issues.append("text after the JSON (not read)")
        return done()
    if not isinstance(obj, dict):
        issues.append(f"the JSON is not an object (it is a {type(obj).__name__})")
        return done()

    dups = list(getattr(obj, "dups", ()))
    for k in dict.fromkeys(dups):
        issues.append(f'key "{k}" appears more than once (value not used)')
    for k in KEYS:
        if k not in obj:
            issues.append(f'missing key "{k}"')
    for k in obj:
        if k not in KEYS:
            issues.append(f'extra key "{k}"')
    present = [k for k in obj if k in KEYS]
    if present != [k for k in KEYS if k in obj]:
        notes.append("keys not in the expected order (values read by name)")

    for k in SCORE_KEYS:
        if k not in obj or k in dups:
            continue
        why = _score_problem(obj[k])
        if why:
            issues.append(f'"{k}" {why}')
        else:
            out["scores"][k] = obj[k]
    if all(v is not None for v in out["scores"].values()):
        out["total"] = sum(out["scores"].values())         # total = sum of the five; the model writes none

    if "flaw_description" in obj and "flaw_description" not in dups:
        fd = obj["flaw_description"]
        if not isinstance(fd, str):
            issues.append(f"flaw_description is not a string (it is {json.dumps(fd, ensure_ascii=False)[:40]})")
        elif not fd.strip():
            issues.append("flaw_description is empty")
        else:
            problems, no_problems, p_issues, p_notes = split_problems(fd)
            out["problems"], out["no_problems"] = problems, no_problems
            issues.extend(p_issues)
            notes.extend(p_notes)
    return done()


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    for f in argv:
        print(json.dumps({"file": f, **parse(Path(f).read_bytes().decode("utf-8"))}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
