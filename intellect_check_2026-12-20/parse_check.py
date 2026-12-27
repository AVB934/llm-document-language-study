"""parse_check.py (2026-12-20): parse check for the intellect_call.py replies. No network, no model calls, no key.

  python -I -B parse_check.py

* Reads calls_log.jsonl and <LANG>_reply.txt in this folder (only replies whose call status is "ok").
* Parser: ../parser_fix_2026-12-16/parse_reply_2026-12-16.py, loaded read only (hash pinned), unchanged.
* Telugu letters = characters U+0C00-U+0C7F. Counted in the whole reply, in the copied-sentence part of each
  problem (the text before the first " - "), in the explanation part (after it), in problems with no " - "
  (reported separately), and outside the problems list (score lines etc.).
* Prints counts only, never reply text. Parser issue/note messages are shown with any quoted text replaced by "...".
* Writes parse_check.txt (the same table as printed) and parse_check.json (the parser's full output, including
  the problem texts; not printed).
"""
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PARSER = HERE.parent / "parser_fix_2026-12-16" / "parse_reply_2026-12-16.py"
PARSER_SHA = "0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74"


def te(s):
    return sum("\u0c00" <= ch <= "\u0c7f" for ch in s)


def safe(msg):
    return re.sub(r'(["\u201c\'])(.+?)(["\u201d\'])', r"\1...\3", msg)


def main():
    if hashlib.sha256(PARSER.read_bytes()).hexdigest() != PARSER_SHA:
        raise SystemExit("STOP: parse_reply_2026-12-16.py hash differs")
    spec = importlib.util.spec_from_file_location("parse_reply_2026_12_16", PARSER)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    log = [json.loads(l) for l in (HERE / "calls_log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    lines, full = [], {}
    say = lambda s="": (print(s), lines.append(s))
    say(f"parser {PARSER.name} sha256 {PARSER_SHA[:8]}")
    for rec in log:
        lang = rec["lang"]
        if rec["status"] != "ok":
            say(f"{lang}: call status {rec['status']}; not parsed"); continue
        text = (HERE / rec["reply_file"]).read_text(encoding="utf-8")
        p = mod.parse(text)
        full[lang] = p
        split = [x.split(" - ", 1) for x in p["problems"]]
        copied = sum(te(s[0]) for s in split if len(s) == 2)
        expl = sum(te(s[1]) for s in split if len(s) == 2)
        unsplit = [s[0] for s in split if len(s) == 1]
        in_problems = sum(te(x) for x in p["problems"])
        say(f"\n{lang}: parse status {p['status']} | total {p['total']} (stated {p['stated_total']}) | scores "
            + ", ".join(f"{k} {v}" for k, v in p["scores"].items()) + f" | problems {p['n_problems']} | names {p['names_used']}")
        say(f"{lang}: issues {len(p['issues'])}" + "".join(f"\n    - {safe(i)}" for i in p["issues"]))
        say(f"{lang}: notes {len(p['notes'])}" + "".join(f"\n    - {safe(n)}" for n in p["notes"]))
        say(f"{lang}: Telugu letters: whole reply {te(text)} | outside the problems list {te(text) - in_problems} | "
            f"copied part {copied} | explanation part {expl} | problems with no ' - ' {len(unsplit)} "
            f"(Telugu in them {sum(te(u) for u in unsplit)})")
    (HERE / "parse_check.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (HERE / "parse_check.json").write_text(json.dumps(full, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
