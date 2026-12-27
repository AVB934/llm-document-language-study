"""test_paid_test_rev1.py: offline tests for paid_test_rev1.py (2026-12-22). A copy of test_paid_test.py (kept unchanged,
it still tests paid_test.py) with the rev1 tests added BEFORE paid_test_rev1.py was written, with the expected answers.

rev1 changes tested here: (1) every OpenRouter balance read is printed (usage, limit, limit remaining; "limit: none set
(our $1.25 cap is the guard)" when the key has no limit); (2) the spend stop is one-way: any mismatch -> wait 60 s,
re-read once; stop (ALARM) only if the usage rise is MORE than the summed cost + $0.001, or if both after-reads fail;
a smaller rise -> a note, no stop; (3) --balance: one GET to the key's info page, 4 lines, nothing written.
Changed on purpose from the old file: the target script (paid_test_rev1.py), the temp folder (tests/_tmp_rev1), the
FakeServer (limit / free-tier / 401 options), and the old test "still no match after the re-read -> ALARM", which used a
SMALLER rise (usage unchanged): it now uses a BIGGER rise; the smaller rise has its own test (note, no stop).

No network (real sockets and urlopen blocked), no real key, no .env: fake server (an opener function), fake keys in
tests/_tmp_rev1/fake_env.txt, environment key variables removed in this process. Every temporary file is inside
tests/_tmp_rev1/ and removed at the end. Real inputs (prompt_v3 files, documents, judge inputs) are only read; their
hashes are checked before and after.

Run from paid_test_2026-12-21/:  python -I tests/test_paid_test_rev1.py
"""
import sys
sys.dont_write_bytecode = True
import contextlib, hashlib, importlib.util, io, json, math, os, re, shutil, socket, unicodedata, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # paid_test_2026-12-21/
ROOT = HERE.parent
TMP = HERE / "tests" / "_tmp_rev1"
SCRIPT = "paid_test_rev1.py"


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
FOLDER_BEFORE = sorted(p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file() and "_tmp_rev1" not in p.parts)
PYCACHE = [ROOT / "prompt_v3_2026-12-21/__pycache__", ROOT / "mistral_check_2026-12-21/__pycache__",
           ROOT / "parser_fix_2026-12-16/__pycache__", ROOT / "pilot5_english_free/__pycache__", HERE / "__pycache__"]
PYCACHE_BEFORE = {d: d.exists() for d in PYCACHE}

spec = importlib.util.spec_from_file_location("paid_test_rev1", HERE / SCRIPT)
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

    def __init__(self, chat, key_usage=(10.0, 10.0), label=None, limit_remaining=50.0, limit=100.0, free_tier=False):
        """limit=None -> the key has no limit (limit and limit_remaining are null, as OpenRouter sends them).
        free_tier="missing" -> no is_free_tier field. key_usage entries: a number, "fail" (HTTP 500), "fail401"
        (HTTP 401 whose body echoes the key), "timeout" (no answer)."""
        self.chat, self.key_usage, self.calls = list(chat), list(key_usage), []
        self.label = label if label is not None else FAKE_OR[:14] + "..." + FAKE_OR[-3:]
        self.limit_remaining = limit_remaining if limit is not None else None
        self.limit, self.free_tier = limit, free_tier
        self.chat_bodies = []

    def __call__(self, req, timeout=None):
        url = req.full_url
        body = json.loads(req.data.decode("utf-8")) if req.data else None
        self.calls.append(dict(url=url, method=req.get_method(), headers=dict(req.header_items()), body=body, timeout=timeout))
        if url.endswith("/key"):
            u = self.key_usage.pop(0) if len(self.key_usage) > 1 else self.key_usage[0]
            if u == "fail":
                raise urllib.error.HTTPError(url, 500, "err", {}, io.BytesIO(b'{"error":"down"}'))
            if u == "fail401":
                raise urllib.error.HTTPError(url, 401, "err", {}, io.BytesIO(
                    json.dumps({"error": {"message": f"No auth credentials found for Bearer {FAKE_OR}", "code": 401}}).encode()))
            if u == "timeout":
                raise socket.timeout("timed out")
            data = {"label": self.label, "usage": u, "usage_daily": u, "limit": self.limit,
                    "limit_remaining": self.limit_remaining, "is_free_tier": self.free_tier}
            if self.free_tier == "missing":
                del data["is_free_tier"]
            return FakeResp(200, json.dumps({"data": data}).encode())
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
# CHANGED ON PURPOSE (rev1): the old test used usage (10.0, 10.0, 10.0) = a SMALLER rise and expected an ALARM.
# Under the one-way rule the ALARM needs a BIGGER rise: usage +0.01 against a summed cost of 0.0024.
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.01, 10.01))
code, out, d, waits = run(QWEN, srv)
check("spend check: rise BIGGER than the summed cost, still bigger after the re-read -> ALARM stop (exit 1), ALARM_STOP.json written",
      code == 1 and waits == [60] and (d / "ALARM_STOP.json").is_file() and "ALARM" in out, (code, waits, out[-300:]))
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

# ================================================================== 5b. rev1: balance printing and the one-way spend stop
print("\n== rev1: balance printed after every read; no-limit key; one-way spend stop")
NONE_SET = "limit: none set (our $1.25 cap is the guard)"


def verdicts(d, model=QWEN):
    return [r.get("verdict") for r in log(d, model) if r["event"] == "spend_check"]


srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0024))
code, out, d, waits = run(QWEN, srv)
check("print: balance before = usage, limit, limit remaining",
      "OpenRouter balance before: usage $10.000000 | limit $100.000000 | limit remaining $50.000000" in out, out[:600])
check("print: balance after = usage, limit, limit remaining (NEW in rev1)",
      "OpenRouter balance after: usage $10.002400 | limit $100.000000 | limit remaining $50.000000" in out, out[-600:])
check("match: one spend_check, verdict match, ok True, no wait, exit 0", code == 0 and waits == [] and verdicts(d) == ["match"]
      and [r for r in log(d, QWEN) if r["event"] == "spend_check"][0]["ok"] is True, (code, waits, verdicts(d)))

srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0024), limit=None)
code, out, d, waits = run(QWEN, srv)
bal = [r for r in log(d, QWEN) if r["event"] == "balance"]
check("NO-LIMIT key (limit and limit_remaining null): the run is NOT stopped for that -> both calls sent, exit 0",
      code == 0 and srv.n_chat() == 2, (code, out[-400:]))
check(f"NO-LIMIT key: '{NONE_SET}' printed before AND after", out.count(NONE_SET) == 2, out)
check("NO-LIMIT key: usage still printed before and after", "OpenRouter balance before: usage $10.000000 | " + NONE_SET in out
      and "OpenRouter balance after: usage $10.002400 | " + NONE_SET in out, out)
check("NO-LIMIT key: both balance reads logged with limit null", [b["when"] for b in bal] == ["before", "after"]
      and all(b["data"]["limit"] is None and b["data"]["limit_remaining"] is None and b["error"] is None for b in bal), bal)
check("NO-LIMIT key: no ALARM", not (d / "ALARM_STOP.json").exists())

srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0, 10.0024))
code, out, d, waits = run(QWEN, srv)
check("print: the re-read is printed too (usage, limit, limit remaining)",
      "OpenRouter balance after the re-read: usage $10.002400 | limit $100.000000 | limit remaining $50.000000" in out, out[-600:])
check("smaller first, match on the re-read: verdicts [smaller, match], exit 0, no ALARM",
      code == 0 and verdicts(d) == ["smaller", "match"] and not (d / "ALARM_STOP.json").exists(), verdicts(d))

# smaller rise (usage does not move at all): a NOTE, no stop
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0, 10.0))
code, out, d, waits = run(QWEN, srv)
sc = [r for r in log(d, QWEN) if r["event"] == "spend_check"]
check("SMALLER rise (usage +0 vs summed cost 0.0024): wait 60 s, re-read, then only a note -> exit 0, NO ALARM",
      code == 0 and waits == [60] and not (d / "ALARM_STOP.json").exists(), (code, waits, out[-400:]))
check("SMALLER rise: both after-reads logged (before, after, after_recheck)",
      [r["when"] for r in log(d, QWEN) if r["event"] == "balance"] == ["before", "after", "after_recheck"])
check("SMALLER rise: verdicts [smaller, smaller]; the last record carries a note and stop False",
      verdicts(d) == ["smaller", "smaller"] and "smaller" in str(sc[-1].get("note", "")) and sc[-1].get("stop") is False, sc[-1:])
check("SMALLER rise: 'NOTE' and 'no stop' on screen", "NOTE" in out and "no stop" in out, out[-400:])
check("SMALLER rise: run_end says spend_ok True", [r for r in log(d, QWEN) if r["event"] == "run_end"][-1]["spend_ok"] is True)
srv2 = FakeServer([mi_ok(d_) for d_ in S.DOCS])
code2, out2, _, _ = run(NANO, srv2, d=d)
check("SMALLER rise: the next model (Nano) is NOT refused -> exit 0", code2 == 0 and srv2.n_chat() == 2, out2[-300:])

# bigger rise: stop only AFTER the re-check
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.01, 10.0024))
code, out, d, waits = run(QWEN, srv)
check("BIGGER on the first after-read alone does NOT stop: wait 60 s, re-read matches -> exit 0, no ALARM (logic test)",
      code == 0 and waits == [60] and verdicts(d) == ["bigger", "match"] and not (d / "ALARM_STOP.json").exists(), (code, verdicts(d)))
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.01, 10.01))
code, out, d, waits = run(QWEN, srv)
sc = [r for r in log(d, QWEN) if r["event"] == "spend_check"]
check("BIGGER rise after the re-check: verdicts [bigger, bigger], stop True, ALARM_STOP.json, exit 1",
      code == 1 and verdicts(d) == ["bigger", "bigger"] and sc[-1].get("stop") is True and (d / "ALARM_STOP.json").is_file())
alarm = json.loads((d / "ALARM_STOP.json").read_text(encoding="utf-8"))
check("BIGGER rise: ALARM_STOP.json says why (bigger rise), with usage change and summed cost",
      "bigger" in alarm["reason"] and abs(alarm["usage_change"] - 0.01) < 1e-9 and abs(alarm["summed_cost"] - 0.0024) < 1e-12, alarm)
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.01, 10.01), limit=None)
code, out, d, waits = run(QWEN, srv)
check("BIGGER rise on a NO-LIMIT key (e.g. someone else spending on a shared key): ALARM, exit 1",
      code == 1 and (d / "ALARM_STOP.json").is_file() and out.count(NONE_SET) == 3, (code, out.count(NONE_SET)))

# the $0.001 edge
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0033))
code, out, d, waits = run(QWEN, srv)
check("edge: rise = cost + $0.0009 -> match, no wait", code == 0 and waits == [] and verdicts(d) == ["match"], verdicts(d))
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0035, 10.0035))
code, out, d, waits = run(QWEN, srv)
check("edge: rise = cost + $0.0011 (twice) -> bigger, ALARM", code == 1 and verdicts(d) == ["bigger", "bigger"]
      and (d / "ALARM_STOP.json").is_file(), verdicts(d))
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, 10.0013, 10.0013))
code, out, d, waits = run(QWEN, srv)
check("edge: rise = cost - $0.0011 (twice) -> smaller, note only, exit 0", code == 0 and verdicts(d) == ["smaller", "smaller"]
      and not (d / "ALARM_STOP.json").exists(), verdicts(d))

# failed after-read
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, "fail", "fail"))
code, out, d, waits = run(QWEN, srv)
bal = [r for r in log(d, QWEN) if r["event"] == "balance"]
check("FAILED after-read (both): STOP with ALARM, exit 1, verdicts [read_failed, read_failed]",
      code == 1 and waits == [60] and verdicts(d) == ["read_failed", "read_failed"] and (d / "ALARM_STOP.json").is_file())
check("FAILED after-read: both reads logged with their error", [b["when"] for b in bal] == ["before", "after", "after_recheck"]
      and bal[1]["error"] and bal[2]["error"], bal)
check("FAILED after-read: 'read failed' printed for the after-read and the re-read", out.count("read failed") >= 2, out[-500:])
check("FAILED after-read: ALARM reason names the failed read", "read failed" in json.loads((d / "ALARM_STOP.json").read_text(encoding="utf-8"))["reason"])
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, "fail", 10.0024))
code, out, d, waits = run(QWEN, srv)
check("failed first after-read, re-read works and matches -> spend checked, exit 0, no ALARM",
      code == 0 and waits == [60] and verdicts(d) == ["read_failed", "match"] and not (d / "ALARM_STOP.json").exists(), verdicts(d))
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, "fail", 10.01))
code, out, d, waits = run(QWEN, srv)
check("failed first after-read, re-read shows a BIGGER rise -> ALARM", code == 1 and verdicts(d) == ["read_failed", "bigger"]
      and (d / "ALARM_STOP.json").is_file())
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, "fail", 10.0))
code, out, d, waits = run(QWEN, srv)
check("failed first after-read, re-read shows a SMALLER rise -> note only, exit 0", code == 0 and verdicts(d) == ["read_failed", "smaller"]
      and not (d / "ALARM_STOP.json").exists())
srv = FakeServer([or_ok(QWEN, d_, "Alibaba") for d_ in S.DOCS], key_usage=(10.0, "timeout", "timeout"))
code, out, d, waits = run(QWEN, srv)
check("after-read timing out twice -> ALARM (same as a failed read)", code == 1 and (d / "ALARM_STOP.json").is_file())
check("spend tolerance and wait unchanged: $0.001, 60 s", S.SPEND_TOLERANCE == 0.001 and S.RECHECK_WAIT == 60)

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

# ================================================================== 6b. rev1: --balance (read only)
print("\n== rev1: --balance (one GET to the key's info page; no model call; nothing written)")
KEY_URL = "https://openrouter.ai/api/v1/key"


def bal_run(server, d=None, argv=("--balance",), env_text=None):
    d = d or new_dir(())
    if env_text is not None:
        (d / "fake_env.txt").write_text(env_text, encoding="utf-8")
    before = sorted(p.relative_to(d).as_posix() for p in d.rglob("*"))
    folder_before = sorted(p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file() and "_tmp_rev1" not in p.parts)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = S.main(list(argv), env_file=d / "fake_env.txt", out_dir=d, opener=server, sleeper=lambda s: None)
    wrote = (sorted(p.relative_to(d).as_posix() for p in d.rglob("*")) != before
             or sorted(p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file() and "_tmp_rev1" not in p.parts) != folder_before)
    return code, out.getvalue(), d, wrote


cut_label = f"{FAKE_OR[:14]}...{FAKE_OR[-3:]}"
srv = FakeServer([], key_usage=(12.345678,), label=cut_label, limit=100.0, limit_remaining=87.654322, free_tier=False)
code, out, d, wrote = bal_run(srv)
lines = out.splitlines()
check("--balance: exit 0", code == 0, out)
check("--balance: exactly 1 request, GET to the key's info page", len(srv.calls) == 1 and srv.calls[0]["url"] == KEY_URL
      and srv.calls[0]["method"] == "GET" and srv.calls[0]["body"] is None, srv.calls)
check("--balance: timeout 60 s", srv.calls[0]["timeout"] == 60)
check("--balance: no chat call (no model call, no cost)", srv.n_chat() == 0 and not any("chat" in c["url"] or "generation" in c["url"] for c in srv.calls))
check("--balance: OpenRouter key only, in the Authorization header",
      {k.lower(): v for k, v in srv.calls[0]["headers"].items()}.get("authorization") == "Bearer " + FAKE_OR and FAKE_MI not in json.dumps(srv.calls))
check("--balance: no file written (out folder and paid_test folder unchanged)", wrote is False)
check("--balance: prints exactly 4 lines", len(lines) == 4, lines)
check("--balance: every line starts with [balance]", all(ln.startswith("[balance] ") for ln in lines), lines)
check("--balance: line 1 usage", lines[0] == "[balance] usage: $12.345678", lines[:1])
check("--balance: line 2 limit", lines[1] == "[balance] limit: $100.000000", lines[1:2])
check("--balance: line 3 limit remaining", lines[2] == "[balance] limit remaining: $87.654322", lines[2:3])
check("--balance: line 4 free-tier key: no", lines[3] == "[balance] free-tier key: no", lines[3:4])
check("--balance: the label (a cut key) never printed; the word 'label' never printed", cut_label not in out and "label" not in out.lower())
check("--balance: no piece of the fake key (6+ characters) printed", not leaks(out, FAKE_OR) and not leaks(out, FAKE_MI))
check("--balance: no ALARM_STOP.json and no logs written", not (d / "ALARM_STOP.json").exists() and list((d / "logs").iterdir()) == [])

names = []
orig_load = S.load_key
S.load_key = lambda name, *a, **k: (names.append(name), orig_load(name, *a, **k))[1]
srv = FakeServer([], key_usage=(1.0,))
bal_run(srv)
S.load_key = orig_load
check("--balance: reads only OPENROUTER_API_KEY (never the Mistral key)", names == ["OPENROUTER_API_KEY"], names)

srv = FakeServer([], key_usage=(3.5,), limit=None, free_tier=True)
code, out, d, wrote = bal_run(srv)
lines = out.splitlines()
check("--balance NO-LIMIT key: exit 0, 4 lines", code == 0 and len(lines) == 4, lines)
check(f"--balance NO-LIMIT key: '{NONE_SET}'", lines[1:2] == ["[balance] " + NONE_SET], lines)
check("--balance NO-LIMIT key: limit remaining 'none (no limit set)'", lines[2:3] == ["[balance] limit remaining: none (no limit set)"], lines)
check("--balance: is_free_tier true -> 'free-tier key: yes'", lines[3:4] == ["[balance] free-tier key: yes"], lines)
srv = FakeServer([], key_usage=(3.5,), free_tier="missing")
code, out, d, wrote = bal_run(srv)
check("--balance: is_free_tier missing -> 'free-tier key: unknown'", code == 0 and out.splitlines()[3:4] == ["[balance] free-tier key: unknown"], out)

srv = FakeServer([], key_usage=(1.0,))
code, out, d, wrote = bal_run(srv, env_text="MISTRAL_API_KEY=" + FAKE_MI + "\n")
check("--balance: OpenRouter key missing -> STOP (exit 1), 0 requests, one line, nothing written",
      code == 1 and srv.calls == [] and len(out.splitlines()) == 1 and "STOP" in out and wrote is False, out)
check("--balance: missing-key message never shows the Mistral key", not leaks(out, FAKE_MI))

for label, beh, want in (("HTTP 401 (body echoes the key)", "fail401", "401"), ("HTTP 500", "fail", "500"), ("timeout", "timeout", "timeout")):
    srv = FakeServer([], key_usage=(beh,))
    code, out, d, wrote = bal_run(srv)
    lines = out.splitlines()
    check(f"--balance {label}: exit 1, exactly 1 request (no retry), no chat call", code == 1 and len(srv.calls) == 1 and srv.n_chat() == 0, srv.calls)
    check(f"--balance {label}: exactly ONE error line, starts with [balance] STOP, names {want}",
          len(lines) == 1 and lines[0].startswith("[balance] STOP") and want in lines[0].lower(), lines)
    check(f"--balance {label}: error line scrubbed (no key piece of 6+ characters)", not leaks(out, FAKE_OR), leaks(out, FAKE_OR)[:3])
    check(f"--balance {label}: nothing written", wrote is False)

for argv, label in ((("--balance", "--model", QWEN), "--balance with --model"), (("--balance", "--i-approve"), "--balance with --i-approve")):
    srv = FakeServer([], key_usage=(1.0,))
    code, out, d, wrote = bal_run(srv, argv=argv)
    check(f"{label} -> REFUSED (exit 2), 0 requests", code == 2 and srv.calls == [] and "REFUSED" in out, out)
for argv, label in ((("--run", "--i-approve"), "--run without --model"), (("--dry-run",), "--dry-run without --model")):
    srv = FakeServer([], key_usage=(1.0,))
    code, out, d, wrote = bal_run(srv, argv=argv)
    check(f"{label} -> REFUSED (exit 2), 0 requests", code == 2 and srv.calls == [] and "REFUSED" in out, out)
d = new_dir(()); (d / "ALARM_STOP.json").write_text("{}\n", encoding="utf-8")
srv = FakeServer([], key_usage=(1.0,))
code, out, d, wrote = bal_run(srv, d=d)
check("--balance still works when ALARM_STOP.json exists (read only) and leaves it unchanged",
      code == 0 and len(srv.calls) == 1 and (d / "ALARM_STOP.json").read_text(encoding="utf-8") == "{}\n")
check("--balance: the pinned inputs are unchanged after the balance tests", S.check_pins() == [], S.check_pins())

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
src = (HERE / SCRIPT).read_text(encoding="utf-8")
check("old paid_test.py kept unchanged (sha 67f4f513...)",
      sha(HERE / "paid_test.py") == "67f4f5134bafaec85ff497f0127e05f1a4093974c3975e1f76f4e94e62f9edfe")
check("old tests/test_paid_test.py kept unchanged (sha 3832a244...)",
      sha(HERE / "tests" / "test_paid_test.py") == "3832a2443b60bc06f95b6f9328849ef69517ab19572f49258100e0db446be5d2")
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
