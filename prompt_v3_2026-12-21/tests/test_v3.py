"""test_v3.py: offline tests for prompt_v3 (2026-12-21). Written BEFORE the scripts, with the expected answers.

No network (sockets and urlopen are blocked), no key, no .env, no model calls. Read-only use of:
  corpus_main/study_config/{prompt_v2.txt, marking_scheme_v2.txt, build_prompt.py, README.md}
  corpus_main/flaw_build/flawed/DOC-xx/document.txt
  parser_fix_2026-12-16/parse_reply_2026-12-16.py   (the v2 parser; hash-pinned before import)
  judge_2026-12-17/run_judge_2026-12-18_v7.py        (source text only; never imported)
  paid_plan_2026-12-21/public_pages/*                 (saved public pages: endpoint limits)
Their hashes are checked before and after; no bytecode is written anywhere.

Run from prompt_v3_2026-12-21/:  python -I tests/test_v3.py
"""
import sys
sys.dont_write_bytecode = True
import hashlib, importlib.util, json, re, socket, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # prompt_v3_2026-12-21/
ROOT = HERE.parent


# ------------------------------------------------------------------ no network at all
def _blocked(*a, **k):
    raise RuntimeError("NETWORK BLOCKED in tests")
socket.socket = _blocked
socket.create_connection = _blocked
urllib.request.urlopen = _blocked

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + ("" if cond else f"   <-- {detail}"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


READ_ONLY = {
    ROOT / "corpus_main/study_config/prompt_v2.txt": "c1c9d8cca6365190c794bb91d85a74701698d6ecddccd750fba99b9308238110",
    ROOT / "corpus_main/study_config/marking_scheme_v2.txt": "70eed6ed253edf0b4068fdbbbaaff0264183de6d76c891338f295343d75a6ca8",
    ROOT / "corpus_main/study_config/build_prompt.py": "59eb6dc319bbefa68232c06d99edc8dd3695df9a547689782973b8d585313b80",
    ROOT / "corpus_main/study_config/README.md": "4d0d5b1bd8216263d6e0d723e02c8af8c8a7eb7318785d5a4f291a3321afc169",
    ROOT / "parser_fix_2026-12-16/parse_reply_2026-12-16.py": "0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74",
    ROOT / "judge_2026-12-17/run_judge_2026-12-18_v7.py": "ce4dfad287649ac14d7bfc418c4ff52e27e6fddcd764bf0ce50d244a9f6f3316",
    ROOT / "judge_2026-12-16/judge_instructions_v1.txt": "d022b766b202ea6ddd2900d9ba324fd1519172cd2aee341deb01c1254b216969",
}
for p, h in READ_ONLY.items():
    if sha(p) != h:
        raise SystemExit(f"STOP: {p.relative_to(ROOT)} hash differs from the pinned value; nothing tested")
DOCS = sorted((ROOT / "corpus_main/flaw_build/flawed").glob("DOC-*/document.txt"))
DOC_HASHES_BEFORE = {d: sha(d) for d in DOCS}
PYCACHE_DIRS = [ROOT / "parser_fix_2026-12-16/__pycache__", ROOT / "corpus_main/study_config/__pycache__",
                HERE / "__pycache__"]
PYCACHE_BEFORE = {d: d.exists() for d in PYCACHE_DIRS}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


V2 = load("parse_reply_v2_readonly", ROOT / "parser_fix_2026-12-16/parse_reply_2026-12-16.py")
P = load("parse_reply_v3", HERE / "parse_reply_v3.py")
B = load("build_prompt_v3", HERE / "build_prompt_v3.py")
J = load("judge_input_v3", HERE / "judge_input_v3.py")
V7_SRC = (ROOT / "judge_2026-12-17/run_judge_2026-12-18_v7.py").read_text(encoding="utf-8")

KEYS = ["company_and_products", "target_market_and_customers", "competition",
        "strategy_and_growth_plans", "financial_summary", "flaw_description"]
SCORE_KEYS = KEYS[:5]
V2_NAMES = ["Company and products", "Target market and customers", "Competition",
            "Strategy and growth plans", "Financial summary"]
SCORES = [4, 3, 2, 3, 1]                                  # sum 13


def reply(desc, scores=SCORES, keys=KEYS, **dump):
    obj = dict(zip(keys[:5], scores))
    obj[keys[5]] = desc
    return json.dumps(obj, **dump)


def v2_reply(desc, scores=SCORES):
    head = f"Score: {sum(scores)}/20\n" + "".join(f"{n}: {s}/4\n" for n, s in zip(V2_NAMES, scores))
    return head + "Problems:\n" + desc


def has_issue(r, text):
    return any(text in i for i in r["issues"])


# ================================================================== 1. prompt_v3.txt
print("\n== prompt_v3.txt")
tpl_bytes = (HERE / "prompt_v3.txt").read_bytes()
tpl = tpl_bytes.decode("utf-8")
v2 = (ROOT / "corpus_main/study_config/prompt_v2.txt").read_bytes().decode("utf-8")
scheme_v2 = (ROOT / "corpus_main/study_config/marking_scheme_v2.txt").read_bytes().decode("utf-8")
scheme = (HERE / "marking_scheme_v3.txt").read_bytes().decode("utf-8")
TOTAL_SENTENCE = " Add the five scores to get a total out of 20."
print("\n== marking_scheme_v3.txt (rev1, 2026-12-21)")
check("scheme v3: UTF-8, LF only, no BOM", b"\r" not in (HERE / "marking_scheme_v3.txt").read_bytes()
      and not (HERE / "marking_scheme_v3.txt").read_bytes().startswith(b"\xef\xbb\xbf"))
check("scheme v3: the total sentence occurs exactly once in v2", scheme_v2.count(TOTAL_SENTENCE) == 1)
check("scheme v3: = v2 with ONLY that sentence (and its leading space) removed", scheme == scheme_v2.replace(TOTAL_SENTENCE, "", 1))
check("scheme v3: no 'total', no '20', no 'add' left", not re.search(r"total|20|\badd\b", scheme, re.I))
check("scheme v3: every other line identical to v2 (only line 1 differs)",
      [a == b for a, b in zip(scheme.split("\n"), scheme_v2.split("\n"))].count(False) == 1
      and scheme.split("\n")[1:] == scheme_v2.split("\n")[1:])
check("prompt: UTF-8, LF only, no BOM", b"\r" not in tpl_bytes and not tpl_bytes.startswith(b"\xef\xbb\xbf"))
check("prompt: exactly one [document] placeholder", tpl.count("[document]") == 1)
check("prompt: ends exactly like v2 ('\\n\\nOverview:\\n[document]\\n', one final newline)",
      tpl.endswith("\n\nOverview:\n[document]\n") and v2.endswith("\n\nOverview:\n[document]\n"))
start, end = "Marking scheme:\n", "\n\nOverview:"
check("prompt: one 'Marking scheme:' and one 'Overview:'", tpl.count(start) == 1 and tpl.count(end) == 1)
inside = tpl[tpl.index(start) + len(start):tpl.index(end)] + "\n" if tpl.count(start) == 1 else None
check("prompt: marking scheme byte-identical to marking_scheme_v3.txt", inside == scheme,
      "scheme text differs")
rest = tpl.replace("[document]", "")
check("prompt: no square brackets, braces or angle brackets outside the placeholder",
      not re.search(r"[\[\]{}<>]", rest), re.findall(r".{0,20}[\[\]{}<>].{0,20}", rest)[:3])
check("prompt: no 'N/4', 'N/20' or any digit/digit pattern", not re.search(r"[0-9N]\s*/\s*[0-9]", rest))
check("prompt: no code fence, no JSON example (no colon-quote, no '{')", "```" not in rest and '":' not in rest)
check("prompt: no 'Score:' line and no 'Problems:' line", not re.search(r"(?m)^(Score|Problems)\s*:", rest))
paras_v2, paras_v3 = v2.split("\n\n"), tpl.split("\n\n")
check("prompt: first paragraph identical to v2", paras_v3[0] == paras_v2[0])
check("prompt: language paragraph identical to v2 (English reply, copy sentence in original language)",
      paras_v3[2] == paras_v2[2], repr(paras_v3[2][:80]))
check("prompt: second paragraph no longer says 'out of 20'", "out of 20" not in paras_v3[1])
key_lines = [ln for ln in tpl.split("\n") if re.match(r"^[a-z_]+ - ", ln)]
check("prompt: six field lines 'key - description', keys exactly as specified and in order",
      [ln.split(" - ", 1)[0] for ln in key_lines] == KEYS, [ln[:30] for ln in key_lines])
check("prompt: each of the five score fields says 'whole number from 0 to 4'",
      all("whole number from 0 to 4" in ln for ln in key_lines[:5]))
fd = key_lines[5] if len(key_lines) == 6 else ""
check("prompt: flaw_description line says one string, numbered list, new line, 'None'",
      all(w in fd for w in ("one string", "numbered", "new line", '"None"')), fd)
check("prompt: says JSON and nothing else, no code fences", "one JSON object and nothing else" in tpl
      and "no code fences" in tpl)
check("prompt: says the model writes no total", "do not include a total" in tpl.lower())
check("prompt: 'total' appears only in that one line; no 'out of 20' anywhere",
      len(re.findall(r"total", tpl, re.I)) == 1 and "out of 20" not in tpl and "20" not in rest)
check("prompt: key names are plain ASCII letters and underscores", all(re.fullmatch(r"[a-z_]+", k) for k in KEYS))

# ================================================================== 2. build_prompt_v3.py
print("\n== build_prompt_v3.py")
check("build: 24 flawed documents found", len(DOCS) == 24, len(DOCS))
ok_ident, msg = B.check_scheme()
check("build: check_scheme() says identical", ok_ident, msg)
check("build: check_template() finds nothing copyable", B.check_template() == [], B.check_template())
all_ok, bad = True, []
for d in DOCS:
    doc = d.parent.name
    pr = B.build_prompt(doc)
    text = d.read_bytes().decode("utf-8").replace("\r\n", "\n")
    good = (pr == tpl.replace("[document]", text, 1) and "\r" not in pr and "[document]" not in pr
            and not re.search(r"[\[\]{}<>]", pr) and not re.search(r"[0-9N]\s*/\s*[0-9]", pr))
    if not good:
        all_ok = False; bad.append(doc)
check("build: all 24 prompts = template with the LF document filled in; no CR; no bracket or N/4 anywhere",
      all_ok, bad)
check("build: same document twice -> byte-identical prompt", B.build_prompt("DOC-01") == B.build_prompt("DOC-01"))
try:
    B.build_prompt("DOC-99"); refused = False
except SystemExit:
    refused = True
check("build: unknown document refused", refused)

# ================================================================== 3. schema_v3.json
print("\n== schema_v3.json")
schema = json.loads((HERE / "schema_v3.json").read_text(encoding="utf-8"))
props = schema.get("properties", {})
check("schema: type object, additionalProperties false", schema.get("type") == "object"
      and schema.get("additionalProperties") is False)
check("schema: properties are exactly the six keys, in order", list(props) == KEYS, list(props))
check("schema: required = the six keys, in order", schema.get("required") == KEYS)
check("schema: five scores are integer, minimum 0, maximum 4",
      all(props[k] == {"type": "integer", "minimum": 0, "maximum": 4} or
          {kk: props[k].get(kk) for kk in ("type", "minimum", "maximum")} == {"type": "integer", "minimum": 0, "maximum": 4}
          for k in SCORE_KEYS))
check("schema: flaw_description is a string with minLength 1",
      props["flaw_description"].get("type") == "string" and props["flaw_description"].get("minLength") == 1)
check("schema: no 'total' anywhere", "total" not in json.dumps(schema).lower())
check("schema: parser KEYS equal the schema keys", list(P.KEYS) == KEYS)

# ================================================================== 4. settings_v3.json
print("\n== settings_v3.json")
settings = json.loads((HERE / "settings_v3.json").read_text(encoding="utf-8"))


def all_keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k; yield from all_keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from all_keys(v)


ks = set(all_keys(settings))
check("settings: no 'temperature' key anywhere (left out)", "temperature" not in ks)
check("settings: no 'reasoning_effort' or 'reasoning' key anywhere (model defaults)",
      not ({"reasoning_effort", "reasoning"} & ks))
models = {m["id"]: m for m in settings["models"]}
check("settings: the 3 study models + the Flash-Lite re-run",
      set(models) == {"google/gemini-3.8-flash", "mistral-5-nano", "qwen/qwen4-35b-a3b", "google/gemini-3.5-flash-lite"},
      sorted(models))
for gid in ("google/gemini-3.8-flash", "google/gemini-3.5-flash-lite"):
    check(f"settings: {gid} pinned to Google AI Studio (google-ai-studio), fallbacks off",
          models[gid].get("provider_pin") == "google-ai-studio" and models[gid].get("allow_fallbacks") is False, models[gid].get("provider_pin"))
check("settings: Qwen pinned to Alibaba, fallbacks off",
      models["qwen/qwen4-35b-a3b"].get("provider_pin") == "alibaba" and models["qwen/qwen4-35b-a3b"].get("allow_fallbacks") is False)
check("settings: Nano called at Mistral directly", models["mistral-5-nano"].get("route") == "mistral")
pages = ROOT / "paid_plan_2026-12-21/public_pages"
ep_max = {}
for mid, f in [("google/gemini-3.8-flash", "endpoints_google_gemini-3.8-flash_2026-12-21.json"),
               ("google/gemini-3.5-flash-lite", "endpoints_google_gemini-3.5-flash-lite_2026-12-21.json"),
               ("qwen/qwen4-35b-a3b", "endpoints_qwen_qwen4-35b-a3b_2026-12-21.json")]:
    eps = json.loads((pages / f).read_text(encoding="utf-8"))["data"]["endpoints"]
    if mid.startswith("qwen"):
        eps = [e for e in eps if e["provider_name"] == "Alibaba"]
    else:
        eps = [e for e in eps if e.get("tag") == "google-ai-studio"]
        check(f"settings: {mid} has exactly one 'google-ai-studio' endpoint in the saved page", len(eps) == 1)
    ep_max[mid] = min(e["max_completion_tokens"] for e in eps)
nano_html = (pages / "mistral_docs_models_mistral-5-nano_2026-12-21.html").read_text(encoding="utf-8")
ep_max["mistral-5-nano"] = 256000 if '\\"maxOutputTokens\\":256000' in nano_html else None
for mid, m in models.items():
    check(f"settings: {mid} max_tokens = the largest output its endpoint allows ({ep_max[mid]})",
          m.get("max_tokens") == ep_max[mid], m.get("max_tokens"))
PILOT_MAX_THINK, PILOT_MAX_VISIBLE = 48592, 648     # pilot 5: Muse max thinking, Nemotron max visible
check("settings: every max_tokens >= 1.3 x (largest pilot thinking + largest pilot visible reply)",
      all(m["max_tokens"] >= 1.3 * (PILOT_MAX_THINK + PILOT_MAX_VISIBLE) for m in models.values()))
check("settings: every model says why its max_tokens was chosen and what it does by default",
      all(m.get("max_tokens_why") and m.get("defaults_when_not_set") for m in models.values()))
check("settings: response format = schema_v3.json", settings.get("response_format", {}).get("schema_file") == "schema_v3.json")
check("settings: marked DRAFT, not frozen", "DRAFT" in settings.get("status", ""))

# ================================================================== 5. parser: good replies
print("\n== parse_reply_v3.py: replies that must be ok")
D3 = ('1. "Revenue rose 12% to EUR 40 million." - The financial summary says revenue fell.\n'
      '2. "The company has no debt." - The cash section lists a bank loan.\n'
      '3. "Founded in 1998." - The history section says 2001.')
D3_PROBS = ['"Revenue rose 12% to EUR 40 million." - The financial summary says revenue fell.',
            '"The company has no debt." - The cash section lists a bank loan.',
            '"Founded in 1998." - The history section says 2001.']
r = P.parse(reply(D3))
check("ok: clean reply -> ok", r["status"] == "ok", r["issues"])
check("ok: scores read as given", r["scores"] == dict(zip(SCORE_KEYS, SCORES)), r["scores"])
check("ok: total = sum of the five = 13", r["total"] == 13)
check("ok: three problems, numbers removed, text exact", r["problems"] == D3_PROBS, r["problems"])
check("ok: n_problems 3, no_problems False", r["n_problems"] == 3 and r["no_problems"] is False)
check("ok: no stated total field from the model", "stated_total" not in r or r["stated_total"] is None)
r = P.parse(reply("None"))
check('ok: "None" -> ok, no problems, no_problems True',
      r["status"] == "ok" and r["problems"] == [] and r["n_problems"] == 0 and r["no_problems"] is True, r)
r = P.parse(reply("none."))
check('ok: "none." -> ok (as v2) with a note', r["status"] == "ok" and r["problems"] == [] and r["notes"], r)
r = P.parse("\n  " + reply(D3, indent=2) + "\n\n")
check("ok: blank space or newlines around the JSON, pretty-printed -> ok", r["status"] == "ok" and r["n_problems"] == 3, r["issues"])
obj = json.loads(reply(D3)); shuffled = {k: obj[k] for k in reversed(KEYS)}
r = P.parse(json.dumps(shuffled))
check("ok: keys in another order -> ok, values read by name, with a note",
      r["status"] == "ok" and r["total"] == 13 and any("order" in n for n in r["notes"]), r)
r = P.parse(reply("1. A - x\n   continues here\n2. B - y"))
check("ok: continuation line joined with one space (as v2)", r["problems"] == ["A - x continues here", "B - y"], r["problems"])
r = P.parse(reply('1. **"A."** - wrong\n2. "B." - wrong'))
check("ok: markdown bold removed (as v2) with a note", r["problems"] == ['"A." - wrong', '"B." - wrong'] and r["notes"], r)
r = P.parse(reply("1. A - x\r\n2. B - y"))
check("ok: CRLF inside the string treated as LF (as v2)", r["status"] == "ok" and r["problems"] == ["A - x", "B - y"])

print("\n== numbering that could confuse the splitter")
DD = ('1. "Sales grew 2. 5% in the second half." - The table says 25%.\n'
      '2. "The plant opened in 2019. 3. new lines followed." - The plant opened in 2020.')
r = P.parse(reply(DD))
check('confuse: "2." and "2019. 3." INSIDE a line do not split', r["status"] == "ok" and r["n_problems"] == 2
      and r["problems"][1] == '"The plant opened in 2019. 3. new lines followed." - The plant opened in 2020.', r)
r = P.parse(reply('1. "Revenue rose in\n2019. Profit fell." - wrong year\n2. B - y'))
check('confuse: a wrapped line that STARTS with "2019. " -> needs a look (numbers 1, 2019, 2), never guessed',
      r["status"] == "needs a look" and has_issue(r, "problem numbers are [1, 2019, 2]"), r["issues"])
r = P.parse(reply('1. "We grew in two steps:\n2. we bought a rival." - unclear\n2. B - y'))
check('confuse: a copied sentence broken so a line starts "2." -> needs a look (1, 2, 2)',
      r["status"] == "needs a look" and has_issue(r, "problem numbers are [1, 2, 2]"), r["issues"])
r = P.parse(reply("1. A - x\n3. B - y"))
check("confuse: gap 1, 3 -> needs a look", r["status"] == "needs a look" and has_issue(r, "[1, 3]"))
r = P.parse(reply("2. A - x\n3. B - y"))
check("confuse: starts at 2 -> needs a look", r["status"] == "needs a look")
r = P.parse(reply("Here are the problems:\n1. A - x"))
check("confuse: text before item 1 -> needs a look", r["status"] == "needs a look" and has_issue(r, "not a numbered item"))
r = P.parse(reply("None\n1. A - x"))
check('confuse: "None" followed by more text -> needs a look', r["status"] == "needs a look" and has_issue(r, '"None" is followed'))
r = P.parse(reply("1) A - x\n2) B - y"))
check('confuse: "1)" numbering accepted (as v2)', r["status"] == "ok" and r["problems"] == ["A - x", "B - y"])

print("\n== escaped quotes, Arabic and Telugu")
DQ = '1. "He said "no" twice." - quoted wrongly\n2. "Profit was "strong"." - it fell'
raw = reply(DQ)
check('quotes: in the raw JSON the inner quote marks are written as \\"', raw.count('\\"') == 8, raw)
r = P.parse(raw)
check('quotes: escaped quote marks come out as plain " characters, 2 problems',
      r["status"] == "ok" and r["problems"] == ['"He said "no" twice." - quoted wrongly', '"Profit was "strong"." - it fell'], r)
raw2 = ('{"company_and_products": 4, "target_market_and_customers": 3, "competition": 2, "strategy_and_growth_plans": 3, '
        '"financial_summary": 1, "flaw_description": "1. \\"A \\\\\\"b\\\\\\" c.\\" - x"}')
r = P.parse(raw2)
check('quotes: a written backslash before a quote survives (\\\\\\" in JSON -> \\" in text)',
      r["status"] == "ok" and r["problems"] == ['"A \\"b\\" c." - x'], r)
AR = '1. "ارتفعت الإيرادات بنسبة 12٪." - The table shows a fall.\n2. "الشركة ليس لديها ديون." - A loan is listed.'
TE = '1. "ఆదాయం 12% పెరిగింది." - The table shows a fall.\n2. "సంస్థకు అప్పులు లేవు." - A loan is listed.'
for name, desc in (("Arabic", AR), ("Telugu", TE)):
    plain, escaped = reply(desc, ensure_ascii=False), reply(desc, ensure_ascii=True)
    check(f"{name}: \\u-escaped text differs from plain letters as raw JSON", plain != escaped and "\\u" in escaped)
    rp, re_ = P.parse(plain), P.parse(escaped)
    check(f"{name}: plain letters and \\u codes give the same parse, ok, 2 problems",
          rp == re_ and rp["status"] == "ok" and rp["n_problems"] == 2, (rp["issues"], re_["issues"]))
    check(f"{name}: problem text keeps the original letters exactly", rp["problems"][0] == desc.split("\n")[0][3:])

# ================================================================== 6. parser: needs a look
print("\n== parse_reply_v3.py: replies that must be 'needs a look' (reason given, nothing guessed)")
for bad, label in (('"3"', 'the text "3"'), ("5", "5"), ("-1", "-1"), ("3.5", "3.5"), ("true", "true"),
                   ("false", "false"), ("null", "null"), ("3.0", "3.0"), ("[3]", "[3]"), ('"three"', '"three"')):
    txt = reply(D3).replace('"competition": 2', '"competition": ' + bad)
    r = P.parse(txt)
    check(f"score: competition = {label} -> needs a look, competition None, total None, other scores kept",
          r["status"] == "needs a look" and r["scores"]["competition"] is None and r["total"] is None
          and r["scores"]["company_and_products"] == 4 and has_issue(r, '"competition"'), (r["issues"], r["scores"]))
obj = json.loads(reply(D3)); del obj["financial_summary"]
r = P.parse(json.dumps(obj))
check('keys: missing "financial_summary" -> needs a look, total None',
      r["status"] == "needs a look" and has_issue(r, 'missing key "financial_summary"') and r["total"] is None, r["issues"])
obj = json.loads(reply(D3)); del obj["flaw_description"]
r = P.parse(json.dumps(obj))
check('keys: missing "flaw_description" -> needs a look, no problems', r["status"] == "needs a look"
      and has_issue(r, 'missing key "flaw_description"') and r["problems"] == [])
obj = json.loads(reply(D3)); obj["total"] = 13
r = P.parse(json.dumps(obj))
check('keys: extra "total" -> needs a look', r["status"] == "needs a look" and has_issue(r, 'extra key "total"'))
obj = json.loads(reply(D3)); obj["Competition"] = obj.pop("competition")
r = P.parse(json.dumps(obj))
check('keys: "Competition" (capital C) -> needs a look: missing + extra', r["status"] == "needs a look"
      and has_issue(r, 'missing key "competition"') and has_issue(r, 'extra key "Competition"'))
dup = reply(D3).replace('"competition": 2,', '"competition": 2, "competition": 4,')
r = P.parse(dup)
check("keys: a key written twice -> needs a look, value not picked", r["status"] == "needs a look"
      and has_issue(r, '"competition" appears more than once') and r["scores"]["competition"] is None, r)
r = P.parse(json.dumps([json.loads(reply(D3))]))
check("json: a list, not an object -> needs a look", r["status"] == "needs a look" and has_issue(r, "not an object"))
r = P.parse(reply(D3).replace('"competition": 2,', '"competition": 2,,'))
check("json: broken JSON -> needs a look", r["status"] == "needs a look" and has_issue(r, "broken JSON"))
r = P.parse(reply(D3).replace('"competition": 2', '"competition": NaN'))
check("json: NaN -> needs a look", r["status"] == "needs a look" and r["scores"]["competition"] is None)
r = P.parse("```json\n" + reply(D3) + "\n```")
check("json: inside ```json fences -> needs a look, nothing read", r["status"] == "needs a look"
      and has_issue(r, "code fences") and r["total"] is None and r["problems"] == [])
r = P.parse("```\n" + reply(D3) + "\n```")
check("json: inside plain ``` fences -> needs a look", r["status"] == "needs a look" and has_issue(r, "code fences"))
r = P.parse("Here is my review:\n" + reply(D3))
check("json: text before the JSON -> needs a look, nothing read", r["status"] == "needs a look"
      and has_issue(r, "text before the JSON") and r["total"] is None and r["problems"] == [])
r = P.parse(reply(D3) + "\nHope this helps!")
check("json: text after the JSON -> needs a look, nothing read", r["status"] == "needs a look"
      and has_issue(r, "text after the JSON") and r["total"] is None)
r = P.parse(reply(D3) + reply(D3))
check("json: two JSON objects -> needs a look", r["status"] == "needs a look" and has_issue(r, "text after the JSON"))
r = P.parse("I could not score this overview.")
check("json: no JSON at all -> needs a look", r["status"] == "needs a look" and has_issue(r, "no JSON object"))
for empty in ("", "   \n"):
    r = P.parse(empty)
    check(f"json: empty reply {empty!r} -> needs a look", r["status"] == "needs a look" and has_issue(r, "empty reply"))
r = P.parse(None)
check("json: reply None -> needs a look", r["status"] == "needs a look" and has_issue(r, "empty reply"))
for fdv, lab in (("", "empty string"), ("   \n ", "blank string")):
    r = P.parse(reply(fdv))
    check(f"flaw_description: {lab} -> needs a look", r["status"] == "needs a look" and has_issue(r, "flaw_description is empty"))
for fdv, lab in ((None, "null"), (["1. A - x"], "a list"), (3, "a number")):
    obj = json.loads(reply("x")); obj["flaw_description"] = fdv
    r = P.parse(json.dumps(obj))
    check(f"flaw_description: {lab} -> needs a look", r["status"] == "needs a look"
          and has_issue(r, "flaw_description is not a string") and r["problems"] == [])
full = reply(D3)
cut_all = True
for n in (1, 10, len(full) // 2, len(full) - 30, len(full) - 1):
    rc = P.parse(full[:n])
    cut_all &= rc["status"] == "needs a look" and rc["total"] is None and rc["problems"] == []
check("cut off: the reply cut at 5 points -> always needs a look, nothing read", cut_all)
rc = P.parse(full[:len(full) - 30])
check("cut off: reason says the JSON is not closed", has_issue(rc, "cut off"), rc["issues"])
r = P.parse(full, finish_reason="length")
check('cut off: complete JSON but finish_reason "length" -> needs a look', r["status"] == "needs a look"
      and has_issue(r, "finish_reason"))
r = P.parse(full, finish_reason="stop")
check('finish_reason "stop" -> ok', r["status"] == "ok")
r = P.parse("\ufeff" + full)
check("json: byte-order mark before the JSON -> needs a look (text before)", r["status"] == "needs a look")

# ================================================================== 7. KEY TEST: judge input identical to v2 path
print("\n== KEY TEST: same problems -> judge input byte-for-byte the same as from a v2-style reply")
FLAWS = [dict(changed_sentence=f"Changed sentence {i}.", other_sentence=f"Other sentence {i}.", clash=f"Clash {i}.")
         for i in range(1, 5)]
EQ_CASES = {
    "three problems": D3,
    "none": "None",
    "none. lower": "none.",
    "continuation lines": "1. A - x\n   continues here\n2. B - y",
    "bold": '1. **"A."** - wrong\n2. "B." - wrong',
    "numbers inside lines": DD,
    "Arabic": AR,
    "Telugu": TE,
    "escaped quotes": DQ,
    "1) numbering": "1) A - x\n2) B - y",
    "blank lines between items": "1. A - x\n\n2. B - y\n",
    "long single problem": "1. " + "word " * 200 + "- too long",
    "wrapped 2019 (needs a look)": '1. "Revenue rose in\n2019. Profit fell." - wrong year\n2. B - y',
    "gap (needs a look)": "1. A - x\n3. B - y",
    "text first (needs a look)": "Here:\n1. A - x",
    "None then text (needs a look)": "None\n1. A - x",
}
for name, desc in EQ_CASES.items():
    r2, r3 = V2.parse(v2_reply(desc)), P.parse(reply(desc))
    same_probs = r2["problems"] == r3["problems"] and r2["n_problems"] == r3["n_problems"]
    same_status = (r2["status"] == "ok") == (r3["status"] == "ok")
    check(f"key [{name}]: v2 and v3 give the same problem list and the same ok / needs-a-look",
          same_probs and same_status, (r2["problems"][:2], r3["problems"][:2], r2["issues"], r3["issues"]))
    if r2["status"] == "ok":
        m2, m3 = J.user_message(FLAWS, r2), J.user_message(FLAWS, r3)
        check(f"key [{name}]: judge message byte-for-byte identical", m2.encode("utf-8") == m3.encode("utf-8"))
        probs = r2["problems"]
        lit = ("(no problems listed)" if not probs else "\n".join(f"{i}. {p}" for i, p in enumerate(probs, 1)))
        blocks = [f"{lab}\nCHANGED SENTENCE: {f['changed_sentence']}\nOTHER SENTENCE: {f['other_sentence']}\nCLASH: {f['clash']}"
                  for lab, f in zip(["F1", "F2", "F3", "F4"], FLAWS)]
        ref = ("PLANTED FLAWS (use these ids in your JSON: F1, F2, F3, F4)\n\n" + "\n\n".join(blocks)
               + "\n\nREVIEWER'S NUMBERED PROBLEM LIST\n" + lit)
        check(f"key [{name}]: message equals the v7 layout rebuilt by hand", m3 == ref)
J_SRC = (HERE / "judge_input_v3.py").read_text(encoding="utf-8")
V7_LINES = ['problems = "(no problems listed)"',
            'problems = "\\n".join(f"{i}. {p}" for i, p in enumerate(rep["problems"], 1))',
            'blocks = [f"{lab}\\nCHANGED SENTENCE: {f[\'changed_sentence\']}\\nOTHER SENTENCE: {f[\'other_sentence\']}\\nCLASH: {f[\'clash\']}"',
            'for lab, f in zip(LABELS, fl)]',
            'user = ("PLANTED FLAWS (use these ids in your JSON: F1, F2, F3, F4)\\n\\n" + "\\n\\n".join(blocks)',
            '+ "\\n\\nREVIEWER\'S NUMBERED PROBLEM LIST\\n" + problems)',
            'LABELS = ["F1", "F2", "F3", "F4"]']
for ln in V7_LINES:
    check(f"key: judge_input_v3.py copies the v7 line unchanged: {ln[:60]}", ln in V7_SRC and ln in J_SRC,
          ("in v7" if ln in V7_SRC else "NOT in v7", "in v3" if ln in J_SRC else "NOT in v3"))

# ================================================================== 8. judge_input_v3.py
print("\n== judge_input_v3.py")
good = P.parse(reply(D3))
for label, rep in (("needs a look", P.parse(reply("1. A - x\n3. B - y"))),
                   ("problem count mismatch", dict(good, n_problems=2))):
    try:
        J.user_message(FLAWS, rep); refused = False
    except ValueError:
        refused = True
    check(f"judge: refuses a reply with {label}", refused)
try:
    J.user_message(FLAWS[:3], good); refused = False
except ValueError:
    refused = True
check("judge: refuses unless exactly 4 flaws", refused)
m = J.user_message(FLAWS, P.parse(reply("None")))
check('judge: no problems -> "(no problems listed)"', m.endswith("REVIEWER'S NUMBERED PROBLEM LIST\n(no problems listed)"))
m = J.user_message(FLAWS, good)
check("judge: message holds no score, total or key name", not any(k in m for k in KEYS) and "13" not in m and "/4" not in m)
rec = J.to_parsed_record("CALL-1", "DOC-01", "model-x", 1, good)
PARSED_KEYS = ['call_id', 'doc', 'model', 'replica', 'parse_status', 'scores', 'total', 'stated_total',
               'total_differs', 'n_problems', 'problems']
check("judge: parsed record has the same fields, in the same order, as parsed_pilot_2026-12-16.jsonl",
      list(rec) == PARSED_KEYS, list(rec))
check("judge: parsed record scores keyed by the v2 criterion names, in order",
      list(rec["scores"]) == V2_NAMES and list(rec["scores"].values()) == SCORES)
check("judge: parsed record total 13, stated_total None, total_differs None, parse_status ok",
      rec["total"] == 13 and rec["stated_total"] is None and rec["total_differs"] is None and rec["parse_status"] == "ok")
check("judge: parsed record serialises to one JSON line", "\n" not in json.dumps(rec, ensure_ascii=False))

# ================================================================== 9. safety
print("\n== safety")
SRC = {n: (HERE / n).read_text(encoding="utf-8") for n in ("parse_reply_v3.py", "build_prompt_v3.py", "judge_input_v3.py")}
for n, s in SRC.items():
    check(f"safety: {n} has no network, key or .env code",
          not re.search(r"urllib|requests|socket|http\.client|\.env|API_KEY|getenv|environ", s))
    check(f"safety: {n} writes no files", not re.search(r"write_text|write_bytes|open\([^)]*['\"][wa]", s))
for p, h in READ_ONLY.items():
    check(f"safety: {p.relative_to(ROOT).as_posix()} unchanged", sha(p) == h)
check("safety: 24 documents unchanged", all(sha(d) == h for d, h in DOC_HASHES_BEFORE.items()))
check("safety: no __pycache__ created", all(d.exists() == PYCACHE_BEFORE[d] for d in PYCACHE_DIRS))

n_pass = sum(RESULTS)
print(f"\n{n_pass}/{len(RESULTS)} passed")
sys.exit(0 if n_pass == len(RESULTS) else 1)
