"""paid_test_rev1.py (paid_test_2026-12-21, rev1 2026-12-22): the 2-call test per paid model with prompt_v3. Test
replies are NOT study data. rev1 of paid_test.py (kept unchanged); same requests, cap, order and rerun rule.

  python -I paid_test_rev1.py --dry-run --model <id>         no key, no network, writes nothing: shows the request
                                                             shape, max_tokens, worst cases, cap, rerun and order state
  python -I paid_test_rev1.py --run --model <id> --i-approve the real test for ONE model: DOC-14, then DOC-08
  python -I paid_test_rev1.py --balance                      read only: ONE GET to OpenRouter /key (no model call, no
                                                             cost, 60 s, no retry); prints 4 lines (usage, limit, limit
                                                             remaining, free-tier key); the label is dropped unread;
                                                             writes nothing

rev1 changes: (1) every OpenRouter balance read (before, after, after the re-read) is printed: usage, limit, limit
remaining; a key with no limit prints "limit: none set (our $1.25 cap is the guard)" and is NOT stopped for that.
(2) The spend stop is ONE-WAY. After the run: usage change vs summed cost. Within $0.001 -> match. Any mismatch or a
failed read -> wait 60 s, re-read once, then: rise MORE than summed cost + $0.001 -> ALARM_STOP.json; read failed
again -> ALARM_STOP.json (the spend cannot be checked); rise SMALLER -> a note in the log and on screen, no stop.
(3) --balance (above).

Models, in this order (each runs alone, each needs the user's separate OK; a model is refused until every model
before it has a finished run): qwen/qwen4-35b-a3b (OpenRouter, Alibaba), mistral-5-nano (Mistral direct),
google/gemini-3.8-flash (OpenRouter, Google AI Studio), google/gemini-3.5-flash-lite (OpenRouter, Google AI Studio).

Requests: one user message = the built prompt_v3 prompt (hash-pinned), max_tokens from settings_v3.json, strict
json_schema = schema_v3.json unchanged. OpenRouter also: provider order [pin], allow_fallbacks false,
require_parameters true, usage include true. NO temperature, reasoning, seed or top_p: the models' defaults.
Timeout 1,800 s, ONE attempt, no retry. Any error stops that model. Call 2 is sent only if call 1 is fully ok.

Spend: cap $1.25 for the whole test (all logs counted). Before each call: spent + worst case (prompt chars / 2 x input
price + max_tokens x output price) must stay within the cap, or nothing is sent. Cost after each call: OpenRouter
usage.cost (else computed from tokens); Mistral computed (prompt x $0.105/M + completion x $0.30/M; completion
includes thinking). OpenRouter balance (GET /key: only usage, usage_daily, limit, limit_remaining are kept; the label
field is dropped unread) before and after, each printed; the one-way spend rule of rev1 (above) decides; ALARM_STOP.json
-> every later run is refused. Both after-reads are logged.

Never twice: a model is run again only if EVERY earlier call for it was rejected before the model answered (HTTP 400
or above, no token counts, no reply): the check C rule, mistral_check.c_rerun_allowed, unchanged.
Key: loaded like mistral_check / flint_call (the environment first, else the one matching line of the key file); only
the key the model needs. Everything printed or logged passes through mistral_check.KeyScrub. Raw responses are saved
byte for byte (scrubbed copy only if a key piece appears in them, marked raw_scrubbed).
Read only and hash-pinned: prompt_v3 files, the 2 documents, judge inputs, v2 parser, mistral_check.py.
Files written (this folder only): logs/<model>.jsonl (append only), raw/<model>_<doc>_try<n>.json, ALARM_STOP.json.
"""
import argparse, hashlib, importlib.util, json, math, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ENV_FILE = ROOT / ".env"

CAP_USD = 1.25
TIMEOUT = 1800
SMALL_TIMEOUT = 60                       # balance and generation reads (GET, no prompt)
DOCS = ("DOC-14", "DOC-08")
QWEN, NANO, GEM, LITE = "qwen/qwen4-35b-a3b", "mistral-5-nano", "google/gemini-3.8-flash", "google/gemini-3.5-flash-lite"
ORDER = (QWEN, NANO, GEM, LITE)
NANO_ALLOWLIST = ("mistral-5-nano",)
RECHECK_WAIT = 60
SPEND_TOLERANCE = 0.001
OR_BASE = "https://openrouter.ai/api/v1"
OR_CHAT, OR_KEY, OR_GEN = OR_BASE + "/chat/completions", OR_BASE + "/key", OR_BASE + "/generation"
MI_CHAT = "https://api.mistral.ai/v1/chat/completions"
MODELS = {   # prices per token (USD) from the saved public pages, paid_plan_2026-12-21/public_pages
    QWEN: dict(route="openrouter", key_name="OPENROUTER_API_KEY", slug="alibaba", provider_name="Alibaba",
               price_in=0.06e-6, price_out=0.36e-6),
    NANO: dict(route="mistral", key_name="MISTRAL_API_KEY", price_in=0.105e-6, price_out=0.30e-6),
    GEM: dict(route="openrouter", key_name="OPENROUTER_API_KEY", slug="google-ai-studio", provider_name="Google AI Studio",
              price_in=0.75e-6, price_out=3.75e-6),
    LITE: dict(route="openrouter", key_name="OPENROUTER_API_KEY", slug="google-ai-studio", provider_name="Google AI Studio",
               price_in=0.30e-6, price_out=2.50e-6),
}
PINS = {
    "prompt_v3_2026-12-21/prompt_v3.txt": "63e78840e659b2bb0673a3f4d4690ab408eaa0ea749bc9cfd32e9f2601f5d02e",
    "prompt_v3_2026-12-21/marking_scheme_v3.txt": "da719508b63a783f5fcfda5f8f11754431cf3729b261dca17bc90e767421eb7d",
    "prompt_v3_2026-12-21/schema_v3.json": "0864051f998197cf1cedee745bcf21eb38e235fda679a00ddcac4aa08c31f479",
    "prompt_v3_2026-12-21/settings_v3.json": "87f28e9a3c73d78c12ca149ff4dd51f004f3d5ad35447cf2797f3d1992cec695",
    "prompt_v3_2026-12-21/build_prompt_v3.py": "c278ab00a5910e2c0241cdd24f186783daf0a9123dc3cc09ed80f19c54875b37",
    "prompt_v3_2026-12-21/parse_reply_v3.py": "be0f14c78082300f8b653493dd4dcaa2d106e3eeb20cf4c88247469821f352c4",
    "prompt_v3_2026-12-21/judge_input_v3.py": "8240ce4649a1f0fccf58a0d229eeb518da796ac516ce919f0d663e7ed25c907e",
    "prompt_v3_2026-12-21/build_report_2026-12-21_rev1.txt": "ad06ff6475e0a834a63a20a7e08b2c3b2f18fba51c64136b7427d3c97a2928e7",
    "corpus_main/flaw_build/flawed/DOC-14/document.txt": "83a09790c6e459bc3524e9ef2b7829a70085dc9f0dc7b4fd7c29a072f6d68795",
    "corpus_main/flaw_build/flawed/DOC-08/document.txt": "4d921c83ff48aa2c84562d3ec7646ab9f4ae396dbdb8dd371b794cba9785a586",
    "judge_2026-12-16/judge_inputs_2026-12-16.jsonl": "0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c",
    "parser_fix_2026-12-16/parse_reply_2026-12-16.py": "0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74",
    "mistral_check_2026-12-21/mistral_check.py": "570339bf293b0a5aa60e9b96984709168f002a3e32437db03c9c4276d7d2972f",
}
BUILT_PROMPT_SHA = {"DOC-14": "651b6eff008cb1adff59894cb02198c4246e357b84d09d16d9004ab48d5cea25",
                    "DOC-08": "4bf803e31af2196e1393179c79ee575d5ed60f5c2b4872ecd796f4e7d3188b33"}
ALARM = "ALARM_STOP.json"
CALL_EVENTS = {"started", "result", "rerun_allowed"}
RERUN_NOTE = ("rerun allowed because every earlier call for this model was rejected before the model answered "
              "(HTTP 400 or above, no token counts, no reply)")


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check_pins(pins=None):
    """List of pinned inputs whose hash differs (or that are missing)."""
    bad = []
    for rel, h in (PINS if pins is None else pins).items():
        p = ROOT / rel
        if not p.is_file() or _sha(p) != h:
            bad.append(rel)
    return bad


def _load(name, rel):
    if _sha(ROOT / rel) != PINS[rel]:
        raise SystemExit(f"STOP: {rel} hash differs from the pinned value; nothing imported")
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


M = _load("mistral_check_readonly", "mistral_check_2026-12-21/mistral_check.py")   # KeyScrub, logs, c_rerun_allowed
B = _load("build_prompt_v3_readonly", "prompt_v3_2026-12-21/build_prompt_v3.py")
P = _load("parse_reply_v3_readonly", "prompt_v3_2026-12-21/parse_reply_v3.py")
J = _load("judge_input_v3_readonly", "prompt_v3_2026-12-21/judge_input_v3.py")
V2 = _load("parse_reply_v2_readonly", "parser_fix_2026-12-16/parse_reply_2026-12-16.py")
for _rel in ("prompt_v3_2026-12-21/schema_v3.json", "prompt_v3_2026-12-21/settings_v3.json"):
    if _sha(ROOT / _rel) != PINS[_rel]:
        raise SystemExit(f"STOP: {_rel} hash differs from the pinned value")
SCHEMA = json.loads((ROOT / "prompt_v3_2026-12-21/schema_v3.json").read_text(encoding="utf-8"))
SETTINGS = {m["id"]: m for m in json.loads((ROOT / "prompt_v3_2026-12-21/settings_v3.json").read_text(encoding="utf-8"))["models"]}


# ---------------------------------------------------------------- small helpers
def safe(model):
    return re.sub(r"[^A-Za-z0-9._-]", "_", model)


def one_line(s, n=300):
    return re.sub(r"\s+", " ", str(s))[:n]


def load_key(name, env_file=ENV_FILE):
    """Only the named key: the environment first, else the one matching line of the key file. Nothing else is kept."""
    k = os.environ.get(name, "")
    if not k and Path(env_file).is_file():
        for ln in Path(env_file).read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:export\s+)?" + re.escape(name) + r"\s*=\s*(.*)\s*$", ln)
            if m:
                k = m.group(1).strip().strip('"').strip("'")
                break
    return k


def max_tokens(model):
    return SETTINGS[model]["max_tokens"]


def build_prompt(doc):
    return B.build_prompt(doc)


def doc_text(doc):
    return (B.FLAWED / doc / "document.txt").read_bytes().decode("utf-8").replace("\r\n", "\n")


def worst_case(model, prompt):
    m = MODELS[model]
    return math.ceil(len(prompt) / 2) * m["price_in"] + max_tokens(model) * m["price_out"]


def spent_total(out_dir):
    total = 0.0
    for p in sorted((Path(out_dir) / "logs").glob("*.jsonl")):
        for r in M.read_log(p):
            if r.get("event") == "result" and isinstance(r.get("cost_usd"), (int, float)):
                total += r["cost_usd"]
    return total


def flaws_for(doc):
    rows = [json.loads(x) for x in (ROOT / "judge_2026-12-16/judge_inputs_2026-12-16.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return [r for r in rows if r["doc"] == doc]


def build_body(model, prompt):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens(model),
            "response_format": {"type": "json_schema", "json_schema": {"name": "review_v3", "strict": True, "schema": SCHEMA}}}
    if MODELS[model]["route"] == "openrouter":
        body["provider"] = {"order": [MODELS[model]["slug"]], "allow_fallbacks": False, "require_parameters": True}
        body["usage"] = {"include": True}
    return body


def send(opener, req, timeout):
    """One attempt (same as mistral_check.send, with the timeout as a parameter). Never retries."""
    try:
        with opener(req, timeout=timeout) as r:
            return r.status, r.read(), None
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        return e.code, body, None
    except Exception as e:                                           # timeout, no connection, ...
        return None, None, f"{type(e).__name__}: {e}"


def get_json(opener, url, key, scrub):
    """GET with the key in a header. Returns (dict or None, error text or None)."""
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key}, method="GET")
    status, raw, err = send(opener, req, SMALL_TIMEOUT)
    if status != 200:
        return None, one_line(scrub.text(err or f"HTTP {status}: " + (raw or b"").decode("utf-8", "replace")))
    try:
        return json.loads(raw.decode("utf-8")), None
    except Exception as e:
        return None, f"unreadable body ({type(e).__name__})"


def read_balance(opener, key, scrub):
    """OpenRouter /key: keep ONLY usage, usage_daily, limit, limit_remaining. The label field is never kept."""
    d, err = get_json(opener, OR_KEY, key, scrub)
    data = (d or {}).get("data") if isinstance(d, dict) else None
    if not isinstance(data, dict):
        return {}, err or "no data in the /key reply"
    kept = {k: data.get(k) for k in ("usage", "usage_daily", "limit", "limit_remaining")}
    if not isinstance(kept["usage"], (int, float)) or isinstance(kept["usage"], bool):
        return kept, "usage missing in the /key reply"
    return kept, None


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _money(v):
    return f"${v:.6f}" if _num(v) else str(v)


NONE_SET = f"limit: none set (our ${CAP_USD} cap is the guard)"


def balance_text(bal):
    """'usage $X | limit $Y | limit remaining $Z', or with NONE_SET when the key has no limit (null or empty)."""
    lim = bal.get("limit")
    if lim is None or lim == "":
        return f"usage {_money(bal.get('usage'))} | {NONE_SET} | limit remaining: none"
    return f"usage {_money(bal.get('usage'))} | limit {_money(lim)} | limit remaining {_money(bal.get('limit_remaining'))}"


def spend_verdict(change, run_cost, err):
    """match / smaller / bigger / read_failed. Only bigger (after the re-read) or read_failed (twice) stops."""
    if err or change is None:
        return "read_failed"
    if change > run_cost + SPEND_TOLERANCE:
        return "bigger"
    if change < run_cost - SPEND_TOLERANCE:
        return "smaller"
    return "match"


# ---------------------------------------------------------------- balance mode (read only, one GET, writes nothing)
def balance_mode(env_file, opener):
    """ONE GET to OpenRouter /key with OPENROUTER_API_KEY. Keeps only usage, limit, limit_remaining, is_free_tier
    (the label is never kept). Prints 4 lines; on any failure ONE scrubbed STOP line. Writes nothing, never retries."""
    key = load_key("OPENROUTER_API_KEY", env_file)
    say = M.sayer(M.KeyScrub([key] if key else []))
    if not key:
        say("[balance] STOP: OPENROUTER_API_KEY not found; nothing sent"); return 1
    d, err = get_json(opener, OR_KEY, key, M.KeyScrub([key]))
    data = (d or {}).get("data") if isinstance(d, dict) else None
    if err or not isinstance(data, dict):
        say(f"[balance] STOP: key info read failed ({err or 'no data in the /key reply'}); no retry"); return 1
    kept = {k: data.get(k) for k in ("usage", "limit", "limit_remaining", "is_free_tier")}
    lim = kept["limit"]
    no_limit = lim is None or lim == ""
    ft = kept["is_free_tier"]
    say(f"[balance] usage: {_money(kept['usage'])}")
    say("[balance] " + (NONE_SET if no_limit else f"limit: {_money(lim)}"))
    say("[balance] limit remaining: " + ("none (no limit set)" if no_limit else _money(kept["limit_remaining"])))
    say("[balance] free-tier key: " + ("yes" if ft is True else "no" if ft is False else "unknown"))
    return 0


def read_parts(content):
    """Reply text. A string is used as is. A list of parts: ONLY parts of type "text" are kept, joined in order with
    nothing between; "thinking" parts are skipped. Returns (text or None, issues, notes); never guesses."""
    issues, notes = [], []
    if content is None:
        return None, ["no content in the reply"], notes
    if isinstance(content, str):
        if not content.strip():
            return None, ["empty text (the reply content is empty)"], notes
        return content, issues, notes
    if not isinstance(content, list):
        return None, [f"content is a {type(content).__name__}, not text or a list of parts"], notes
    texts = []
    for part in content:
        t = part.get("type") if isinstance(part, dict) else None
        if t == "text":
            if isinstance(part.get("text"), str):
                texts.append(part["text"])
            else:
                issues.append("text part without text")
        elif t == "thinking":
            continue
        else:
            issues.append(f"unknown part type {one_line(t, 40)!r}")
    if issues:
        return None, issues, notes
    if not texts:
        return None, ["no text part (only thinking)"], notes
    if len(texts) > 1:
        notes.append(f"{len(texts)} text parts joined in order")
    text = "".join(texts)
    if not text.strip():
        return None, ["empty text part"], notes
    return text, issues, notes


SEPS = (" - ", " \u2013 ", " \u2014 ")
QUOTES = "\"'\u201c\u201d\u2018\u2019\u00ab\u00bb"


def _nfc(s):
    return unicodedata.normalize("NFC", s)


def _loose(s):
    s = _nfc(s)
    for a, b in (("\u201c", '"'), ("\u201d", '"'), ("\u2018", "'"), ("\u2019", "'")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def copied_check(problems, text):
    """For each problem: is the copied sentence (the text before a ' - ', outer quotes removed) in the document word
    for word, both NFC? Every split point is tried, longest first. 'loose' = found after collapsing spaces and
    straightening curly quotes (information only)."""
    doc = _nfc(text.replace("\r\n", "\n"))
    loose_doc = _loose(doc)
    out = []
    for n, p in enumerate(problems, 1):
        cands = []
        for sep in SEPS:
            i = p.find(sep)
            while i != -1:
                cands.append(p[:i])
                i = p.find(sep, i + 1)
        cands.sort(key=len, reverse=True)
        found = any((c2 := _nfc(c.strip().strip(QUOTES).strip())) and c2 in doc for c in cands)
        loose = found or any((c3 := _loose(c.strip().strip(QUOTES))) and c3 in loose_doc for c in cands)
        out.append({"n": n, "found": bool(found), "loose": bool(loose), "split_points": len(cands)})
    return out


def v2_path_identical(rep, flaws):
    """Make a v2-style reply with the same scores and problems, parse it with the v2 parser, and compare the two
    judge messages byte for byte."""
    try:
        scores = [rep["scores"][k] for k in P.SCORE_KEYS]
        txt = (f"Score: {sum(scores)}/20\n" + "".join(f"{n}: {s}/4\n" for n, s in zip(V2.CRITERIA, scores)) + "Problems:\n"
               + ("None" if not rep["problems"] else "\n".join(f"{i}. {p}" for i, p in enumerate(rep["problems"], 1))))
        return J.user_message(flaws, V2.parse(txt)).encode("utf-8") == J.user_message(flaws, rep).encode("utf-8")
    except (ValueError, TypeError, KeyError):
        return False


def served_ok(model, resp):
    served = resp.get("model")
    if MODELS[model]["route"] == "mistral":
        return served == model
    return (resp.get("provider") == MODELS[model]["provider_name"] and isinstance(served, str)
            and re.fullmatch(re.escape(model) + r"(-[0-9]{4,}[A-Za-z0-9-]*)?", served) is not None)


# ---------------------------------------------------------------- pre-checks shared by --run and --dry-run
def prechecks(model, out_dir, allowlist, pins, say0):
    """Returns (prompts, None) or (None, exit code) after printing the refusal."""
    if model not in ORDER:
        say0(f"[paid] REFUSED: {model} is not in this test ({', '.join(ORDER)}); nothing sent"); return None, 2
    bad = check_pins(pins)
    if bad:
        say0(f"[paid] REFUSED: pinned input hash differs or file missing: {', '.join(bad)}; nothing sent"); return None, 2
    prompts = {d: build_prompt(d) for d in DOCS}
    for d, pr in prompts.items():
        if hashlib.sha256(pr.encode("utf-8")).hexdigest() != BUILT_PROMPT_SHA[d]:
            say0(f"[paid] REFUSED: built prompt for {d} has a different hash; nothing sent"); return None, 2
    st = SETTINGS.get(model, {})
    if MODELS[model]["route"] == "openrouter" and (st.get("provider_pin") != MODELS[model]["slug"] or st.get("allow_fallbacks") is not False):
        say0(f"[paid] REFUSED: {model}: provider pin in settings_v3.json differs from {MODELS[model]['slug']}; nothing sent"); return None, 2
    if MODELS[model]["route"] == "mistral":
        allow = NANO_ALLOWLIST if allowlist is None else tuple(allowlist)
        if not allow:
            say0("[paid] REFUSED: the Nano allowlist is empty; nothing sent"); return None, 2
        if any("nano" not in a.lower() for a in allow):
            say0('[paid] REFUSED: the Nano allowlist has a name without "nano"; nothing sent'); return None, 2
        if model not in allow:
            say0(f"[paid] REFUSED: {model} is not in the Nano allowlist; nothing sent"); return None, 2
    return prompts, None


def order_missing(model, out_dir):
    return [e for e in ORDER[:ORDER.index(model)]
            if not any(r.get("event") == "run_end" for r in M.read_log(Path(out_dir) / "logs" / f"{safe(e)}.jsonl"))]


def rerun_state(model, out_dir):
    calls = [r for r in M.read_log(Path(out_dir) / "logs" / f"{safe(model)}.jsonl") if r.get("event") in CALL_EVENTS]
    if not calls:
        return "first"
    return "rerun" if M.c_rerun_allowed(calls) else "refused"


# ---------------------------------------------------------------- dry run (no key, no network, writes nothing)
def dry_run(model, out_dir, allowlist, pins):
    say = M.sayer(M.KeyScrub([]))
    prompts, code = prechecks(model, out_dir, allowlist, pins, say)
    if prompts is None:
        return code
    tag = f"[{model}]"
    url = MI_CHAT if MODELS[model]["route"] == "mistral" else OR_CHAT
    say(f"{tag} dry run: POST {url}, timeout {TIMEOUT} s, one attempt, no retry; key {MODELS[model]['key_name']} in the Authorization header only")
    shape = build_body(model, "PROMPT")
    shape["messages"] = [{"role": "user", "content": "the built prompt (see sha below)"}]
    shape["response_format"]["json_schema"]["schema"] = "schema_v3.json (sha " + PINS["prompt_v3_2026-12-21/schema_v3.json"][:8] + "...)"
    say(f"{tag} dry run request body: {json.dumps(shape, ensure_ascii=False)}")
    total = 0.0
    for d in DOCS:
        w = worst_case(model, prompts[d]); total += w
        say(f"{tag} dry run {d}: prompt {len(prompts[d])} chars, sha {BUILT_PROMPT_SHA[d][:8]}... | max_tokens {max_tokens(model)} | worst case ${w:.4f}")
    spent = spent_total(out_dir)
    say(f"{tag} dry run: spent so far ${spent:.6f} | cap ${CAP_USD} | worst case of both calls ${total:.4f}")
    miss = order_missing(model, out_dir)
    say(f"{tag} dry run: order {'ok' if not miss else 'would be REFUSED (not yet run: ' + ', '.join(miss) + ')'} | "
        f"earlier calls: {rerun_state(model, out_dir)}")
    if (Path(out_dir) / ALARM).exists():
        say(f"{tag} dry run: ALARM_STOP.json exists; a real run would be refused")
    return 0


# ---------------------------------------------------------------- the real run for one model
def run_model(model, env_file, out_dir, opener, sleeper, allowlist, pins, clock=time.monotonic):
    out_dir = Path(out_dir)
    say0 = M.sayer(M.KeyScrub([]))
    if (out_dir / ALARM).exists():
        say0("[paid] REFUSED: ALARM_STOP.json exists (an earlier spend check failed); nothing sent"); return 2
    prompts, code = prechecks(model, out_dir, allowlist, pins, say0)
    if prompts is None:
        return code
    miss = order_missing(model, out_dir)
    if miss:
        say0(f"[paid] REFUSED: order is {' > '.join(ORDER)}; not yet run: {', '.join(miss)}; nothing sent"); return 2
    state = rerun_state(model, out_dir)
    if state == "refused":
        say0(f"[paid] REFUSED: {model} has an earlier call that may have reached the model; never run again; nothing sent"); return 2
    cfg = MODELS[model]; is_or = cfg["route"] == "openrouter"; tag = f"[{model}]"
    key = load_key(cfg["key_name"], env_file)
    scrub = M.KeyScrub([key]); say = M.sayer(scrub)
    if not key:
        say(f"{tag} STOP: {cfg['key_name']} not found; nothing sent"); return 1
    logs = out_dir / "logs"; logs.mkdir(parents=True, exist_ok=True)
    rawdir = out_dir / "raw"
    log = logs / f"{safe(model)}.jsonl"

    def L(rec):
        M.append_log(log, dict(t=M.now(), model=model, **rec), scrub)

    L(dict(event="run_start", cap_usd=CAP_USD, spent_before_usd=spent_total(out_dir), docs=list(DOCS), max_tokens=max_tokens(model)))
    if state == "rerun":
        say(f"{tag} note: rerun allowed: every earlier call was rejected before the model answered (HTTP 400 or above, no tokens, no reply)")
        L(dict(event="rerun_allowed", note=RERUN_NOTE))
    bal0 = None
    run_cost, fully_ok, sent, stopped, spend_ok = 0.0, 0, 0, False, True

    def end(code):
        L(dict(event="run_end", calls_sent=sent, fully_ok_calls=fully_ok, run_cost_usd=run_cost, spend_ok=spend_ok))
        say(f"{tag} run finished: {fully_ok} of {len(DOCS)} calls fully ok | run cost ${run_cost:.6f} | "
            f"spent in the whole test ${spent_total(out_dir):.6f} of ${CAP_USD}")
        return code

    if is_or:
        bal0, err = read_balance(opener, key, scrub)
        L(dict(event="balance", when="before", data=bal0, error=err))
        if err:
            say(f"{tag} STOP: OpenRouter balance read before the run failed ({err}); nothing sent"); return end(1)
        say(f"{tag} OpenRouter balance before: {balance_text(bal0)}")
        lr = bal0.get("limit_remaining")
        if isinstance(lr, (int, float)) and lr < worst_case(model, prompts[DOCS[0]]):
            say(f"{tag} STOP: OpenRouter limit remaining ${lr} is below the worst case of call 1; nothing sent"); return end(1)

    for i, doc in enumerate(DOCS):
        prompt = prompts[doc]
        w, spent = worst_case(model, prompt), spent_total(out_dir)
        if spent + w > CAP_USD:
            L(dict(event="cap_stop", doc=doc, spent_usd=spent, worst_case_usd=w, cap_usd=CAP_USD))
            say(f"{tag} STOP: {doc}: spent ${spent:.4f} + worst case ${w:.4f} would pass the cap ${CAP_USD}; nothing sent")
            stopped = True; break
        attempt = 1 + sum(1 for r in M.read_log(log) if r.get("event") == "started" and r.get("doc") == doc)
        body = build_body(model, prompt)
        url = MI_CHAT if not is_or else OR_CHAT
        req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), method="POST",
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        L(dict(event="started", doc=doc, attempt=attempt, url=url, max_tokens=max_tokens(model), worst_case_usd=w,
               prompt_sha256=BUILT_PROMPT_SHA[doc], timeout_s=TIMEOUT))
        say(f"{tag} {doc}: sending (max_tokens {max_tokens(model)}, worst case ${w:.4f}, timeout {TIMEOUT} s, one attempt)")
        t0 = clock()
        status, raw, err = send(opener, req, TIMEOUT)
        secs = round(clock() - t0, 2)
        sent += 1
        res = dict(event="result", doc=doc, attempt=attempt, http_status=status, seconds=secs)
        if raw is not None:
            rawdir.mkdir(exist_ok=True)
            rp = rawdir / f"{safe(model)}_{doc}_try{attempt}.json"
            txt = raw.decode("utf-8", "replace")
            clean = scrub.text(txt)
            with open(rp, "xb") as fh:                                  # never overwrite
                fh.write(raw if clean == txt else clean.encode("utf-8"))
            res["raw_file"] = rp.relative_to(out_dir).as_posix()
            res["raw_scrubbed"] = clean != txt

        if status is None:
            res.update(outcome="no_response", error=one_line(scrub.text(err)), schema_accepted=None, cost_usd=0.0)
            L(res); say(f"{tag} STOP: {doc}: no response ({one_line(scrub.text(err), 120)}); no retry; no further call sent")
            stopped = True; break
        if status != 200:
            etxt = one_line(scrub.text((raw or b"").decode("utf-8", "replace")), 600)
            schema_no = status in (400, 404, 422) and re.search(
                r"response_format|json_schema|schema|structured|no endpoints found that can handle", etxt, re.I) is not None
            res.update(outcome="http_error", error=etxt, schema_accepted=False if schema_no else None,
                       schema_rejected=schema_no, cost_usd=0.0)
            L(res)
            if schema_no:
                say(f"{tag} STOP: {doc}: schema refused (HTTP {status}): {one_line(etxt, 160)}; the fallback (looser JSON mode "
                    f"or option C) needs your decision; no further call sent")
            else:
                say(f"{tag} STOP: {doc}: HTTP {status}: {one_line(etxt, 160)}; no retry; no further call sent")
            stopped = True; break
        try:
            resp = json.loads(raw.decode("utf-8"))
            if not isinstance(resp, dict):
                raise ValueError("not an object")
        except Exception:
            res.update(outcome="bad_body", error="HTTP 200 but the body is not a JSON object", cost_usd=0.0)
            L(res); say(f"{tag} STOP: {doc}: HTTP 200 but the body is not readable JSON; no further call sent")
            stopped = True; break
        if resp.get("error") and not resp.get("choices"):
            res.update(outcome="api_error", error=one_line(scrub.text(json.dumps(resp["error"], ensure_ascii=False)), 600), cost_usd=0.0)
            L(res); say(f"{tag} STOP: {doc}: HTTP 200 with an error body: {one_line(res['error'], 160)}; no further call sent")
            stopped = True; break
        try:
            ch = resp["choices"][0]
            msg = ch.get("message") or {}
        except (KeyError, IndexError, TypeError, AttributeError):
            res.update(outcome="bad_body", error="no choices in the response", cost_usd=0.0)
            L(res); say(f"{tag} STOP: {doc}: HTTP 200 but no choices in the response; no further call sent")
            stopped = True; break
        u = resp.get("usage") if isinstance(resp.get("usage"), dict) else {}
        ptok, ctok = u.get("prompt_tokens"), u.get("completion_tokens")
        rtok = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
        if is_or and isinstance(u.get("cost"), (int, float)) and not isinstance(u.get("cost"), bool):
            cost, src = float(u["cost"]), "usage.cost"
        elif isinstance(ptok, int) and isinstance(ctok, int):
            cost, src = ptok * cfg["price_in"] + ctok * cfg["price_out"], "computed"
        else:
            cost, src = w, "worst case (no token counts)"
        text, r_issues, r_notes = read_parts(msg.get("content"))
        pin = served_ok(model, resp)
        fr = ch.get("finish_reason")
        res.update(outcome="ok" if pin else "pin_mismatch", model_returned=resp.get("model"), provider_returned=resp.get("provider"),
                   finish_reason=fr, usage=u, prompt_tokens=ptok, completion_tokens=ctok, reasoning_tokens=rtok,
                   cost_usd=cost, cost_source=src, generation_id=resp.get("id"), schema_accepted=True,
                   reply=text, reply_issues=r_issues, reply_notes=r_notes)
        L(res)
        run_cost += cost
        say(f"{tag} {doc}: HTTP 200 | served {resp.get('provider') or '-'} / {resp.get('model')} | finish_reason {fr} | "
            f"tokens prompt/completion/thinking {ptok}/{ctok}/{rtok} | {secs} s | cost ${cost:.6f} ({src})")
        if is_or and resp.get("id"):
            g, gerr = get_json(opener, OR_GEN + "?id=" + urllib.parse.quote(str(resp["id"])), key, scrub)
            gd = (g or {}).get("data") if isinstance(g, dict) else None
            L(dict(event="generation", doc=doc, data={k: gd.get(k) for k in ("total_cost", "provider_name", "model")} if isinstance(gd, dict) else {},
                   error=gerr))
        if not pin:
            say(f"{tag} STOP: {doc}: pin mismatch: served by {resp.get('provider') or '-'} / {resp.get('model')}, pinned "
                f"{cfg.get('provider_name', 'Mistral')} / {model}; no further call sent")
            stopped = True; break
        rep = P.parse(text, finish_reason=fr) if text is not None else None
        items = {"reply_text_ok": text is not None,
                 "parse_ok": bool(rep and rep["status"] == "ok"),
                 "scores_ok": bool(rep and all(type(v) is int and 0 <= v <= 4 for v in rep["scores"].values())),
                 "flaw_text_ok": bool(rep and (rep["no_problems"] or rep["n_problems"] > 0)),
                 "finish_ok": str(fr).lower() in ("stop", "end_turn"),
                 "under_max_tokens": isinstance(ctok, int) and ctok < max_tokens(model),
                 "copied": copied_check(rep["problems"], doc_text(doc)) if rep else []}
        items["copied_all_found"] = bool(rep) and all(c["found"] for c in items["copied"])
        built = same = False
        if items["parse_ok"]:
            try:
                J.user_message(flaws_for(doc), rep); built = True
            except ValueError:
                built = False
            same = v2_path_identical(rep, flaws_for(doc))
        items["judge_input_built"], items["v2_path_identical"] = built, same
        ok = all(v for k, v in items.items() if k != "copied")
        L(dict(event="checks", doc=doc, parse=rep, items=items, fully_ok=ok))
        yn = lambda b: "yes" if b else "no"
        sc = "/".join("-" if v is None else str(v) for v in (rep["scores"].values() if rep else [None] * 5))
        say(f"{tag} {doc}: reply {'; '.join(r_issues) if r_issues else 'text read'} | parse {rep['status'] if rep else '-'} | "
            f"scores {sc} total {rep['total'] if rep else '-'} | problems {rep['n_problems'] if rep else '-'} | "
            f"copied found {sum(c['found'] for c in items['copied'])} of {len(items['copied'])} | "
            f"judge input {yn(built)} | same as v2 path {yn(same)}")
        if rep and rep["issues"]:
            say(f"{tag} {doc}: parse issues: {one_line('; '.join(rep['issues']), 200)}")
        if not ok:
            failed = [k for k, v in items.items() if k != "copied" and not v]
            say(f"{tag} STOP: {doc} is not fully ok ({', '.join(failed)}); no further call sent")
            stopped = True; break
        fully_ok += 1

    if is_or:
        SMALLER_NOTE = "usage rose less than the summed cost (smaller rise); no stop under the one-way rule"

        def check_spend(when, label, final):
            bal, err = read_balance(opener, key, scrub)
            L(dict(event="balance", when=when, data=bal, error=err))
            if err:
                say(f"{tag} OpenRouter balance {label}: read failed ({err})")
            else:
                say(f"{tag} OpenRouter balance {label}: {balance_text(bal)}")
            change = (bal["usage"] - bal0["usage"]) if not err else None
            v = spend_verdict(change, run_cost, err)
            rec = dict(event="spend_check", when=when, ok=v == "match", verdict=v, usage_change=change, summed_cost=run_cost,
                       error=err, stop=final and v in ("bigger", "read_failed"))
            if final and v == "smaller":
                rec["note"] = SMALLER_NOTE
            L(rec)
            return v, change, err

        def show(change):
            return ("$%.6f" % change) if change is not None else "(read failed)"

        v, change, err = check_spend("after", "after", final=False)
        if v == "match":
            say(f"{tag} spend check: usage change ${change:.6f} matches the summed cost ${run_cost:.6f}")
        else:
            say(f"{tag} spend check: usage change {show(change)} vs summed cost ${run_cost:.6f} ({v}); waiting {RECHECK_WAIT} s, "
                f"then one re-read")
            sleeper(RECHECK_WAIT)
            v, change, err = check_spend("after_recheck", "after the re-read", final=True)
            if v == "match":
                say(f"{tag} spend check after the re-read: usage change ${change:.6f} matches the summed cost ${run_cost:.6f}")
            elif v == "smaller":
                say(f"{tag} spend check NOTE: usage change {show(change)} is smaller than the summed cost ${run_cost:.6f} "
                    f"after the re-read; no stop (one-way rule)")
            else:
                spend_ok = False
                reason = ("usage rose MORE than the summed cost + $%.3f after the re-read (bigger rise)" % SPEND_TOLERANCE
                          if v == "bigger" else "balance read failed after the run and again after the re-read; spend cannot be checked")
                (out_dir / ALARM).write_text(json.dumps(scrub.obj(dict(t=M.now(), model=model, reason=reason, verdict=v,
                                                                         usage_change=change, summed_cost=run_cost, error=err)),
                                                        ensure_ascii=False) + "\n", encoding="utf-8")
                say(f"{tag} ALARM: {reason}; ALARM_STOP.json written; every later run is refused")
    return end(0 if (fully_ok == len(DOCS) and spend_ok and not stopped) else 1)


def main(argv=None, env_file=ENV_FILE, out_dir=HERE, opener=None, sleeper=time.sleep, allowlist=None, pins=None):
    ap = argparse.ArgumentParser(description="2-call test per paid model with prompt_v3")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--run", action="store_true")
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--balance", action="store_true")
    ap.add_argument("--model")
    ap.add_argument("--i-approve", action="store_true")
    a = ap.parse_args(argv)
    say0 = M.sayer(M.KeyScrub([]))
    if a.balance:
        if a.model is not None or a.i_approve:
            say0("[paid] REFUSED: --balance takes no --model and no --i-approve (it only reads the key's info page); nothing sent")
            return 2
        return balance_mode(env_file, opener or urllib.request.urlopen)
    if a.model is None:
        say0("[paid] REFUSED: --run and --dry-run need --model; nothing sent"); return 2
    if a.dry_run:
        return dry_run(a.model, out_dir, allowlist, pins)
    if not a.i_approve:
        say0("[paid] REFUSED: --run needs --i-approve (the user's OK for this one model); nothing sent"); return 2
    return run_model(a.model, env_file, out_dir, opener or urllib.request.urlopen, sleeper, allowlist, pins)


if __name__ == "__main__":
    sys.exit(main())
