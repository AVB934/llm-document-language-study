"""parse_flint_check.py (2026-12-20): parse check for the flint_call.py replies. No network, no model calls, no key.

  python -I -B parse_flint_check.py

* Reads calls_log.jsonl and <LANG>_reply.txt in this folder. For each language the LAST log line is used; only a line
  with call status "ok" has its reply parsed.
* Parser: ../parser_fix_2026-12-16/parse_reply_2026-12-16.py, loaded read only (hash pinned), unchanged.
* Per reply it reports: outcome, finish reason, parser status, total (sum of the 5 scores) and stated total, the 5
  scores, number of problems, the parser's issues and notes (quoted text replaced by "..."), and the language.
* Outcome: "ok" (finish stop and parser ok), "cut_off" (finish reason not "stop"; flagged, never counted as ok),
  "parse_fail" (finish stop but parser status not ok), or "not parsed (<call status>)".
* Language: Telugu letters (U+0C00-U+0C7F) and Latin letters (A-Z, a-z) are counted in the whole reply, in the
  copied-sentence part of each problem (text before the first " - "), in the explanation part (after it) and outside
  the problems list. The label uses the reply with the copied parts AND the fixed format words taken away (the
  criterion names, old and new, "Score", "Problems", "None"; these are always English): "mixed" if Telugu and Latin
  are each at least 20% of the letters left, else "Telugu" if Telugu letters outnumber Latin letters, else
  "English"; "none" if no letters are left.
* Prints counts only, never reply text. Writes parse_check.txt (the printed table) and parse_check.json (the parser's
  full output, including the problem texts; not printed). Refuses to overwrite either file.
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
MIXED_SHARE = 0.20


def te(s):
    return sum("\u0c00" <= ch <= "\u0c7f" for ch in s)


def latin(s):
    return sum(("a" <= ch <= "z") or ("A" <= ch <= "Z") for ch in s)


def safe(msg):
    return re.sub(r'(["\u201c\'])(.+?)(["\u201d\'])', r"\1...\3", msg)


def load_parser():
    if hashlib.sha256(PARSER.read_bytes()).hexdigest() != PARSER_SHA:
        raise SystemExit("STOP: parse_reply_2026-12-16.py hash differs")
    spec = importlib.util.spec_from_file_location("parse_reply_2026_12_16", PARSER)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def language(te_n, lat_n):
    tot = te_n + lat_n
    if tot == 0:
        return "none"
    if te_n / tot >= MIXED_SHARE and lat_n / tot >= MIXED_SHARE:
        return "mixed"
    return "Telugu" if te_n > lat_n else "English"


def format_words(mod):
    return sorted(set(mod.CRITERIA) | set(mod.OLD_NAMES.values()) | {"Score", "Problems", "None"}, key=len, reverse=True)


def strip_for_language(text, copied, words):
    for c in copied:
        text = text.replace(c, " ", 1)
    for w in words:
        text = re.sub(re.escape(w), " ", text, flags=re.IGNORECASE)
    return text


def check_reply(parse, text, finish_reason, words=()):
    p = parse(text)
    split = [x.split(" - ", 1) for x in p["problems"]]
    copied = [s[0] for s in split if len(s) == 2]
    expl = [s[1] for s in split if len(s) == 2]
    unsplit = [s[0] for s in split if len(s) == 1]
    te_copied, lat_copied = sum(map(te, copied)), sum(map(latin, copied))
    rest = strip_for_language(text, copied, words)
    te_rest, lat_rest = te(rest), latin(rest)
    outcome = ("cut_off" if finish_reason != "stop" else "ok" if p["status"] == "ok" else "parse_fail")
    return {"outcome": outcome, "finish_reason": finish_reason, "parser_status": p["status"],
            "total": p["total"], "stated_total": p.get("stated_total"), "total_differs": p.get("total_differs"),
            "scores": p["scores"], "n_problems": p["n_problems"], "names_used": p["names_used"],
            "issues": [safe(i) for i in p["issues"]], "notes": [safe(n) for n in p["notes"]],
            "language": language(te_rest, lat_rest),
            "letters": {"telugu_whole": te(text), "latin_whole": latin(text),
                        "telugu_copied": te_copied, "latin_copied": lat_copied,
                        "telugu_explanations": sum(map(te, expl)), "latin_explanations": sum(map(latin, expl)),
                        "telugu_outside_problems": te(text) - sum(te(x) for x in p["problems"]),
                        "problems_with_no_dash": len(unsplit), "telugu_in_those": sum(map(te, unsplit)),
                        "telugu_for_label": te_rest, "latin_for_label": lat_rest}}, p


def main(folder=HERE):
    folder = Path(folder)
    for f in ("parse_check.txt", "parse_check.json"):
        if (folder / f).exists():
            raise SystemExit(f"REFUSED: {f} already exists; not overwriting")
    mod = load_parser()
    log = [json.loads(l) for l in (folder / "calls_log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    last = {}
    for rec in log:
        last[rec["lang"]] = rec
    lines, full = [], {}
    say = lambda s="": (print(s), lines.append(s))
    say(f"parser {PARSER.name} sha256 {PARSER_SHA[:8]}")
    for lang in ("EN", "TE"):
        if lang not in last:
            say(f"\n{lang}: no call logged"); continue
        rec = last[lang]
        if rec["status"] != "ok":
            say(f"\n{lang}: outcome not parsed ({rec['status']}) | attempts {rec.get('attempt')} | stop {rec.get('stop_reason')}")
            full[lang] = {"outcome": f"not parsed ({rec['status']})"}
            continue
        text = (folder / rec["reply_file"]).read_text(encoding="utf-8")
        r, p = check_reply(mod.parse, text, rec.get("finish_reason"), format_words(mod))
        full[lang] = {**r, "parser_output": p}
        L = r["letters"]
        say(f"\n{lang}: outcome {r['outcome']} | finish {r['finish_reason']} | parser {r['parser_status']} | "
            f"language {r['language']}")
        say(f"{lang}: total {r['total']} (stated {r['stated_total']}, differs {r['total_differs']}) | scores "
            + ", ".join(f"{k} {v}" for k, v in r["scores"].items()) + f" | problems {r['n_problems']} | names {r['names_used']}")
        say(f"{lang}: issues {len(r['issues'])}" + "".join(f"\n    - {i}" for i in r["issues"]))
        say(f"{lang}: notes {len(r['notes'])}" + "".join(f"\n    - {n}" for n in r["notes"]))
        say(f"{lang}: letters Telugu/Latin: whole {L['telugu_whole']}/{L['latin_whole']} | copied {L['telugu_copied']}/"
            f"{L['latin_copied']} | explanations {L['telugu_explanations']}/{L['latin_explanations']} | used for the label "
            f"{L['telugu_for_label']}/{L['latin_for_label']} | Telugu outside problems "
            f"{L['telugu_outside_problems']} | problems with no ' - ' {L['problems_with_no_dash']} "
            f"(Telugu in them {L['telugu_in_those']})")
    with open(folder / "parse_check.txt", "x", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(folder / "parse_check.json", "x", encoding="utf-8") as fh:
        fh.write(json.dumps(full, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
