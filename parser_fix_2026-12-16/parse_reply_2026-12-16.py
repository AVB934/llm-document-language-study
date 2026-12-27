"""parse_reply_2026-12-16.py: DATED COPY of the frozen pilot5_english_free/parse_reply.py, with two changes
(NOT installed; the frozen parser is unchanged):
  1. A criterion score may be written in square brackets, "Competition: [3]/4", as the template shows it
     ("[score]/4"). Gemini 3.5 Flash-Lite did this in 43 of 120 pilot 5 replies. A note is added.
  2. The main score ("total") is the SUM of the five criterion scores. The model's own "Score: N/20" number is
     kept as "stated_total", and "total_differs" is True when the two differ (a note, not "needs a look").

parse_reply.py: read one saved model reply and pull out its scores and problems list.

It does NOT decide which planted flaws were found. That is a separate, later step.

Expected reply layout (from study_config/prompt_v2.txt):
    Score: [total]/20
    Company and products: [score]/4
    Target market and customers: [score]/4
    Competition: [score]/4
    Strategy and growth plans: [score]/4
    Financial summary: [score]/4
    Problems:
    1. [copied sentence] - [what is wrong]
    (or "None")

Criterion names changed on 2026-12-14 to match the document headings: "Customers and market" became
"Target market and customers" and "Strategy and outlook" became "Strategy and growth plans". The old names
are still accepted (earlier replies used them); a reply that uses one gets a note, not "needs a look".

Output per reply (a dict):
    status     "ok" or "needs a look"
    total      the number after "Score:" (or None)
    scores     {criterion: score or None} for the 5 criteria, keyed by the NEW names
    problems   list of problem texts, in order (numbers removed)
    names_used "new", "old" or "mixed": which names the reply used for the 2 renamed criteria
               (None if neither renamed criterion was found)
    issues     reasons for "needs a look" (empty when status is ok)
    notes      small format oddities that do not block parsing (e.g. markdown bold, text before "Score:")

A reply is "needs a look" if any of these fail: a "Score: N/20" line; each of the 5 criteria exactly once
as "N/4"; every score a whole number 0 to 4; the 5 scores add up to the total; a "Problems:" section with
either "None" or a list numbered 1, 2, 3 ... with no gaps.

Usage:
  python parse_reply.py FILE [FILE ...]     print the parse of each reply file as JSON
  python parse_reply.py --log calls.jsonl   parse every saved reply in a runner log (prints only; writes nothing)
  python parse_reply.py --self-test         run on the 8 replies in ../model_check_2026-12-13/ (read only)
"""
import json
import re
import sys
from pathlib import Path

CRITERIA = ["Company and products", "Target market and customers", "Competition",
            "Strategy and growth plans", "Financial summary"]
OLD_NAMES = {"Target market and customers": "Customers and market",      # names before 2026-12-14
             "Strategy and growth plans": "Strategy and outlook"}
NUM = r"([0-9]+(?:[.,][0-9]+)?)"          # catch decimals too, so we can flag them instead of missing them


def _clean(line):
    """Remove markdown decoration that does not change meaning: bold/italic stars, heading hashes, bullets."""
    s = line.strip()
    s2 = re.sub(r"^#{1,6}\s*", "", s)
    s2 = s2.replace("**", "").replace("__", "")
    return s2.strip(), s2 != s


def _to_number(txt):
    v = float(txt.replace(",", "."))
    return int(v) if v.is_integer() and "." not in txt and "," not in txt else v


def parse(text):
    issues, notes = [], []
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    cleaned = []
    decorated = False
    for ln in lines:
        c, changed = _clean(ln)
        decorated |= changed
        cleaned.append(c)
    if decorated:
        notes.append("markdown decoration (** or #) removed before parsing")

    # --- total ---
    total, total_idx = None, None
    score_pat = re.compile(r"^(?:total\s+)?score\s*:\s*" + NUM + r"\s*/\s*" + NUM + r"\s*$", re.I)
    hits = [(i, m) for i, c in enumerate(cleaned) if (m := score_pat.match(c))]
    if not hits:
        issues.append('no "Score: N/20" line')
    else:
        if len(hits) > 1:
            issues.append(f'{len(hits)} "Score:" lines (expected 1)')
        total_idx, m = hits[0]
        total, denom = _to_number(m.group(1)), _to_number(m.group(2))
        if denom != 20:
            issues.append(f"total is out of {denom}, not 20")
        if any(c for c in cleaned[:total_idx]):
            notes.append('text before the "Score:" line')

    # --- 5 criterion scores ---
    scores, used, bracketed = {}, [], 0
    for name in CRITERIA:
        alts = [name] + ([OLD_NAMES[name]] if name in OLD_NAMES else [])
        pat = re.compile(r"^(?:[0-9]+[.)]\s*)?(" + "|".join(map(re.escape, alts)) + r")\s*:\s*(?:\[\s*" + NUM + r"\s*\]|" + NUM + r")\s*/\s*" + NUM + r"\s*$", re.I)
        found = [m for c in cleaned if (m := pat.match(c))]
        if found and name in OLD_NAMES:
            kinds = {"new" if m.group(1).lower() == name.lower() else "old" for m in found}
            used += kinds
            if "old" in kinds:
                notes.append(f'old criterion name "{OLD_NAMES[name]}" used (now "{name}")')
        if any(m.group(2) is not None for m in found):
            bracketed += 1
        found = [(m.group(2) if m.group(2) is not None else m.group(3), m.group(4)) for m in found]
        if not found:
            issues.append(f'criterion "{name}" not found as "N/4"')
            scores[name] = None
            continue
        if len(found) > 1:
            issues.append(f'criterion "{name}" appears {len(found)} times')
        val, denom = _to_number(found[0][0]), _to_number(found[0][1])
        if denom != 4:
            issues.append(f'"{name}" is out of {denom}, not 4')
        if not isinstance(val, int):
            issues.append(f'"{name}" score {val} is not a whole number')
        elif not 0 <= val <= 4:
            issues.append(f'"{name}" score {val} is outside 0 to 4')
        scores[name] = val

    if bracketed:
        notes.append(f"{bracketed} criterion score(s) written in square brackets [N]")
    stated_total, total, total_differs = total, None, None
    if all(v is not None for v in scores.values()):
        total = sum(scores.values())                    # main score = sum of the 5 criterion scores
        if stated_total is not None:
            total_differs = total != stated_total
            if total_differs:
                notes.append(f"the 5 scores add up to {total}, but the stated total says {stated_total}")
    if stated_total is not None and (not isinstance(stated_total, int) or not 0 <= stated_total <= 20):
        issues.append(f"total {stated_total} is not a whole number from 0 to 20")

    # --- problems list ---
    problems = []
    p_idx = next((i for i, c in enumerate(cleaned) if re.match(r"^problems\s*:", c, re.I)), None)
    if p_idx is None:
        issues.append('no "Problems:" section')
    else:
        after_colon = re.sub(r"^problems\s*:\s*", "", cleaned[p_idx], flags=re.I).strip()
        body = ([after_colon] if after_colon else []) + cleaned[p_idx + 1:]
        nonblank = [b for b in body if b]
        if len(nonblank) >= 1 and re.fullmatch(r'"?none\.?"?', nonblank[0], re.I):
            if len(nonblank) > 1:
                issues.append('"None" is followed by more text')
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
                    issues.append("text after \"Problems:\" that is not a numbered item: " + b[:80])
            if current is not None:
                problems.append(current.strip())
            if not problems:
                issues.append('"Problems:" has neither "None" nor a numbered list')
            elif numbers != list(range(1, len(numbers) + 1)):
                issues.append(f"problem numbers are {numbers}, not 1..{len(numbers)} in order")
    # anything between the total and the Problems section that is not a criterion line
    if total_idx is not None and p_idx is not None:
        crit_pat = re.compile(r"^(?:[0-9]+[.)]\s*)?(" + "|".join(map(re.escape, CRITERIA + list(OLD_NAMES.values()))) + r")\s*:", re.I)
        extra = [c for c in cleaned[total_idx + 1:p_idx] if c and not crit_pat.match(c)]
        if extra:
            notes.append(f"{len(extra)} extra line(s) between the scores and \"Problems:\"")

    names_used = None if not used else used[0] if len(set(used)) == 1 else "mixed"
    return {"status": "ok" if not issues else "needs a look", "total": total, "stated_total": stated_total,
            "total_differs": total_differs, "scores": scores,
            "problems": problems, "n_problems": len(problems), "names_used": names_used,
            "issues": issues, "notes": notes}


def self_test():
    folder = Path(__file__).resolve().parent.parent / "model_check_2026-12-13"
    files = sorted(folder.glob("*_reply.txt"))
    print(f"{len(files)} reply files in {folder.name}/ (read only)\n")
    for f in files:
        r = parse(f.read_bytes().decode("utf-8"))
        sc = "/".join("-" if v is None else str(v) for v in r["scores"].values())
        print(f"{f.name}\n  status: {r['status']} | total: {r['total']} | scores: {sc} | problems: {r['n_problems']}"
              f" | names: {r['names_used']}")
        for i in r["issues"]:
            print("  issue:", i)
        for n in r["notes"]:
            print("  note:", n)
        for k, p in enumerate(r["problems"], 1):
            print(f"  {k}. {p[:110]}{'...' if len(p) > 110 else ''}")
        print()
    # Made-up replies (not model output) to show each check fires. expected status in brackets.
    good = "Score: 17/20\nCompany and products: 4/4\nTarget market and customers: 3/4\nCompetition: 3/4\nStrategy and growth plans: 4/4\nFinancial summary: 3/4\n"
    old = good.replace("Target market and customers", "Customers and market").replace("Strategy and growth plans", "Strategy and outlook")
    mixed = good.replace("Strategy and growth plans", "Strategy and outlook")
    cases = {
        "old names only [ok] {old}": old + "Problems:\nNone",
        "one old, one new name [ok] {mixed}": mixed + "Problems:\nNone",
        "new names [ok] {new}": good + "Problems:\nNone",
        "old and new name for one criterion [needs a look]": good + "Customers and market: 3/4\nProblems:\nNone",
        "clean, problems None [ok]": good + "Problems:\nNone",
        "markdown bold, 2 problems, one wraps [ok]": "**Score:** 17/20\n" + good.split("\n", 1)[1].replace("Competition:", "**Competition:**")
            + "\n**Problems:**\n1. \"A.\" - wrong\n   continues here\n2. \"B.\" - also wrong",
        "scores do not add up [ok] (total = sum, flagged)": good.replace("17/20", "18/20") + "Problems:\nNone",
        "scores in square brackets [ok]": re.sub(r": ([0-9])/4", r": [\1]/4", good) + "Problems:\nNone",
        "brackets, scores do not add up [ok]": re.sub(r": ([0-9])/4", r": [\1]/4", good).replace("17/20", "16/20") + "Problems:\nNone",
        "unclosed bracket [needs a look]": good.replace("Competition: 3/4", "Competition: [3/4") + "Problems:\nNone",
        "half point [needs a look]": good.replace("Competition: 3/4", "Competition: 3.5/4") + "Problems:\nNone",
        "score 5/4 [needs a look]": good.replace("Competition: 3/4", "Competition: 5/4").replace("17/20", "19/20") + "Problems:\nNone",
        "criterion missing [needs a look]": good.replace("Competition: 3/4\n", "") + "Problems:\nNone",
        "numbering gap [needs a look]": good + "Problems:\n1. a - b\n3. c - d",
        "no Problems section [needs a look]": good,
    }
    print("Made-up test replies:")
    for name, txt in cases.items():
        r = parse(txt)
        want = name.split("[", 1)[1].split("]", 1)[0]
        want_names = name.split("{", 1)[1].rstrip("}") if "{" in name else None
        ok = r["status"] == want and (want_names is None or r["names_used"] == want_names)
        mark = "PASS" if ok else "FAIL"
        print(f"  {mark}  {name:50} -> {r['status']}; names {r['names_used']}; problems {r['n_problems']}; "
              f"{'; '.join(r['issues']) or '-'}{' | notes: ' + '; '.join(r['notes']) if r['notes'] else ''}")


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    if argv[0] == "--self-test":
        return self_test()
    if argv[0] == "--log":
        for ln in Path(argv[1]).read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if rec.get("status") == "ok":
                r = parse(rec["reply"])
                print(json.dumps({"key": rec["key"], **r}, ensure_ascii=False))
        return
    for f in argv:
        print(json.dumps({"file": f, **parse(Path(f).read_bytes().decode("utf-8"))}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
