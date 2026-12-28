"""Offline tests for parse_reply_v3b.py with made-up replies.   python -I -B -X utf8 tests/test_parse_reply_v3b.py"""
import importlib.util, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
_s = importlib.util.spec_from_file_location("v3b", Path(__file__).resolve().parent.parent / "parse_reply_v3b.py")
V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
ok = n = 0


def check(name, got, want):
    global ok, n
    n += 1; good = got == want; ok += good
    print(("ok    " if good else "FAIL  ") + name + ("" if good else f"\n        got  {got!r}\n        want {want!r}"))


def rep(desc, scores=(4, 3, 3, 4, 2)):
    return json.dumps({**dict(zip(V.SCORE_KEYS, scores)), "flaw_description": desc}, ensure_ascii=False)


def P(desc, fr="stop"):
    return V.parse(rep(desc), fr)


def count(name, desc, k, warn=0, status="ok"):
    r = P(desc); check(name, (r["n_problems"], len(r["warnings"]), r["status"]), (k, warn, status)); return r


# --- splitting
r = count("three problems on one line", "1. A is wrong. 2. B is wrong. 3. C is wrong.", 3)
check("texts complete, numbers removed", r["problems"], ["A is wrong.", "B is wrong.", "C is wrong."])
check("a note says old and new count", r["notes"], ["numbered problems on one line: 1 counted before, 3 now"])
check("scores and total kept", (r["total"], list(r["scores"].values())), (16, [4, 3, 3, 4, 2]))
count("one per line: unchanged", "1. A is wrong.\n2. B is wrong.", 2)
count("brackets 1) 2)", "1) A is wrong. 2) B is wrong.", 2)
count("after a closing quote mark", '1. It says "costs fell." 2. "Sales rose." - wrong.', 2)
count("after a curly quote mark", "1. It says “costs fell.” 2. “Sales rose.” - wrong.", 2)
count("after a closing bracket", "1. A is wrong (see part 2.) 2. B is wrong.", 2)
count("line breaks and one line mixed", "1. A is wrong.\n2. B is wrong. 3. C is wrong.", 3)
count("missing number is inside the line above", "1. A is wrong. 2. B is wrong.\n3. C is wrong.", 3)
r = count("twelve on one line", " ".join(f"{i}. Item {i} is wrong." for i in range(1, 13)), 12)
check("item 12 text", r["problems"][11], "Item 12 is wrong.")
# --- numbers that must not split
count("amounts and years", "1. Sales rose 2.5% to $3.1 million in 2024. 2023 was lower. The 2 plants closed.", 1)
count("number out of order (3 after 1)", "1. A is wrong. 3. C is wrong.", 1)
count("number 1 again", "1. A is wrong. 1. B is wrong.", 1)
count("number 4 in problem 2", "1. A is wrong.\n2. B rose to 4. 4. The rest is fine.", 2)
count("year that ends a sentence", "1. It started in 2022. 2021. was a typing error.", 1)
count("no space after the number", "1. A is wrong. 2.B is wrong.", 1)
r = count("next number, not after a sentence end: no split, warning", "1. This differs from note 2. The note says more.", 1, 1)
check("text untouched", r["problems"], ["This differs from note 2. The note says more."])
r = count("next number inside, but a real line has it: no split, warning", "1. A is wrong. 2. see below.\n2. B is wrong.", 2, 1)
check("text untouched (2)", r["problems"], ["A is wrong. 2. see below.", "B is wrong."])
# --- bad lists stay "needs a look"
count("missing number stays needs a look", "1. A is wrong.\n3. C is wrong.", 2, 0, "needs a look")
count("only part of a gap can be filled", "1. A is wrong. 2. B is wrong.\n4. D is wrong.", 2, 0, "needs a look")
count("list starts at 2", "2. A is wrong. 3. B is wrong.", 1, 0, "needs a look")
count("lines out of order", "2. A is wrong.\n1. B is wrong.", 2, 0, "needs a look")
count("text before number 1", "Problems found:\n1. A is wrong. 2. B is wrong.", 2, 0, "needs a look")
# --- stray endings
d = "1. “fell” may need to be “rose” or “grew”.”}XXX"
r = count("DOC-18 ending: warning, still ok", d, 1, 1)
check("DOC-18 text not repaired", r["problems"][0], d[3:])
count("quote mark and brace", '1. A is wrong."}', 1, 1)
count("code fence at the end", "1. A is wrong.\n```", 1, 1)
count("glued letters", "1. A is wrong.”XXX", 1, 1)
count("glued capitals", "1. A is wrong.XXX", 1, 1)
count("cut in the middle", "1. A is wrong because the", 1, 1)
for t in ("1. A is wrong.", "1. It says 'fell'", '1. It says "fell."', "1. Really?", "1. It fell (by 3%)", "1. A is wrong.\n"):
    count(f"normal ending {t[-9:]!r}: no warning", t, 1)
r = P("1. A. 2. B is wrong.”}XXX"); check("split and warning together", (r["n_problems"], len(r["warnings"])), (2, 1))
# --- everything else exactly as the old reader
r = P("None"); check("None", (r["n_problems"], r["no_problems"], r["status"], r["warnings"]), (0, True, "ok", []))
for name, text, fr in (("empty", "", None), ("cut-off JSON", rep("1. A is wrong. 2. B")[:-9], "length"), ("not JSON", "hello", None),
                       ("list", "[1]", None), ("code fence", "```json\n" + rep("None") + "\n```", None), ("None and more", rep("None\nbut 1. A."), None),
                       ("bad score", rep("1. A is wrong.", (5, 1, 1, 1, 1)), None), ("text after JSON", rep("None") + " bye", None),
                       ("key twice", rep("None")[:-1] + ', "flaw_description": "1. A. 2. B."}', None), ("not text", rep(3), None),
                       ("finish length", rep("1. A is wrong."), "length"), ("bold", rep("**1. A is wrong.**\n2. B is wrong."), None)):
    b = V.parse(text, fr); w = b.pop("warnings")
    check(f"same as the old reader: {name}", (b, w), (V.OLD.parse(text, fr), []))
r = V.parse(rep("1. A is wrong. 2. B is wrong.", (5, 1, 1, 1, 1)), None)
check("bad score with a split list: score issue kept", (r["status"], len(r["issues"]), r["n_problems"], r["total"]), ("needs a look", 1, 2, None))
print(f"\n{ok}/{n} passed"); sys.exit(ok != n)
