"""test_paid_test.py: offline tests for paid_test.py (2026-12-21). Written BEFORE the script, with the expected answers.

No network (real sockets and urlopen blocked), no real key, no .env: fake server (an opener function), fake keys in
tests/_tmp/fake_env.txt, environment key variables removed in this process. Every temporary file is inside
tests/_tmp/ and removed at the end. Real inputs (prompt_v3 files, documents, judge inputs) are only read; their
hashes are checked before and after.

Run from paid_test_2026-12-21/:  python -I tests/test_paid_test.py
"""
import sys
sys.dont_write_bytecode = True
import contextlib, hashlib, importlib.util, io, json, math, os, re, shutil, socket, unicodedata, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # paid_test_2026-12-21/
ROOT = HERE.parent
TMP = HERE / "tests" / "_tmp"


def _blocked(*a, **k):
    raise RuntimeError("NETWORK BLOCKED in tests")
socket.socket = _blocked
socket.create_connection = _blocked
urllib.request.urlopen = _blocked
for k in ("OPENROUTER_API_KEY", "MISTRAL_API_KEY", "GEMINI_API_KEY"):
    os.environ.pop(k, None)

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + ("" if cond else f"   <-- {str(detail)[:300]}"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


READ_ONLY = {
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
    "parser_fix_2026-12-16/parse_reply_2026-12-16.py": "0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74",
    "judge_2026-12-16/judge_inputs_2026-12-16.jsonl": "0e67d3cf76db53a50d8f0b3f50c7b0e628f8873dc93587abbd1f2f7afdc7664c",
    "mistral_check_2026-12-21/mistral_check.py": "570339bf293b0a5aa60e9b96984709168f002a3e32437db03c9c4276d7d2972f",
    "mistral_check_2026-12-21/check_C_log.jsonl": "fea07b0fb515728d26d1eaee55b5c3e976627bbe91fef99db4cbf01e13b7b395",
}
for rel, h in READ_ONLY.items():
    if sha(ROOT / rel) != h:
        raise SystemExit(f"STOP: {rel} hash differs from the pinned value; nothing tested")
FOLDER_BEFORE = sorted(p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file() and "_tmp" not in p.parts)
PYCACHE = [ROOT / "prompt_v3_2026-12-21/__pycache__", ROOT / "mistral_check_2026-12-21/__pycache__",
           ROOT / "parser_fix_2026-12-16/__pycache__", ROOT / "pilot5_english_free/__pycache__", HERE / "__pycache__"]
PYCACHE_BEFORE = {d: d.exists() for d in PYCACHE}

spec = importlib.util.spec_from_file_location("paid_test", HERE / "paid_test.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

QWEN, NANO, GEM, LITE = "qwen/qwen4-35b-a3b", "mistral-5-nano", "google/gemini-3.8-flash", "google/gemini-3.5-flash-lite"
FAKE_OR = "sk-or-v1-Qz7Xw2Lk9Pm4Rt8Vn3Hj6Bc5Df1Gs0Ay"
FAKE_MI = "Mq4Zr8Tx2Wv6Ny0Lp3Ks7Jh1Gf5Dc9Ba"
SCHEMA = json.loads((ROOT / "prompt_v3_2026-12-21/schema_v3.json").read_text(encoding="utf-8"))
SETTINGS = {m["id"]: m for m in json.loads((ROOT / "prompt_v3_2026-12-21/settings_v3.json").read_text(encoding="utf-8"))["models"]}
DOC_TEXT = {d: (ROOT / f"corpus_main/flaw_build/flawed/{d}/document.txt").read_bytes().decode("utf-8").replace("\r\n", "\n")
            for d in ("DOC-14", "DOC-08")}


def sentences(doc, n=2):
    """Real sentences from the document (inside one line), used as copied sentences in fake replies."""
    out = []
    for ln in DOC_TEXT[doc].split("\n"):
        for s in re.findall(r"[A-Z][^.\n]{40,160}\.", ln):
            if " - " not in s and s not in out:
                out.append(s)
    return out[:n]


def good_reply_json(doc, change=False):
    s1, s2 = sentences(doc)
    if change:
        s1 = s1.replace(" ", "  ", 1)[:-1] + " indeed."           # a changed copy (word added)
    obj = {"company_and_products": 3, "target_market_and_customers": 3, "competition": 2,
           "strategy_and_growth_plans": 3, "financial_summary": 2,
           "flaw_description": f"1. {s1} - This does not match the figures given later.\n2. \"{s2}\" - This clashes with another section."}
    return json.dumps(obj, ensure_ascii=False)


class FakeResp:
    def __init__(self, status, body):
        self.status, self._b = status, body

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeServer:
    """Opener: answers by URL. chat: list of per-call behaviours, used in order. key_usage: list of usage values."""

    def __init__(self, chat, key_usage=(10.0, 10.0), label=None, limit_remaining=50.0):
        self.chat, self.key_usage, self.calls = list(chat), list(key_usage), []
        self.label = label if label is not None else FAKE_OR[:14] + "..." + FAKE_OR[-3:]
        self.limit_remaining = limit_remaining
        self.chat_bodies = []

    def __call__(self, req, timeout=None):
        url = req.full_url
        body = json.loads(req.data.decode("utf-8")) if req.data else None
        self.calls.append(dict(url=url, method=req.get_method(), headers=dict(req.header_items()), body=body, timeout=timeout))
        if url.endswith("/key"):
            u = self.key_usage.pop(0) if len(self.key_usage) > 1 else self.key_usage[0]
            if u == "fail":
                raise urllib.error.HTTPError(url, 500, "err", {}, io.BytesIO(b'{"error":"down"}'))
            return FakeResp(200, json.dumps({"data": {"label": self.label, "usage": u, "usage_daily": u, "limit": 100.0,
                                                      "limit_remaining": self.limit_remaining, "is_free_tier": False}}).encode())
        if "/generation" in url:
            return FakeResp(200, json.dumps({"data": {"total_cost": 0.0012, "provider_name": "Alibaba"}}).encode())
        if url.endswith("/chat/completions"):
            self.chat_bodies.append(body)
            b = self.chat.pop(0)
            if isinstance(b, Exception):
                raise b
            status, payload = b
            raw = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
            if status != 200:
                raise urllib.error.HTTPError(url, status, "err", {}, io.BytesIO(raw))
            return FakeResp(200, raw)
        raise AssertionError("unexpected URL " + url)

    def n_chat(self):
        return sum(c["url"].endswith("/chat/completions") for c in self.calls)


def or_ok(model, doc, provider, content=None, finish="stop", cost=0.0012, ptok=1900, ctok=3000, rtok=2700, served_model=None):
    return (200, {"id": "gen-" + doc, "provider": provider, "model": served_model or model,
                  "choices": [{"finish_reason": finish, "message": {"role": "assistant",
                               "content": good_reply_json(doc) if content is None else content, "reasoning": "thinking..."}}],
                  "usage": {"prompt_tokens": ptok, "completion_tokens": ctok, "total_tokens": ptok + ctok,
                            "completion_tokens_details": {"reasoning_tokens": rtok}, "cost": cost}})


def mi_ok(doc, content=None, finish="stop", model=NANO, ptok=1900, ctok=900, rtok=600):
    if content is None:
        content = [{"type": "thinking", "thinking": [{"type": "text", "text": "Let me read the overview."}]},
                   {"type": "text", "text": good_reply_json(doc)}]
    return (200, {"id": "mi-" + doc, "model": model, "object": "chat.completion",
                  "choices": [{"index": 0, "finish_reason": finish, "message": {"role": "assistant", "content": content}}],
                  "usage": {"prompt_tokens": ptok, "completion_tokens": ctok, "total_tokens": ptok + ctok,
                            "completion_tokens_details": {"reasoning_tokens": rtok}}})


PROVIDER = {QWEN: "Alibaba", GEM: "Google AI Studio", LITE: "Google AI Studio"}
CASE_N = [0]


def new_dir(done_before=()):
    """Fresh out folder inside tests/_tmp, with fake keys and 'run_end' records for the models listed (order rule)."""
    CASE_N[0] += 1
    d = TMP / f"case{CASE_N[0]:03d}"
    d.mkdir(parents=True)
    (d / "fake_env.txt").write_text(f"OPENROUTER_API_KEY={FAKE_OR}\nMISTRAL_API_KEY={FAKE_MI}\n", encoding="utf-8")
    (d / "logs").mkdir()
    for m in done_before:
        with open(d / "logs" / (S.safe(m) + ".jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"event": "run_end", "model": m, "t": "2026-12-21T00:00:00+00:00"}) + "\n")
    return d


BEFORE = {QWEN: (), NANO: (QWEN,), GEM: (QWEN, NANO), LITE: (QWEN, NANO, GEM)}


def run(model, server, d=None, extra=(), sleeper=None, **kw):
    d = d or new_dir(BEFORE[model])
    out = io.StringIO()
    waits = []
    with contextlib.redirect_stdout(out):
        code = S.main(["--run", "--model", model, "--i-approve", *extra], env_file=d / "fake_env.txt", out_dir=d,
                      opener=server, sleeper=sleeper or waits.append, **kw)
    return code, out.getvalue(), d, waits


def log(d, model):
    p = d / "logs" / (S.safe(model) + ".jsonl")
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.is_file() else []


def events(d, model):
    return [r["event"] for r in log(d, model)]


def results(d, model):
    return [r for r in log(d, model) if r["event"] == "result"]


def all_text(d, out):
    s = out
    for p in d.rglob("*"):
        if p.is_file() and p.name != "fake_env.txt":
            s += "\n" + p.read_bytes().decode("utf-8", "replace")
    return s


def leaks(text, key):
    return [key[i:i + 6] for i in range(len(key) - 5) if key[i:i + 6] in text]


def all_keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k; yield from all_keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from all_keys(v)


if TMP.exists():
    shutil.rmtree(TMP)
TMP.mkdir(parents=True)

# ================================================================== 1. constants and pins
print("\n== constants")
check("cap is $1.25", S.CAP_USD == 1.25)
check("timeout 1,800 s", S.TIMEOUT == 1800)
check("documents: DOC-14 then DOC-08", tuple(S.DOCS) == ("DOC-14", "DOC-08"))
check("order: Qwen4, Nano, Gemini 3.8 Flash, Flash-Lite", tuple(S.ORDER) == (QWEN, NANO, GEM, LITE))
check("Nano allowlist exactly ('mistral-5-nano',)", tuple(S.NANO_ALLOWLIST) == ("mistral-5-nano",))
check("spend recheck: wait 60 s, tolerance $0.001", S.RECHECK_WAIT == 60 and S.SPEND_TOLERANCE == 0.001)
check("all pinned inputs match", S.check_pins() == [], S.check_pins())
pin_names = {Path(p).as_posix() for p in S.PINS}
check("pins cover prompt_v3, scheme, schema, settings, build/parse/judge scripts, build report, 2 documents, judge inputs, v2 parser, mistral_check",
      all(any(n.endswith(x) for n in pin_names) for x in (
          "prompt_v3.txt", "marking_scheme_v3.txt", "schema_v3.json", "settings_v3.json", "build_prompt_v3.py",
          "parse_reply_v3.py", "judge_input_v3.py", "build_report_2026-12-21_rev1.txt", "DOC-14/document.txt",
          "DOC-08/document.txt", "judge_inputs_2026-12-16.jsonl", "parse_reply_2026-12-16.py", "mistral_check.py")), sorted(pin_names))
check("built prompt hashes pinned (DOC-14 651b6eff..., DOC-08 4bf803e3...)",
      S.BUILT_PROMPT_SHA == {"DOC-14": "651b6eff008cb1adff59894cb02198c4246e357b84d09d16d9004ab48d5cea25",
                             "DOC-08": "4bf803e31af2196e1393179c79ee575d5ed60f5c2b4872ecd796f4e7d3188b33"})
check("max_tokens come from settings_v3.json", all(S.max_tokens(m) == SETTINGS[m]["max_tokens"] for m in S.ORDER))

print("\n== worst case")
p14, p08 = S.build_prompt("DOC-14"), S.build_prompt("DOC-08")
check("worst case Qwen DOC-14 = ceil(8010/2) x 0.06/M + 131,072 x 0.36/M",
      abs(S.worst_case(QWEN, p14) - (math.ceil(len(p14) / 2) * 0.06e-6 + 131072 * 0.36e-6)) < 1e-12 and len(p14) == 8010)
check("worst case Gemini DOC-08 = ceil(8593/2) x 0.75/M + 65,536 x 3.75/M",
      abs(S.worst_case(GEM, p08) - (math.ceil(8593 / 2) * 0.75e-6 + 65536 * 3.75e-6)) < 1e-12)
check("worst case Nano uses 0.105 / 0.30 and 256,000", abs(S.worst_case(NANO, p14) - (4005 * 0.105e-6 + 256000 * 0.30e-6)) < 1e-12)
check("worst case Flash-Lite uses 0.30 / 2.50 and 65,536", abs(S.worst_case(LITE, p14) - (4005 * 0.30e-6 + 65536 * 2.50e-6)) < 1e-12)
tot = sum(S.worst_case(m, p) for m in S.ORDER for p in (p14, p08))
check(f"all 8 calls at their worst case fit under the cap (${tot:.4f} <= $1.25)", tot <= 1.25 and abs(tot - 1.0773) < 0.001, tot)

# ================================================================== 2. request shape per model
print("\n== request shape")
FORBIDDEN = {"temperature", "reasoning", "reasoning_effort", "seed", "top_p", "top_k", "thinking"}
for m in S.ORDER:
    srv = FakeServer([mi_ok(d) if m == NANO else or_ok(m, d, PROVIDER[m]) for d in S.DOCS],
                     key_usage=(10.0, 10.0024))
    code, out, d, _ = run(m, srv)
    chats = [c for c in srv.calls if c["url"].endswith("/chat/completions")]
    check(f"{m}: run ok (exit 0), 2 chat calls", code == 0 and len(chats) == 2, (code, out[-600:]))
    if len(chats) != 2:
        continue
    c, b = chats[0], chats[0]["body"]
    url = "https://api.mistral.ai/v1/chat/completions" if m == NANO else "https://openrouter.ai/api/v1/chat/completions"
    check(f"{m}: POST to {url}", c["url"] == url and c["method"] == "POST")
    check(f"{m}: timeout 1800 passed to the opener", all(x["timeout"] == 1800 for x in chats))
    want_keys = {"model", "messages", "max_tokens", "response_format"} | (set() if m == NANO else {"provider", "usage"})
    check(f"{m}: body has exactly {sorted(want_keys)}", set(b) == want_keys, sorted(b))
    check(f"{m}: no temperature / reasoning / seed / top_p anywhere in the body", not (FORBIDDEN & set(all_keys(b))))
    check(f"{m}: model id as in settings", b["model"] == m)
    check(f"{m}: one user message = the built prompt, hash pinned",
          b["messages"] == [{"role": "user", "content": p14}] and hashlib.sha256(b["messages"][0]["content"].encode()).hexdigest() == S.BUILT_PROMPT_SHA["DOC-14"]
          and chats[1]["body"]["messages"][0]["content"] == p08)
    check(f"{m}: max_tokens = settings ({SETTINGS[m]['max_tokens']})", b["max_tokens"] == SETTINGS[m]["max_tokens"])
    check(f"{m}: strict json_schema = schema_v3.json unchanged",
          b["response_format"] == {"type": "json_schema", "json_schema": {"name": "review_v3", "strict": True, "schema": SCHEMA}})
    if m != NANO:
        slug = "alibaba" if m == QWEN else "google-ai-studio"
        check(f"{m}: provider order [{slug}], fallbacks off, require_parameters on",
              b["provider"] == {"order": [slug], "allow_fallbacks": False, "require_parameters": True}, b.get("provider"))
        check(f"{m}: usage include true (cost returned)", b["usage"] == {"include": True})
    auth = {k.lower(): v for k, v in c["headers"].items()}.get("authorization")
    check(f"{m}: Authorization uses only the {'Mistral' if m == NANO else 'OpenRouter'} key",
          auth == "Bearer " + (FAKE_MI if m == NANO else FAKE_OR))
    if m == NANO:
        check("Nano: no OpenRouter call at all (no balance read)", all("openrouter" not in x["url"] for x in srv.calls))
    else:
        check(f"{m}: balance read before and after (GET /key x2), never with the Mistral key",
              sum(x["url"].endswith("/key") for x in srv.calls) == 2 and FAKE_MI not in json.dumps(srv.calls))
    ev = events(d, m)
    check(f"{m}: log order run_start, balance, started, result, checks, started, result, checks, balance, spend_check, run_end"
          if m != NANO else "Nano: log order run_start, started, result, checks, started, result, checks, run_end",
          [e for e in ev if e != "generation"] == (["run_start", "balance", "started", "result", "checks", "started", "result", "checks",
                                                    "balance", "spend_check", "run_end"] if m != NANO else
                                                   ["run_start", "started", "result", "checks", "started", "result", "checks", "run_end"]), ev)
    res = results(d, m)
    check(f"{m}: both results ok and fully ok", [r["outcome"] for r in res] == ["ok", "ok"]
          and all(r["event"] == "checks" and r["fully_ok"] for r in log(d, m) if r["event"] == "checks"))
    r0 = res[0]
    check(f"{m}: result records HTTP status, finish_reason, schema accepted, tokens, seconds, cost, raw file",
          r0["http_status"] == 200 and r0["finish_reason"] == "stop" and r0["schema_accepted"] is True
          and r0["prompt_tokens"] == 1900 and isinstance(r0["seconds"], (int, float)) and r0["cost_usd"] > 0
          and (d / r0["raw_file"]).is_file(), r0)
    raw_sent = (mi_ok("DOC-14") if m == NANO else or_ok(m, "DOC-14", PROVIDER[m]))[1]
    check(f"{m}: raw response saved byte for byte", (d / r0["raw_file"]).read_bytes() == json.dumps(raw_sent, ensure_ascii=False).encode("utf-8"))
    if m == NANO:
        check("Nano: cost computed = 1900 x 0.105/M + 900 x 0.30/M (thinking inside completion)",
              abs(r0["cost_usd"] - (1900 * 0.105e-6 + 900 * 0.30e-6)) < 1e-12 and r0["cost_source"] == "computed", r0)
        check("Nano: reasoning tokens 600 recorded", r0["reasoning_tokens"] == 600)
    else:
        check(f"{m}: cost read from usage.cost", r0["cost_usd"] == 0.0012 and r0["cost_source"] == "usage.cost")
        check(f"{m}: reasoning tokens 2700 recorded", r0["reasoning_tokens"] == 2700)
    ck = [r for r in log(d, m) if r["event"] == "checks"][0]
    items = ck["items"]
    check(f"{m}: checks parse ok, scores ok, text ok, finish ok, under max_tokens, copied found, judge built, v2 identical",
          all(items[k] for k in ("parse_ok", "scores_ok", "flaw_text_ok", "finish_ok", "under_max_tokens",
                                 "copied_all_found", "judge_input_built", "v2_path_identical")), items)
    check(f"{m}: parsed result stored (total 13, 2 problems)", ck["parse"]["total"] == 13 and ck["parse"]["n_problems"] == 2)
    check(f"{m}: screen shows only fixed formats (every line starts with a [tag])",
          all(re.match(r"^\[[A-Za-z0-9./_-]+\] \S", ln) for ln in out.splitlines() if ln), [ln for ln in out.splitlines() if not re.match(r"^\[", ln)][:3])
    check(f"{m}: no key piece and no 'label' anywhere on screen or in any file",
          not leaks(all_text(d, out), FAKE_OR) and not leaks(all_text(d, out), FAKE_MI) and '"label"' not in all_text(d, out)
          and srv.label not in all_text(d, out))

# ================================================================== 3. Mistral reply parts
print("\n== Mistral reply parts (read_parts)")
J = good_reply_json("DOC-14")
t, iss, notes = S.read_parts([{"type": "thinking", "thinking": [{"type": "text", "text": "hmm"}]}, {"type": "text", "text": J}])
check("parts: thinking + text -> text only, no issue", t == J and iss == [])
t, iss, notes = S.read_parts([{"type": "thinking", "thinking": [{"type": "text", "text": J}]}])
check("parts: thinking only -> no text part (needs a look), thinking never used", t is None and any("no text part" in i for i in iss))
t, iss, notes = S.read_parts([{"type": "thinking", "thinking": []}, {"type": "text", "text": "  "}])
check("parts: empty text part -> needs a look", t is None and any("empty text" in i for i in iss))
t, iss, notes = S.read_parts([{"type": "text", "text": J[:40]}, {"type": "text", "text": J[40:]}])
check("parts: two text parts -> joined in order with nothing between, with a note", t == J and iss == [] and notes)
t, iss, notes = S.read_parts([{"type": "image_url", "image_url": "x"}, {"type": "text", "text": J}])
check("parts: unknown part type -> needs a look", t is None and any("unknown part" in i for i in iss))
t, iss, notes = S.read_parts(J)
check("parts: a plain string -> used as is", t == J and iss == [])
t, iss, notes = S.read_parts(None)
check("parts: no content -> needs a look", t is None and iss)
t, iss, notes = S.read_parts("")
check("parts: empty string -> needs a look", t is None and iss)

for label, content, want_ok in (
        ("thinking + text", None, True),
        ("text missing", [{"type": "thinking", "thinking": [{"type": "text", "text": "x"}]}], False),
        ("text empty", [{"type": "thinking", "thinking": []}, {"type": "text", "text": ""}], False),
        ("two text parts", [{"type": "text", "text": good_reply_json("DOC-14")[:50]}, {"type": "text", "text": good_reply_json("DOC-14")[50:]}], True),
        ("unknown part type", [{"type": "audio", "data": "x"}, {"type": "text", "text": good_reply_json("DOC-14")}], False)):
    srv = FakeServer([mi_ok("DOC-14", content=content), mi_ok("DOC-08")])
    code, out, d, _ = run(NANO, srv)
    if want_ok:
        check(f"Nano run, {label}: both calls fully ok (exit 0)", code == 0 and srv.n_chat() == 2, out[-400:])
    else:
        check(f"Nano run, {label}: STOP, call 2 not sent (exit 1)", code == 1 and srv.n_chat() == 1 and "STOP" in out, out[-400:])
        r = results(d, NANO)[0]
        check(f"Nano run, {label}: reason recorded, tokens recorded (model answered)", r["reply_issues"] and r["completion_tokens"] == 900)

# ================================================================== 4. failures
print("\n== failures stop that model; call 2 never sent after a call that is not fully ok")
srv = FakeServer([or_ok(QWEN, "DOC-14", "Venice"), or_ok(QWEN, "DOC-08", "Alibaba")], key_usage=(10.0, 10.0012))
code, out, d, _ = run(QWEN, srv)
check("pin mismatch (served by Venice): STOP, call 2 not sent", code == 1 and srv.n_chat() == 1 and "pin" in out.lower())
check("pin mismatch: outcome pin_mismatch, provider recorded", results(d, QWEN)[0]["outcome"] == "pin_mismatch"
      and results(d, QWEN)[0]["provider_returned"] == "Venice")
srv = FakeServer([or_ok(QWEN, "DOC-14", "Alibaba", served_model="qwen/qwen3.8-27b"), or_ok(QWEN, "DOC-08", "Alibaba")], key_usage=(10.0, 10.0012))
code, out, d, _ = run(QWEN, srv)
check("model mismatch (other model served): STOP, call 2 not sent", code == 1 and srv.n_chat() == 1 and results(d, QWEN)[0]["outcome"] == "pin_mismatch")
srv = FakeServer([mi_ok("DOC-14", model="mistral-small-latest"), mi_ok("DOC-08")])
code, out, d, _ = run(NANO, srv)
check("Nano: a different model returned -> STOP, call 2 not sent", code == 1 and srv.n_chat() == 1 and results(d, NANO)[0]["outcome"] == "pin_mismatch")

rej = (404, {"error": {"message": "No endpoints found that can handle the requested parameters.", "code": 404}})
srv = FakeServer([rej, or_ok(QWEN, "DOC-08", "Alibaba")], key_usage=(10.0, 10.0))
code, out, d, _ = run(QWEN, srv)
r = results(d, QWEN)[0]
check("schema rejected (OpenRouter 404 no endpoints): STOP, call 2 not sent", code == 1 and srv.n_chat() == 1)
check("schema rejected: outcome http_error, schema_accepted False, schema_rejected True, no tokens / reply",
      r["outcome"] == "http_error" and r["schema_accepted"] is False and r["schema_rejected"] is True
      and not any(k in r for k in ("usage", "reply", "prompt_tokens", "completion_tokens", "reasoning_tokens", "model_returned")), r)
check("schema rejected: screen names the fallback decision", "schema refused" in out and "fallback" in out)
srv = FakeServer([(400, {"message": "Invalid response_format: json_schema not supported for this model", "code": "3051"}), mi_ok("DOC-08")])
code, out, d, _ = run(NANO, srv)
check("schema rejected (Mistral 400 response_format): schema_rejected True, STOP", code == 1 and results(d, NANO)[0]["schema_rejected"] is True)

cut = good_reply_json("DOC-14")[:-60]
srv = FakeServer([or_ok(QWEN, "DOC-14", "Alibaba", content=cut, finish="length", ctok=131072), or_ok(QWEN, "DOC-08", "Alibaba")],
                 key_usage=(10.0, 10.0012))
code, out, d, _ = run(QWEN, srv)
ck = [x for x in log(d, QWEN) if x["event"] == "checks"][0]
check("cut-off reply (finish_reason length, JSON not closed): STOP, call 2 not sent", code == 1 and srv.n_chat() == 1)
check("cut-off: finish_ok False, under_max_tokens False, parse needs a look", ck["items"]["finish_ok"] is False
      and ck["items"]["under_max_tokens"] is False and ck["parse"]["status"] == "needs a look" and ck["fully_ok"] is False)

srv = FakeServer([or_ok(QWEN, "DOC-14", "Alibaba", content=good_reply_json("DOC-14", change=True)), or_ok(QWEN, "DOC-08", "Alibaba")],
                 key_usage=(10.0, 10.0012))
code, out, d, _ = run(QWEN, srv)
ck = [x for x in log(d, QWEN) if x["event"] == "checks"][0]
check("changed copied sentence: parse ok but copied_all_found False -> not fully ok, STOP, call 2 not sent",
      code == 1 and srv.n_chat() == 1 and ck["items"]["parse_ok"] and ck["items"]["copied_all_found"] is False, ck["items"])
check("changed copied sentence: problem 1 not found, problem 2 found", [c["found"] for c in ck["items"]["copied"]] == [False, True])

for label, beh in (("HTTP 429", (429, {"error": {"message": "Rate limit exceeded", "code": 429}})),
                   ("HTTP 500", (500, {"error": {"message": "Internal error", "code": 500}})),
                   ("timeout", socket.timeout("timed out"))):
    srv = FakeServer([beh, or_ok(QWEN, "DOC-08", "Alibaba")], key_usage=(10.0, 10.0))
    code, out, d, _ = run(QWEN, srv)
    r = results(d, QWEN)[0]
    check(f"{label}: STOP that model, no retry, call 2 not sent (exit 1)", code == 1 and srv.n_chat() == 1 and "STOP" in out)
    check(f"{label}: outcome {'no_response' if label == 'timeout' else 'http_error'}",
          r["outcome"] == ("no_response" if label == "timeout" else "http_error"), r)
srv = FakeServer([(200, b"<html>gateway</html>"), or_ok(QWEN, "DOC-08", "Alibaba")], key_usage=(10.0, 10.0))
code, out, d, _ = run(QWEN, srv)
check("HTTP 200 with an unreadable body: STOP, outcome bad_body", code == 1 and srv.n_chat() == 1 and results(d, QWEN)[0]["outcome"] == "bad_body")
srv = FakeServer([(200, {"error": {"message": "Provider returned error", "code": 502}}), or_ok(QWEN, "DOC-08", "Alibaba")], key_usage=(10.0, 10.0))
code, out, d, _ = run(QWEN, srv)
check("HTTP 200 with an error body: STOP, outcome api_error", code == 1 and results(d, QWEN)[0]["outcome"] == "api_error")
srv = FakeServer([or_ok(QWEN, "DOC-14", "Alibaba"), (500, {"error": {"message": "x", "code": 500}})], key_usage=(10.0, 10.0012))
code, out, d, _ = run(QWEN, srv)
check("call 1 ok, call 2 HTTP 500: STOP after call 2 (exit 1), spend check still done",
      code == 1 and srv.n_chat() == 2 and "spend_check" in events(d, QWEN) and events(d, QWEN)[-1] == "run_end")

# ================================================================== 5. spend guard
print("\n== spend guard")
d = new_dir(BEFORE[QWEN])
with open(d / "logs" / "earlier.jsonl", "w", encoding="utf-8") as fh:
    fh.write(json.dumps({"event": "result", "model": "x", "outcome": "ok", "cost_usd": 1.21}) + "\n")
check("spent_total sums cost_usd of every result in every log", abs(S.spent_total(d) - 1.21) < 1e-12)
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0))
code, out, d, _ = run(QWEN, srv, d=d)
check("cap: spent $1.21 + worst case $0.047 > $1.25 -> STOP before call 1, nothing sent",
      code == 1 and srv.n_chat() == 0 and "cap" in out and "nothing sent" in out, out[-400:])
check("cap: a cap_stop record is logged with spent, worst case and cap",
      any(r["event"] == "cap_stop" and r["cap_usd"] == 1.25 and abs(r["spent_usd"] - 1.21) < 1e-12 for r in log(d, QWEN)))
d = new_dir(BEFORE[QWEN])
with open(d / "logs" / "earlier.jsonl", "w", encoding="utf-8") as fh:
    fh.write(json.dumps({"event": "result", "model": "x", "outcome": "ok", "cost_usd": 1.20}) + "\n")
srv = FakeServer([or_ok(QWEN, d_, "Alibaba", cost=0.01) for d_ in S.DOCS], key_usage=(10.0, 10.01))
code, out, d, _ = run(QWEN, srv, d=d)
check("cap: call 1 fits ($1.20 + 0.0474 <= 1.25), after its $0.01 call 2 would not ($1.21 + 0.0474) -> call 1 sent, call 2 not",
      code == 1 and srv.n_chat() == 1 and any(r["event"] == "cap_stop" for r in log(d, QWEN)), out[-300:])
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0), limit_remaining=0.01)
code, out, d, _ = run(QWEN, srv)
check("OpenRouter limit_remaining $0.01 < worst case of call 1 -> STOP, nothing sent", code == 1 and srv.n_chat() == 0)
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=("fail",))
code, out, d, _ = run(QWEN, srv)
check("balance read before fails -> STOP, nothing sent", code == 1 and srv.n_chat() == 0)

srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0024))
code, out, d, waits = run(QWEN, srv)
sc = [r for r in log(d, QWEN) if r["event"] == "spend_check"]
check("spend check: usage +0.0024 = summed cost 0.0024 -> ok, no wait", code == 0 and waits == [] and sc and sc[0]["ok"] is True)
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0, 10.0024))
code, out, d, waits = run(QWEN, srv)
bal = [r for r in log(d, QWEN) if r["event"] == "balance"]
check("spend check: first read after does not match, wait 60 s, re-read matches -> ok (exit 0)",
      code == 0 and waits == [60] and [b["when"] for b in bal] == ["before", "after", "after_recheck"], (code, waits, [b.get("when") for b in bal]))
check("spend check: both reads logged, spend_check ok after recheck",
      [r for r in log(d, QWEN) if r["event"] == "spend_check"][-1]["ok"] is True
      and len([r for r in log(d, QWEN) if r["event"] == "spend_check"]) == 2)
check("spend check: 're-read' said on screen", "re-read" in out)
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0, 10.0))
code, out, d, waits = run(QWEN, srv)
check("spend check: still no match after the re-read -> ALARM stop (exit 1), ALARM_STOP.json written",
      code == 1 and waits == [60] and (d / "ALARM_STOP.json").is_file() and "ALARM" in out)
srv2 = FakeServer([mi_ok(d_) for d_ in S.DOCS])
code2, out2, _, _ = run(NANO, srv2, d=d)
check("after an ALARM every later run is refused, nothing sent", code2 == 2 and srv2.n_chat() == 0 and "ALARM" in out2)
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, "fail", "fail"))
code, out, d, waits = run(QWEN, srv)
check("spend check: balance read after fails twice -> ALARM stop", code == 1 and waits == [60] and (d / "ALARM_STOP.json").is_file())
srv = FakeServer([or_ok(QWEN, "DOC-14", "Alibaba", cost=None), or_ok(QWEN, "DOC-08", "Alibaba", cost=None)],
                 key_usage=(10.0, 10.0 + 2 * (1900 * 0.06e-6 + 3000 * 0.36e-6)))
code, out, d, _ = run(QWEN, srv)
r = results(d, QWEN)[0]
check("no usage.cost in the response -> cost computed from tokens, cost_source computed",
      r["cost_source"] == "computed" and abs(r["cost_usd"] - (1900 * 0.06e-6 + 3000 * 0.36e-6)) < 1e-12 and code == 0, (code, r.get("cost_source")))

# ================================================================== 6. run rules: twice, rerun, order, approval, pins
print("\n== never twice, rerun rule, order, approval, pins")
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0024))
code, out, d, _ = run(QWEN, srv)
srv2 = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0024))
code2, out2, _, _ = run(QWEN, srv2, d=d)
check("second run after an ok run: REFUSED (exit 2), nothing sent, no balance read", code2 == 2 and srv2.calls == [] and "REFUSED" in out2)
srv = FakeServer([(429, {"error": {"message": "Rate limit", "code": 429}})], key_usage=(10.0, 10.0))
code, out, d, _ = run(QWEN, srv)
srv2 = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0024))
code2, out2, _, _ = run(QWEN, srv2, d=d)
check("rerun after a 429 with no tokens and no reply: ALLOWED, both calls sent, exit 0", code2 == 0 and srv2.n_chat() == 2, out2[-300:])
check("rerun: screen says rerun allowed; log has a rerun_allowed note", "rerun allowed" in out2
      and any(r["event"] == "rerun_allowed" and "rejected before the model answered" in r["note"] for r in log(d, QWEN)))
srv3 = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS])
code3, out3, _, _ = run(QWEN, srv3, d=d)
check("a further run after the rerun (which had replies): REFUSED", code3 == 2 and srv3.calls == [])
srv = FakeServer([rej], key_usage=(10.0, 10.0))
code, out, d, _ = run(QWEN, srv)
srv2 = FakeServer([(400, {"error": {"message": "bad", "code": 400}})], key_usage=(10.0, 10.0))
code2, out2, _, _ = run(QWEN, srv2, d=d)
srv3 = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0024))
code3, out3, _, _ = run(QWEN, srv3, d=d)
check("rerun after two rejected runs (404, 400): ALLOWED", code2 == 1 and code3 == 0 and srv3.n_chat() == 2)
for label, beh in (("a timeout", socket.timeout("t")), ("a cut-off reply with tokens",
                   or_ok(QWEN, "DOC-14", "Alibaba", content="{", finish="length")), ("a pin mismatch", or_ok(QWEN, "DOC-14", "Venice"))):
    srv = FakeServer([beh], key_usage=(10.0, 10.0))
    code, out, d, _ = run(QWEN, srv)
    srv2 = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0))
    code2, out2, _, _ = run(QWEN, srv2, d=d)
    check(f"rerun after {label}: REFUSED (the model may have answered)", code2 == 2 and srv2.calls == [], out2[-200:])
srv = FakeServer([or_ok(QWEN, "DOC-14", "Alibaba"), (429, {"error": {"message": "Rate limit", "code": 429}})], key_usage=(10.0, 10.0012))
code, out, d, _ = run(QWEN, srv)
srv2 = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS])
code2, out2, _, _ = run(QWEN, srv2, d=d)
check("rerun after call 1 ok + call 2 429: REFUSED (call 1 had a reply)", code2 == 2 and srv2.calls == [])

srv = FakeServer([mi_ok(d_) for d_ in S.DOCS])
code, out, d, _ = run(NANO, srv, d=new_dir(()))
check("order: Nano before Qwen has run -> REFUSED, nothing sent", code == 2 and srv.calls == [] and "order" in out.lower())
srv = FakeServer([or_ok(LITE, d_, "Google AI Studio") for d_ in S.DOCS])
code, out, d, _ = run(LITE, srv, d=new_dir((QWEN, NANO)))
check("order: Flash-Lite before Gemini 3.8 Flash has run -> REFUSED", code == 2 and srv.calls == [])
d = new_dir(())
srvs = {}
codes = []
for m in S.ORDER:
    srvs[m] = FakeServer([mi_ok(x) if m == NANO else or_ok(m, x, PROVIDER[m]) for x in S.DOCS], key_usage=(10.0, 10.0024))
    codes.append(run(m, srvs[m], d=d)[0])
check("order: all four in order in one folder -> each exit 0", codes == [0, 0, 0, 0], codes)
check("spent_total after the four runs = 6 x 0.0012 (OpenRouter) + 2 Nano computed",
      abs(S.spent_total(d) - (6 * 0.0012 + 2 * (1900 * 0.105e-6 + 900 * 0.30e-6))) < 1e-9, S.spent_total(d))

d = new_dir(())
srv = FakeServer([or_ok(QWEN, x, "Alibaba") for x in S.DOCS])
out = io.StringIO()
with contextlib.redirect_stdout(out):
    code = S.main(["--run", "--model", QWEN], env_file=d / "fake_env.txt", out_dir=d, opener=srv, sleeper=lambda s: None)
check("no --i-approve -> REFUSED, nothing sent", code == 2 and srv.calls == [])
with contextlib.redirect_stdout(io.StringIO()):
    code = S.main(["--run", "--model", "qwen/qwen3.8-27b", "--i-approve"], env_file=d / "fake_env.txt", out_dir=d, opener=srv, sleeper=lambda s: None)
check("model not in the test -> REFUSED", code == 2 and srv.calls == [])
code, out, d, _ = run(NANO, FakeServer([mi_ok(x) for x in S.DOCS]), allowlist=())
check("Nano with an empty allowlist -> REFUSED", code == 2 and "allowlist" in out)
code, out, d, _ = run(NANO, FakeServer([mi_ok(x) for x in S.DOCS]), allowlist=("mistral-small",))
check('Nano with an allowlist name without "nano" -> REFUSED', code == 2)
bad_pins = dict(S.PINS); first = next(iter(bad_pins)); bad_pins[first] = "0" * 64
srv = FakeServer([or_ok(QWEN, x, "Alibaba") for x in S.DOCS])
code, out, d, _ = run(QWEN, srv, pins=bad_pins)
check("a pinned input with a different hash -> REFUSED, nothing sent, no key read", code == 2 and srv.calls == [] and "hash" in out)
d = new_dir(BEFORE[QWEN]); (d / "fake_env.txt").write_text("MISTRAL_API_KEY=" + FAKE_MI + "\n", encoding="utf-8")
srv = FakeServer([or_ok(QWEN, x, "Alibaba") for x in S.DOCS])
code, out, d, _ = run(QWEN, srv, d=d)
check("OpenRouter key missing -> STOP, nothing sent", code == 1 and srv.calls == [])

print("\n== dry run (no key, no network, no file written)")
d = new_dir(())
orig_load = S.load_key
S.load_key = lambda *a, **k: (_ for _ in ()).throw(AssertionError("key read in dry run"))
for m in S.ORDER:
    out = io.StringIO()
    srv = FakeServer([])
    files_before = sorted(p.name for p in d.rglob("*"))
    with contextlib.redirect_stdout(out):
        code = S.main(["--dry-run", "--model", m], env_file=d / "fake_env.txt", out_dir=d, opener=srv, sleeper=lambda s: None)
    check(f"dry run {m}: exit 0, no opener call, no key read, no file written", code == 0 and srv.calls == []
          and sorted(p.name for p in d.rglob("*")) == files_before, out.getvalue()[-300:])
    check(f"dry run {m}: shows max_tokens, worst case and the cap, never the prompt text",
          str(SETTINGS[m]["max_tokens"]) in out.getvalue() and "worst case" in out.getvalue() and "1.25" in out.getvalue()
          and sentences("DOC-14")[0] not in out.getvalue())
S.load_key = orig_load

print("\n== key loader and Scrubber")
check("load_key reads only the named key from the key file",
      S.load_key("OPENROUTER_API_KEY", new_dir(()) / "fake_env.txt") == FAKE_OR and S.load_key("MISTRAL_API_KEY", new_dir(()) / "fake_env.txt") == FAKE_MI)
echo = (401, {"error": {"message": f"Invalid key Bearer {FAKE_OR} (key {FAKE_OR[:12]}...{FAKE_OR[-8:]})", "code": 401}})
srv = FakeServer([echo], key_usage=(10.0, 10.0), label=f"{FAKE_OR[:10]}...{FAKE_OR[-6:]}")
code, out, d, _ = run(QWEN, srv)
txt = all_text(d, out)
check("401 body that echoes the key: STOP; no key piece of 6+ characters on screen or in any file", code == 1 and not leaks(txt, FAKE_OR), leaks(txt, FAKE_OR)[:3])
check("balance read: the label field (holds a cut key) is never printed or saved", srv.label not in txt and '"label"' not in txt)
check("balance read: only usage, usage_daily, limit, limit_remaining kept",
      all(set(r["data"]) <= {"usage", "usage_daily", "limit", "limit_remaining"} for r in log(d, QWEN) if r["event"] == "balance"))
srv = FakeServer([(400, {"message": "bad key " + FAKE_MI})])
code, out, d, _ = run(NANO, srv)
check("Mistral error that echoes the key: no key piece anywhere", code == 1 and not leaks(all_text(d, out), FAKE_MI))

print("\n== copied-sentence check and v2 path")
s1, s2 = sentences("DOC-14")
cc = S.copied_check([f"{s1} - wrong", f"\u201c{s2}\u201d - wrong", "Something never written - wrong",
                     f"{s1.replace(' ', '  ')} - wrong", "None of this - is real - at all"], DOC_TEXT["DOC-14"])
check("copied: plain copy found; curly-quoted copy found; invented sentence not found",
      [c["found"] for c in cc[:3]] == [True, True, False], cc[:3])
check("copied: doubled spaces -> not found word for word, but loose match True", cc[3]["found"] is False and cc[3]["loose"] is True)
check("copied: every split point at ' - ' is tried", cc[4]["found"] is False and len(cc) == 5)
nfd = unicodedata.normalize("NFD", "Caf\u00e9")
check("copied: NFC on both sides (NFD text matches NFC document)", S.copied_check([nfd + " - x"], "We sell at the Caf\u00e9 daily.")[0]["found"] is True)
check("copied: a sentence that itself contains ' - ' is found by a later split point",
      S.copied_check(["Sales - mostly online - grew. - wrong"], "Intro. Sales - mostly online - grew. End.")[0]["found"] is True)
P3 = S.P.parse(good_reply_json("DOC-14"))
check("v2 path: judge input from the v3 reply equals the one from a v2-style reply (real DOC-14 flaws)",
      S.v2_path_identical(P3, S.flaws_for("DOC-14")) is True)
check("flaws_for: 4 flaws per test document, in file order", len(S.flaws_for("DOC-14")) == 4 and len(S.flaws_for("DOC-08")) == 4)

# ================================================================== 7. safety
print("\n== safety")
src = (HERE / "paid_test.py").read_text(encoding="utf-8")
check("script source: no temperature / reasoning / seed / top_p setting is sent",
      not re.search(r"""["'](temperature|reasoning_effort|reasoning|seed|top_p|top_k)["']\s*:""", src))
check("script source: the key file path is named once (ROOT / \".env\")", src.count('ROOT / ".env"') == 1)
check("script source: no retry loop around sending", not re.search(r"for\s+\w+\s+in\s+range\([^)]*\)\s*:\s*\n[^\n]*send", src))
for rel, h in READ_ONLY.items():
    check(f"safety: {rel} unchanged", sha(ROOT / rel) == h)
check("safety: no __pycache__ created", all(d_.exists() == PYCACHE_BEFORE[d_] for d_ in PYCACHE))
shutil.rmtree(TMP)
after = sorted(p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file())
check("safety: tests/_tmp removed; no other file in the folder created or removed by the tests", after == FOLDER_BEFORE, set(after) ^ set(FOLDER_BEFORE))

n_pass = sum(RESULTS)
print(f"\n{n_pass}/{len(RESULTS)} passed")
sys.exit(0 if n_pass == len(RESULTS) else 1)
