"""run_judge_2026-12-18_v7.py: v7 = v6 (run_judge_2026-12-18_v6.py, unchanged) with ONE change, decided 2026-12-18:
  in the --retry-failed round each reply gets ONE attempt only (no inner retry). A technical failure in the round
  is recorded as failed at once and counts towards the 3-in-a-row stop. The main round (plain --run) is unchanged:
  a technical failure there is still retried once.
--- v6 docstring follows ---
run_judge_2026-12-18_v6.py: v6 = v5 (run_judge_2026-12-18_v5.py, unchanged) plus --retry-failed:
  --run --i-approve --model z-ai/glm-5.3:free --run-dir judge_pilot_run<N> --retry-failed
  * Same model, folder, message, Decart status 0, spend and ALARM checks as v5 --run.
  * Re-sends ONLY replies whose final record is "failed" and whose every recorded attempt was a technical
    failure of kind HTTP 429, HTTP 5xx, or timeout (also an OpenRouter error body with code 429 or 5xx).
    Never invalid_json, ok or provider_mismatch; never a failed reply that had an empty reply, another 4xx or a
    connection error (those stay failed).
  * One extra round only: a reply that already has a retry-round record ("round": "retry1") is never sent again.
    Running --retry-failed again only sends eligible replies not yet tried in the round (e.g. after a stop).
  * Inside the round each reply is handled as in v5 (one send, a technical failure retried once), the same
    3-failed-in-a-row stop and the same spend checks. [v7: ONE attempt per reply in the round, no inner retry]
  * Old records are kept unchanged; new records are appended to calls.jsonl with "round": "retry1".
  * Screen output sealed as in v5 (counts, failures, spend only).
Without --retry-failed, v6 behaves exactly as v5.
--- v5 docstring follows ---
run_judge_2026-12-18_v5.py: MAIN judge run on all 360 pilot replies, judge z-ai/glm-5.3:free (Decart, pinned).
v5 = v3 (run_judge_2026-12-17_v3.py, unchanged, settings from judge_config_2026-12-17_v3.json, unchanged) plus:
  * --dry-run / --run build one message for EACH of the 360 replies in parsed_pilot_2026-12-16.jsonl (file order),
    with the same text as v3's build_jobs (the dry run proves it: the 20 practice messages are rebuilt and must be
    byte-identical to dryrun/messages.jsonl, sha256 8d45ec27...). Records are keyed by call_id (never sent).
  * --run-dir must be judge_pilot_run<N>; the dry run saves the 360 messages in <run-dir>/dryrun/messages.jsonl and
    --run refuses unless the messages it builds equal that file exactly.
  * --run only with --model z-ai/glm-5.3:free. --compare is refused (no hand marks for the pilot set; sealed).
  * SEALED: the screen shows only call counts, failures and spend. Nothing about TRUE/FALSE, problem numbers,
    hit rates, validator error text or per-reply results is printed or put in a report; it goes only to the
    run folder (calls.jsonl).
  * Leak check also covers all 80 reply codes, all 360 call_ids and the 3 study model ids (whole message).
  * The 24-hour attempt counter also counts attempts in practice_run_2/3/4.
Resume: running --run again into the same folder skips every reply that already has a final record in calls.jsonl
(ok, invalid_json, failed or provider_mismatch). A reply recorded as failed is NOT re-sent; there is no retry option.
--- v3 docstring follows ---
run_judge_2026-12-17.py: judge test on the 20 practice replies, 2 FREE OpenRouter candidates.
Based on pilot5_english_free/run_pilot.py (pinned provider, fallbacks off, no seed, spend guard, attempts
written before sending, keys never printed or saved).

Modes (pick one):
  --dry-run            NO model calls. Checks every input hash, builds all 40 messages, saves them, prints ONE
                       complete message, checks that no hidden words are in any message, runs the validator on
                       made-up replies, reads the public endpoints list and the OpenRouter key info
                       (spend + free daily counter; GET only, no prompt sent). Shows that --run is refused.
  --run --i-approve --model <id>   the real test for ONE model (20 calls). Refuses to start without --i-approve,
                       without --model, or with a model id that is not in the config.
  --compare            no calls. Compares the run with the hand marks and lists every disagreement.
  --run-dir <name>     (v3) folder inside judge_2026-12-17/ for --run and --compare, e.g. practice_run_2.
                       Needed for --run and --compare. --run refuses practice_run (kept untouched).
v3: a model entry with "api": "google" is called DIRECTLY through Google AI Studio (generateContent,
GEMINI_API_KEY in a header only): systemInstruction = the instructions, temperature 0, responseMimeType
application/json, maxOutputTokens from the config, no seed. The returned modelVersion must equal the
config's expected_model_version or that model stops. If Google refuses a setting (HTTP 400), the call is
recorded as failed with Google's error text; the request is never changed. Limits: google_limits.
The 24-hour attempt counters also count every attempt in practice_run/attempts.jsonl.

Rules built in:
  * Only model ids ending in ":free". Provider pinned (provider.order=[slug], allow_fallbacks=false,
    require_parameters=true). The serving provider and model must match the pin, or that model stops.
  * temperature 0, response_format json_object, max_tokens from the config. No seed, nothing else set.
  * System message = judge_instructions_v1.txt exactly (hash checked). User message = the 4 flaws as F1-F4 and
    the reply's numbered problem list. No flaw ids, slot names, model names, languages or hand marks.
  * Every output is checked with validate_judge_output.py (ids F1-F4). Invalid JSON is recorded, never retried.
  * Technical failures (HTTP error, timeout, 429, empty reply) are retried ONCE only. After 3 failed calls in a
    row a model stops. Models are never swapped.
  * Spend (/api/v1/key usage) read before, every N calls and after: must be 0 and not rising, or everything
    stops for good (ALARM_STOP.json).
"""
import argparse, csv, datetime as dt, hashlib, importlib.util, json, os, re, sys, threading, time
import urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CFG = json.loads((HERE / "judge_config_2026-12-17_v3.json").read_text(encoding="utf-8"))
OR_BASE = "https://openrouter.ai/api/v1"
GOOGLE_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
RUN_DIR = HERE / "practice_run"          # v3: set from --run-dir in main()
OLD_RUN_DIRS = [HERE / "practice_run", HERE / "practice_run_2", HERE / "practice_run_3", HERE / "practice_run_4"]   # v5: + 2/3/4
JUDGE_MODEL = "z-ai/glm-5.3:free"        # v5: the one judge (decided 2026-12-18)
PILOT_N = 360                            # v5
PRACTICE_MESSAGES = HERE / "dryrun" / "messages.jsonl"
PRACTICE_MESSAGES_SHA = "8d45ec2733dfbd4d217a08e747058332093b8049026f53bde0a1a535e202ec5c"
CHARS_PER_TOKEN = 4.19                   # v5: lowest chars/token seen in practice_run_4 (GLM tokens_in), so estimates run high


def api_of(model):
    return CFG["models"][model].get("api", "openrouter")
DRY_DIR = HERE / "dryrun"
LABELS = ["F1", "F2", "F3", "F4"]
LOCK = threading.Lock()


def say(*a):
    with LOCK:
        print(*a, flush=True)


def now_iso():
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def inp(name):
    return (HERE / CFG["inputs"][name]["path"]).resolve()


# ---------------------------------------------------------------- inputs
def check_inputs():
    bad = []
    for name, d in CFG["inputs"].items():
        h = sha(inp(name).read_bytes())
        say(f"[hash] {name}: {h[:8]}... {'OK' if h == d['sha256'] else 'DIFFERENT (expected ' + d['sha256'][:8] + '...)'}")
        if h != d["sha256"]:
            bad.append(name)
    if bad:
        raise SystemExit(f"STOP: input hash differs: {bad}")


def load_validator():
    spec = importlib.util.spec_from_file_location("validate_judge_output", inp("validator"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.validate


def clash_group(f):
    if f["slot"] != "S4":
        return f["slot"]
    if f["type"].endswith("(close)"):
        return "S4 close"
    if f["type"].endswith("(far)"):
        return "S4 far"
    raise SystemExit(f"STOP: {f['id']} S4 type without (close)/(far)")


def build_jobs():
    """One job per practice reply: code, call_id, doc, flaw ids (F1-F4 order), problems, message text."""
    instructions = inp("instructions").read_text(encoding="utf-8")
    clash = json.loads(inp("clash").read_text(encoding="utf-8"))["clash"]
    key = {f["id"]: f for f in json.loads(inp("answer_key").read_text(encoding="utf-8"))}
    flaws_by_doc = {}
    for ln in inp("judge_inputs").read_text(encoding="utf-8").splitlines():
        r = json.loads(ln); flaws_by_doc.setdefault(r["doc"], []).append(r)
    code_key = {r["reply_code"]: r for r in csv.DictReader(open(inp("code_key"), encoding="utf-8"))}
    replies = {}
    for ln in inp("parsed_replies").read_text(encoding="utf-8").splitlines():
        r = json.loads(ln); replies[r["call_id"]] = r
    hand = list(csv.DictReader(open(inp("hand_levels"), encoding="utf-8")))
    codes = list(dict.fromkeys(r["reply_code"] for r in hand))
    if len(codes) != 20:
        raise SystemExit(f"STOP: {len(codes)} reply codes in hand levels, expected 20")
    jobs = []
    for code in codes:
        k = code_key.get(code)
        if not k or k["set"] != "practice":
            raise SystemExit(f"STOP: {code} not a practice code in the code key")
        rep = replies[k["call_id"]]
        doc = rep["doc"]
        fl = flaws_by_doc[doc]
        hand_ids = [r["flaw_id"] for r in hand if r["reply_code"] == code]
        if [f["flaw_id"] for f in fl] != hand_ids or len(fl) != 4:
            raise SystemExit(f"STOP: {code} flaw ids differ between judge inputs and hand levels")
        for f in fl:   # the APPROVED clash sentence must be the one for the flaw's slot group
            if clash[clash_group(key[f["flaw_id"]])] != f["clash"]:
                raise SystemExit(f"STOP: {f['flaw_id']} clash differs from the APPROVED file")
        if not rep["problems"]:
            problems = "(no problems listed)"
        else:
            problems = "\n".join(f"{i}. {p}" for i, p in enumerate(rep["problems"], 1))
        blocks = [f"{lab}\nCHANGED SENTENCE: {f['changed_sentence']}\nOTHER SENTENCE: {f['other_sentence']}\nCLASH: {f['clash']}"
                  for lab, f in zip(LABELS, fl)]
        user = ("PLANTED FLAWS (use these ids in your JSON: F1, F2, F3, F4)\n\n" + "\n\n".join(blocks)
                + "\n\nREVIEWER'S NUMBERED PROBLEM LIST\n" + problems)
        jobs.append(dict(code=code, call_id=k["call_id"], doc=doc, flaw_ids=[f["flaw_id"] for f in fl],
                         n_problems=rep["n_problems"], system=instructions, user=user))
    return jobs


def build_pilot_jobs():
    """v5: one job per pilot reply (all 360, file order). Same message text as build_jobs (lines copied unchanged).
    code = call_id (kept in the run folder only; never in the message)."""
    instructions = inp("instructions").read_text(encoding="utf-8")
    clash = json.loads(inp("clash").read_text(encoding="utf-8"))["clash"]
    key = {f["id"]: f for f in json.loads(inp("answer_key").read_text(encoding="utf-8"))}
    flaws_by_doc = {}
    for ln in inp("judge_inputs").read_text(encoding="utf-8").splitlines():
        r = json.loads(ln); flaws_by_doc.setdefault(r["doc"], []).append(r)
    reps = [json.loads(ln) for ln in inp("parsed_replies").read_text(encoding="utf-8").splitlines() if ln.strip()]
    if len(reps) != PILOT_N or len({r["call_id"] for r in reps}) != PILOT_N:
        raise SystemExit(f"STOP: expected {PILOT_N} distinct pilot replies, got {len(reps)}")
    jobs = []
    for rep in reps:
        if rep["parse_status"] != "ok" or len(rep["problems"]) != rep["n_problems"]:
            raise SystemExit(f"STOP: {rep['call_id']} parse status / problem count")
        doc = rep["doc"]
        fl = flaws_by_doc[doc]
        if len(fl) != 4:
            raise SystemExit(f"STOP: {doc} does not have 4 flaws")
        for f in fl:   # the APPROVED clash sentence must be the one for the flaw's slot group
            if clash[clash_group(key[f["flaw_id"]])] != f["clash"]:
                raise SystemExit(f"STOP: {f['flaw_id']} clash differs from the APPROVED file")
        if not rep["problems"]:
            problems = "(no problems listed)"
        else:
            problems = "\n".join(f"{i}. {p}" for i, p in enumerate(rep["problems"], 1))
        blocks = [f"{lab}\nCHANGED SENTENCE: {f['changed_sentence']}\nOTHER SENTENCE: {f['other_sentence']}\nCLASH: {f['clash']}"
                  for lab, f in zip(LABELS, fl)]
        user = ("PLANTED FLAWS (use these ids in your JSON: F1, F2, F3, F4)\n\n" + "\n\n".join(blocks)
                + "\n\nREVIEWER'S NUMBERED PROBLEM LIST\n" + problems)
        jobs.append(dict(n=len(jobs) + 1, code=rep["call_id"], call_id=rep["call_id"], doc=doc, flaw_ids=[f["flaw_id"] for f in fl],
                         n_problems=rep["n_problems"], system=instructions, user=user))
    return jobs


def same_as_practice(jobs):
    """v5: the 20 practice messages, rebuilt by build_pilot_jobs, must equal v3's saved dryrun/messages.jsonl."""
    if sha(PRACTICE_MESSAGES.read_bytes()) != PRACTICE_MESSAGES_SHA:
        raise SystemExit("STOP: dryrun/messages.jsonl hash differs from 8d45ec27...")
    code_key = {r["reply_code"]: r["call_id"] for r in csv.DictReader(open(inp("code_key"), encoding="utf-8"))}
    by_id = {j["call_id"]: j for j in jobs}
    saved = [json.loads(x) for x in PRACTICE_MESSAGES.read_text(encoding="utf-8").splitlines() if x.strip()]
    bad = [s["code"] for s in saved
           if by_id[code_key[s["code"]]]["user"] != s["user"] or by_id[code_key[s["code"]]]["system"] != s["system"]]
    return len(saved), bad


def technical(att):
    """v6: True only for HTTP 429, HTTP 5xx, a timeout, or an OpenRouter error body with code 429 / 5xx."""
    k = att.get("kind")
    if k == "http_error":
        st = att.get("http_status")
        return isinstance(st, int) and (st == 429 or 500 <= st <= 599)
    if k == "error":
        return bool(re.search(r"timed? ?out|timeout", att.get("error") or "", re.I))
    if k == "api_error":
        code = ((att.get("body") or {}).get("error") or {}).get("code") if isinstance(att.get("body"), dict) else None
        try:
            code = int(code)
        except (TypeError, ValueError):
            return False
        return code == 429 or 500 <= code <= 599
    return False   # empty reply, other 4xx, connection errors: not re-sent


def retry_eligible(calls_file, model):
    """v6: codes to re-send in the one extra round. Every record of the reply must be 'failed', at least one
    attempt recorded, every attempt technical(), and no retry-round record yet."""
    recs = {}
    if calls_file.is_file():
        for ln in calls_file.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                if r.get("model") == model:
                    recs.setdefault(r["code"], []).append(r)
    out = []
    for code, rs in recs.items():
        atts = [a for r in rs for a in (r.get("failed_attempts") or [])]
        if (all(r.get("status") == "failed" for r in rs) and not any(r.get("round") == "retry1" for r in rs)
                and atts and all(technical(a) for a in atts)):
            out.append(code)
    return set(out), recs


def leak_check(jobs, extra_hard=()):
    """Words that must never be in a message the judge sees. Returns a list of findings."""
    key = json.loads(inp("answer_key").read_text(encoding="utf-8"))
    hard = {f["id"] for f in key} | {"S1", "S2", "S3", "S4"}       # study flaw ids and slot names: whole message
    hard |= set(extra_hard)                                          # v5: reply codes, call_ids, model ids
    soft = {"slot", "Slot", "replica", "Replica", "gemini", "Gemini", "nemotron", "Nemotron", "muse", "Muse", "nvidia", "NVIDIA", "Nvidia",
               "meta/", "Meta:", "google/", "flash-lite", "English", "Spanish", "Arabic", "Telugu", "language",
               "My mark", "mark", "hand"}                             # soft words: checked in the wrapper text
    hard |= {j["code"] for j in jobs} | {j["call_id"] for j in jobs}  # (the sentences + labels + headings)
    found, info = [], []
    hit = lambda w, t: re.search(r"(?<![A-Za-z0-9])" + re.escape(w) + r"(?![A-Za-z0-9])", t)
    for j in jobs:
        wrapper = j["user"].split("REVIEWER'S NUMBERED PROBLEM LIST")[0]
        found += [(j["code"], w) for w in hard if hit(w, j["user"])]
        found += [(j["code"], w) for w in soft if hit(w, wrapper)]
        info += [(j["code"], w) for w in soft if hit(w, j["user"]) and not hit(w, wrapper)]
    return found, info


# ---------------------------------------------------------------- keys and http (keys never printed)
def load_keys(names):
    keys = {k: os.environ.get(k, "") for k in names}
    env = ROOT / ".env"
    if not all(keys.values()) and env.is_file():
        for ln in env.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$", ln)
            if m and m.group(1) in keys and not keys[m.group(1)]:
                keys[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    missing = [k for k, v in keys.items() if not v]
    if missing:
        raise SystemExit(f"missing {missing} (environment or .env)")
    return keys


class Scrub:
    PATS = [re.compile(r"sk-or-[A-Za-z0-9_-]{10,}"), re.compile(r"AIza[0-9A-Za-z_-]{30,}")]

    def __init__(self, secrets):
        self.secrets = [s for s in secrets if s]

    def text(self, s):
        for x in self.secrets:
            s = s.replace(x, "[REMOVED]")
        for p in self.PATS:
            s = p.sub("[REMOVED]", s)
        return s

    def obj(self, o):
        return json.loads(self.text(json.dumps(o, ensure_ascii=False)))


def http(method, url, headers, body=None, timeout=60):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "judge-runner", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def endpoints_ok():
    """Pinned provider must be listed, status 0, priced 0, max output within its limit. Returns {model: reason or None}."""
    out = {}
    for model, m in CFG["models"].items():
        if api_of(model) == "google":   # v3: no OpenRouter list; the returned modelVersion is checked per reply
            out[model] = None; continue
        if not model.endswith(":free"):
            raise SystemExit(f"REFUSED: {model} does not end in ':free'")
        try:
            eps = http("GET", f"{OR_BASE}/models/{model}/endpoints", {})["data"]["endpoints"]
        except Exception as e:  # noqa: BLE001
            out[model] = f"could not read endpoints list: {type(e).__name__}"; continue
        for e in eps:
            say(f"[endpoints] {model}: {e.get('provider_name')} (tag {e.get('tag')}, status {e.get('status')}, "
                f"uptime 30 min {e.get('uptime_last_30m')}, max out {e.get('max_completion_tokens')}, "
                f"price {e.get('pricing', {}).get('prompt')}/{e.get('pricing', {}).get('completion')}, "
                f"temperature {'temperature' in (e.get('supported_parameters') or [])}, "
                f"response_format {'response_format' in (e.get('supported_parameters') or [])})")
        pin = [e for e in eps if (e.get("tag") or "").split("/")[0] == m["provider_slug"]]
        if not pin:
            out[model] = f"pinned provider {m['provider_slug']} not listed"
        elif pin[0].get("status") not in (0, None):
            out[model] = f"pinned provider {m['provider_name']} has status {pin[0].get('status')} (not 0 = not fully up)"
        elif str(pin[0]["pricing"].get("prompt")) != "0" or str(pin[0]["pricing"].get("completion")) != "0":
            out[model] = "pinned provider not priced at 0"
        elif pin[0].get("max_completion_tokens") and m["max_output_tokens"] > pin[0]["max_completion_tokens"]:
            out[model] = f"max_output_tokens above provider limit {pin[0]['max_completion_tokens']}"
        elif not {"temperature", "response_format"} <= set(pin[0].get("supported_parameters") or []):
            out[model] = "pinned provider does not list temperature and response_format"
        else:
            out[model] = None
    return out


class Spend:
    def __init__(self, key, folder):
        self.key, self.file, self.base, self.n = key, folder / "spend_checks.jsonl", None, 0
        self.alarm = threading.Event(); self.lock = threading.Lock()

    def check(self, when):
        try:
            d = http("GET", f"{OR_BASE}/key", {"Authorization": "Bearer " + self.key})["data"]
        except Exception as e:  # noqa: BLE001
            self.stop(f"could not read spend ({when}): {type(e).__name__}"); return None
        keep = {k: d.get(k) for k in ("usage", "usage_daily", "limit", "limit_remaining", "is_free_tier",
                                      "free_model_daily_requests")}
        with open(self.file, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": now_iso(), "when": when, **keep}) + "\n")
        say(f"[spend] {when}: usage {keep['usage']} (daily {keep['usage_daily']}) | free daily requests "
            f"{keep['free_model_daily_requests']}")
        u = keep["usage"]
        if self.base is None:
            self.base = u
        if u is None or u > 0 or u > self.base:
            self.stop(f"OpenRouter spend is {u} ({when}); must be 0 and not rising")
        return keep

    def after_call(self):
        with self.lock:
            self.n += 1; due = self.n % CFG["spend_check_every_n_calls"] == 0
        if due:
            self.check(f"after {self.n} calls")

    def stop(self, reason):
        (self.file.parent / "ALARM_STOP.json").write_text(json.dumps({"at": now_iso(), "reason": reason}), encoding="utf-8")
        self.alarm.set()
        say(f"!!! ALARM - STOPPING FOR GOOD: {reason}")


# ---------------------------------------------------------------- one call
def request_body(model, job):
    m, r = CFG["models"][model], CFG["request"]
    if api_of(model) == "google":
        return {"systemInstruction": {"parts": [{"text": job["system"]}]},
                "contents": [{"role": "user", "parts": [{"text": job["user"]}]}],
                "generationConfig": {"temperature": r["temperature"], "responseMimeType": "application/json",
                                     "maxOutputTokens": m["max_output_tokens"]}}
    return {"model": model,
            "messages": [{"role": "system", "content": job["system"]}, {"role": "user", "content": job["user"]}],
            "temperature": r["temperature"], "response_format": r["response_format"],
            "max_tokens": m["max_output_tokens"],
            "provider": {"order": [m["provider_slug"]], "allow_fallbacks": False,
                         "require_parameters": r["require_parameters"]}}


def reply_text(model, resp):
    """The visible reply text and finish reason (Google: parts marked as thought are skipped)."""
    if api_of(model) == "google":
        c = (resp.get("candidates") or [{}])[0]
        return "".join(p.get("text", "") for p in (c.get("content") or {}).get("parts") or [] if not p.get("thought")), c.get("finishReason")
    ch = (resp.get("choices") or [{}])[0]
    return (ch.get("message") or {}).get("content") or "", ch.get("finish_reason")


def extract(model, resp):
    """Fields saved for an answered call, and whether the serving model/provider matches the config."""
    m = CFG["models"][model]
    reply, finish = reply_text(model, resp)
    if api_of(model) == "google":
        u = resp.get("usageMetadata") or {}
        ok = resp.get("modelVersion") == m["expected_model_version"]
        return dict(reply=reply, provider=m["served_by"], model_returned=resp.get("modelVersion"),
                    pinned_provider=m["served_by"], finish_reason=finish, native_finish_reason=None,
                    tokens_in=u.get("promptTokenCount"), tokens_out=u.get("candidatesTokenCount"),
                    tokens_reasoning=u.get("thoughtsTokenCount"), cost_reported=None), ok, \
            f"returned model version {resp.get('modelVersion')!r}, expected {m['expected_model_version']!r}"
    ch = resp["choices"][0]; u = resp.get("usage") or {}
    ok = ((resp.get("provider") or "").lower() == m["provider_name"].lower()
          and (resp.get("model") or "").split(":")[0] == model.split(":")[0])
    return dict(reply=reply, provider=resp.get("provider"), model_returned=resp.get("model"),
                pinned_provider=m["provider_name"], finish_reason=finish, native_finish_reason=ch.get("native_finish_reason"),
                tokens_in=u.get("prompt_tokens"), tokens_out=u.get("completion_tokens"),
                tokens_reasoning=(u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                cost_reported=u.get("cost")), ok, f"served by {resp.get('provider')!r} / {resp.get('model')!r}, not the pin"


class Runner:
    def __init__(self, keys, scrub, spend, validate):
        self.keys, self.scrub, self.spend, self.validate = keys, scrub, spend, validate
        self.calls = RUN_DIR / "calls.jsonl"; self.attempts = RUN_DIR / "attempts.jsonl"
        self.done = set()
        if self.calls.is_file():
            for ln in self.calls.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                self.done.add((r["model"], r["code"]))   # any final record (ok, invalid, failed) is never re-sent
        prior = []                         # v3: every attempt in this folder AND in practice_run counts
        for f in [self.attempts] + [d / "attempts.jsonl" for d in OLD_RUN_DIRS if d != RUN_DIR]:
            if f.is_file():
                prior += [json.loads(x)["t"] for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.times = {"openrouter": list(prior), "google": list(prior)}
        self.stopped = {}
        self.count = {"ok": 0, "invalid_json": 0, "failed": 0}   # v5: this session only
        self.n_retries = 0
        self.round, self.round_total = None, 0                  # v6: set for --retry-failed

    def progress(self):
        """v5 SEALED progress line: call counts, failures and retries only."""
        c = self.count
        if self.round:                                           # v6: same counts, for the retry round
            say(f"[progress] retry round: done {sum(c.values())}/{self.round_total} (answered {c['ok'] + c['invalid_json']}, "
                f"of which invalid JSON {c['invalid_json']}; failed twice {c['failed']}; retries {self.n_retries})")
            return
        say(f"[progress] final records {len(self.done) + sum(c.values())}/{PILOT_N} (this session: answered "
            f"{c['ok'] + c['invalid_json']}, of which invalid JSON {c['invalid_json']}; failed twice {c['failed']}; "
            f"retries {self.n_retries})")

    def acquire(self, model, code, kind):
        api = api_of(model)
        lim = CFG["google_limits"] if api == "google" else CFG["openrouter_limits"]
        while True:
            if self.spend.alarm.is_set() or model in self.stopped:
                return False
            with LOCK:
                t = time.time()
                self.times[api] = [x for x in self.times[api] if x > t - 86400]
                if sum(1 for x in self.times[api] if x > t - 60) < lim["per_minute"] and len(self.times[api]) < lim["per_day"]:
                    self.times[api].append(t)
                    with open(self.attempts, "a", encoding="utf-8") as fh:
                        fh.write(json.dumps({"t": t, "at": now_iso(), "model": model, "code": code, "kind": kind}) + "\n")
                        fh.flush(); os.fsync(fh.fileno())
                    return True
            time.sleep(2)

    def write(self, rec):
        if self.round:                                   # v6: retry-round records are marked
            rec = {**rec, "round": self.round}
        with LOCK:
            with open(self.calls, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush(); os.fsync(fh.fileno())

    def send(self, model, job):
        body = request_body(model, job)
        try:
            if api_of(model) == "google":
                resp = http("POST", f"{GOOGLE_BASE}/{model}:generateContent", {"x-goog-api-key": self.keys["GEMINI_API_KEY"]},
                            body, CFG["request_timeout_seconds"])
            else:
                resp = http("POST", f"{OR_BASE}/chat/completions", {"Authorization": "Bearer " + self.keys["OPENROUTER_API_KEY"]},
                            body, CFG["request_timeout_seconds"])
        except urllib.error.HTTPError as e:
            txt = self.scrub.text(e.read().decode("utf-8", "replace"))
            ra = e.headers.get("Retry-After") if e.headers else None
            return None, {"kind": "http_error", "http_status": e.code, "retry_after": ra, "body": txt[:4000]}
        except Exception as e:  # noqa: BLE001
            return None, {"kind": "error", "error": self.scrub.text(f"{type(e).__name__}: {e}")[:600]}
        if "error" in resp and not (resp.get("choices") or resp.get("candidates")):
            return None, {"kind": "api_error", "body": self.scrub.obj(resp)}
        content, finish = reply_text(model, resp)
        if not content.strip():
            return None, {"kind": "empty", "finish_reason": finish, "body": self.scrub.obj(resp)}
        return resp, None

    def one(self, model, job, fail_streak):
        tries, failed = 0, []
        max_tries = 1 if self.round else 2               # v7: one attempt per reply in the --retry-failed round
        while tries < max_tries:
            if not self.acquire(model, job["code"], (self.round + " " if self.round else "") + ("first" if tries == 0 else "retry")):
                return fail_streak
            t0 = time.time(); started = now_iso()
            resp, err = self.send(model, job)
            tries += 1
            if err:
                err.update(at=now_iso(), seconds=round(time.time() - t0, 1)); failed.append(err)
                if tries < max_tries:                    # v7: was tries < 2
                    wait = CFG["retry_pause_seconds"]
                    if err.get("http_status") == 429:
                        ra = err.get("retry_after")
                        wait = float(ra) if ra and str(ra).replace(".", "", 1).isdigit() else 60
                    self.n_retries += 1
                    say(f"[failure] reply #{job['n']}/{PILOT_N}: {err['kind']} {err.get('http_status', '')}; retrying ONCE in {wait:.0f}s")   # v5: no code
                    time.sleep(wait)
                continue
            self.spend.after_call()
            info, match_ok, why = extract(model, resp)
            reply = info["reply"]
            errs = self.validate(reply, LABELS, job["n_problems"])
            rec = {"model": model, "code": job["code"], "status": "ok" if not errs else "invalid_json",
                   "validator_errors": errs, "started_at": started, "at": now_iso(),
                   "seconds": round(time.time() - t0, 1), "tries": tries, "failed_attempts": failed,
                   **{k: v for k, v in info.items() if k != "reply"},
                   "system_sha256": sha(job["system"].encode("utf-8")), "user_sha256": sha(job["user"].encode("utf-8")),
                   "request": {k: v for k, v in request_body(model, job).items() if k not in ("messages", "systemInstruction", "contents")},
                   "user_message": job["user"], "reply": reply, "raw_response": self.scrub.obj(resp)}
            if not match_ok:
                rec["status"] = "provider_mismatch"; self.write(rec)
                self.stopped[model] = why
                say(f"*** STOPPING {model}: {self.stopped[model]}")
                return fail_streak
            self.write(rec)
            self.count[rec["status"]] += 1
            self.progress()   # v5 SEALED: counts only, no per-reply result, no validator text
            return 0
        self.write({"model": model, "code": job["code"], "status": "failed", "at": now_iso(), "tries": tries,
                    "failed_attempts": failed, "system_sha256": sha(job["system"].encode("utf-8")),
                    "user_sha256": sha(job["user"].encode("utf-8"))})
        fail_streak += 1
        self.count["failed"] += 1
        say(f"[failure] reply #{job['n']}/{PILOT_N}: FAILED {'(one attempt, retry round)' if self.round else 'twice'} ({fail_streak} in a row)")   # v7
        self.progress()
        if fail_streak >= CFG["stop_model_after_failed_calls_in_a_row"]:
            self.stopped[model] = f"{fail_streak} calls failed in a row"
            say(f"*** STOPPING {model}: {self.stopped[model]}")
        return fail_streak

    def run_model(self, model, jobs, resend=False):
        streak = 0
        for job in jobs:
            if self.spend.alarm.is_set() or model in self.stopped:
                return
            if not resend and (model, job["code"]) in self.done:   # v6: resend=True only for the retry round
                continue
            streak = self.one(model, job, streak)


# ---------------------------------------------------------------- compare with hand marks
def kappa(pairs):
    n = len(pairs); a = sum(1 for x, y in pairs if x == y) / n
    px = sum(x for x, _ in pairs) / n; py = sum(y for _, y in pairs) / n
    pe = px * py + (1 - px) * (1 - py)
    return (a - pe) / (1 - pe) if pe < 1 else float("nan")


def compare():
    hand = list(csv.DictReader(open(inp("hand_levels"), encoding="utf-8")))
    recs = [json.loads(x) for x in (RUN_DIR / "calls.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    jobs = {j["code"]: j for j in build_jobs()}
    reps = {r["call_id"]: r for r in map(json.loads, inp("parsed_replies").read_text(encoding="utf-8").splitlines())}
    out_rows, dis = [], []
    for model in CFG["models"]:
        mine = {r["code"]: r for r in recs if r["model"] == model}
        st = {s: sum(1 for r in mine.values() if r["status"] == s) for s in ("ok", "invalid_json", "failed", "provider_mismatch")}
        say(f"\n=== {model} === calls {len(mine)}/20 | {st}")
        pairs = {l: [] for l in ("L1", "L2", "L3")}
        for h in hand:
            r = mine.get(h["reply_code"])
            if not r or r["status"] != "ok":
                continue
            lab = LABELS[jobs[h["reply_code"]]["flaw_ids"].index(h["flaw_id"])]
            j = {it["id"]: it for it in json.loads(r["reply"])["flaws"]}[lab]
            jl = 3 if j["L3"] else 2 if j["L2"] else 1 if j["L1"] else 0
            for l in pairs:
                pairs[l].append((h[l] == "TRUE", bool(j[l])))
            out_rows.append([model, h["reply_code"], h["doc"], h["flaw_id"], lab, h["mark"], jl, j["L1"], j["L2"], j["L3"], j["problem_no"]])
            if int(h["mark"]) != jl:
                probs = reps[jobs[h["reply_code"]]["call_id"]]["problems"]
                ptext = probs[j["problem_no"] - 1] if 1 <= j["problem_no"] <= len(probs) else "(none)"
                dis.append([model, h["reply_code"], lab, h["flaw_id"], h["mark"], jl, j["problem_no"], ptext])
        for l, p in pairs.items():
            if not p:
                continue
            n = len(p); agree = sum(x == y for x, y in p)
            a = sum(x and y for x, y in p); b = sum(x and not y for x, y in p); c = sum(y and not x for x, y in p)
            say(f"  {l}: n {n} | agreement {agree}/{n} = {100 * agree / n:.1f}% | both TRUE {a}, hand only {b}, judge only {c} "
                f"| TRUE agreement 2a/(2a+b+c) = {(2 * a / (2 * a + b + c)) if (a + b + c) else float('nan'):.3f}"
                + (f" | Cohen's kappa {kappa(p):.3f}" if l == "L2" else ""))
    with open(HERE / "practice_compare_2026-12-17.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["model", "reply_code", "doc", "flaw_id", "label", "hand_mark", "judge_level", "judge_L1", "judge_L2", "judge_L3", "problem_no"])
        w.writerows(out_rows)
    with open(HERE / "practice_disagreements_2026-12-17.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["judge_model", "reply_code", "flaw_label", "flaw_id", "my_level", "judge_level", "judge_problem_no", "judge_problem_text"])
        w.writerows(dis)
    say(f"\nDisagreements (hand mark != judge level): {len(dis)}")
    for d in dis:
        say("  " + " | ".join(map(str, d)))


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true"); g.add_argument("--run", action="store_true")
    g.add_argument("--compare", action="store_true")
    ap.add_argument("--i-approve", action="store_true")
    ap.add_argument("--model", default=None, help="--run: must be z-ai/glm-5.3:free (v5)")
    ap.add_argument("--run-dir", default=None, help="judge_pilot_run<N>, inside judge_2026-12-17/ (v5)")
    ap.add_argument("--retry-failed", action="store_true", help="v6: with --run --i-approve, one extra round for technical failures")
    a = ap.parse_args()
    if a.retry_failed and not a.run:
        raise SystemExit("REFUSED: --retry-failed needs --run --i-approve")
    if a.compare:   # v5: sealed; the pilot set has no hand marks
        raise SystemExit("REFUSED: --compare is not available in v5 (main run results stay sealed)")
    if a.run and not a.i_approve:
        raise SystemExit("REFUSED: --run needs --i-approve")
    if a.run and a.model != JUDGE_MODEL:
        raise SystemExit(f"REFUSED: v5 --run needs --model {JUDGE_MODEL} (the one judge)")
    if JUDGE_MODEL not in CFG["models"]:
        raise SystemExit(f"STOP: {JUDGE_MODEL} not in judge_config_2026-12-17_v3.json")
    global RUN_DIR
    if not a.run_dir or not re.fullmatch(r"judge_pilot_run[0-9]+", a.run_dir):
        raise SystemExit("REFUSED: v5 needs --run-dir judge_pilot_run<N>")
    RUN_DIR = HERE / a.run_dir
    dry_dir = RUN_DIR / "dryrun"
    for f in (RUN_DIR, dry_dir):
        if (f / "ALARM_STOP.json").is_file():
            raise SystemExit(f"REFUSED: {f.name}/ALARM_STOP.json exists. Look into it first.")

    check_inputs()
    validate = load_validator()
    jobs = build_pilot_jobs()
    n_same, bad = same_as_practice(jobs)
    say(f"[builder] {len(jobs)} messages built | the {n_same} practice messages rebuilt by v5 equal v3's dryrun/messages.jsonl "
        f"(8d45ec27...): {'YES' if not bad else 'NO ' + str(bad)}")
    if bad:
        raise SystemExit("STOP: v5 builds a different message than v3")
    codes = [r["reply_code"] for r in csv.DictReader(open(inp("code_key"), encoding="utf-8"))]
    model_ids = sorted({json.loads(x)["model"] for x in inp("parsed_replies").read_text(encoding="utf-8").splitlines() if x.strip()})
    leaks, info = leak_check(jobs, extra_hard=codes + model_ids)
    say(f"[messages] {len(jobs)} replies x 1 judge ({JUDGE_MODEL}) = {len(jobs)} calls | system message sha256 "
        f"{sha(jobs[0]['system'].encode('utf-8'))[:8]}... (= judge_instructions_v1.txt) | all system messages identical: "
        f"{len({j['system'] for j in jobs}) == 1}")
    say(f"[leak check] {len(jobs)} messages | hard words checked in the whole message: {len(codes)} reply codes, {len(jobs)} call_ids, "
        f"{len(model_ids)} model ids, all study flaw ids, S1-S4 | soft words (model, language, slot, replica, mark, hand) in the wrapper")
    say(f"[leak check] hidden words found in any message: {leaks if leaks else 'none'}")
    soft_counts = {}
    for _, w in info:
        soft_counts[w] = soft_counts.get(w, 0) + 1
    say(f"[leak check] soft words that occur only inside reviewers' own problem text (allowed, unchanged), messages per word: "
        f"{soft_counts if soft_counts else 'none'}")
    if leaks:
        raise SystemExit("STOP: a message contains a hidden word")
    lines = [json.dumps({"call_id": j["call_id"], "system": j["system"], "user": j["user"],
                         "user_sha256": sha(j["user"].encode("utf-8"))}, ensure_ascii=False) + "\n" for j in jobs]

    if a.dry_run:
        dry_dir.mkdir(parents=True, exist_ok=True)
        with open(dry_dir / "messages.jsonl", "x", encoding="utf-8", newline="\n") as fh:
            fh.writelines(lines)
        say(f"[saved] {a.run_dir}/dryrun/messages.jsonl sha256 {sha((dry_dir / 'messages.jsonl').read_bytes())}")
        longest = max(jobs, key=lambda j: (j["n_problems"], len(j["user"])))
        longest_chars = max(jobs, key=lambda j: len(j["user"]))
        est = lambda j: round((len(j["system"]) + len(j["user"])) / CHARS_PER_TOKEN)
        (dry_dir / f"longest_message_{longest['n']:03d}.txt").write_text(
            "=== SYSTEM ===\n" + longest["system"] + "\n=== USER ===\n" + longest["user"] + "\n", encoding="utf-8", newline="\n")
        say(f"\n========== LONGEST MESSAGE: reply #{longest['n']}, {longest['n_problems']} problems, "
            f"{len(longest['system']) + len(longest['user'])} characters, about {est(longest)} input tokens ==========\n"
            f"--- system ---\n{longest['system']}\n--- user ---\n{longest['user']}\n========== END ==========\n")
        if longest_chars is not longest:
            say(f"[size] longest by characters is reply #{longest_chars['n']} ({longest_chars['n_problems']} problems, "
                f"{len(longest_chars['system']) + len(longest_chars['user'])} characters, about {est(longest_chars)} input tokens)")
        say(f"[size] input tokens (estimate, chars/{CHARS_PER_TOKEN}): min {min(map(est, jobs))}, median "
            f"{sorted(map(est, jobs))[len(jobs) // 2]}, max {max(map(est, jobs))} | total about {sum(map(est, jobs))}")
        say("[request settings, same for every call]")
        say("  " + json.dumps({k: v for k, v in request_body(JUDGE_MODEL, longest).items() if k != "messages"}))
        ok_reply = json.dumps({"flaws": [{"id": l, "L1": True, "L2": True, "L3": False, "problem_no": 1} for l in LABELS]})
        say(f"[validator] made-up valid reply -> {validate(ok_reply, LABELS, longest['n_problems']) or 'VALID'}")
        say(f"[validator] made-up bad reply   -> {'INVALID (as expected)' if validate('```json' + ok_reply + '```', LABELS, longest['n_problems']) else 'VALID (WRONG)'}")
        prior = []
        for f in [RUN_DIR / "attempts.jsonl"] + [d / "attempts.jsonl" for d in OLD_RUN_DIRS]:
            if f.is_file():
                prior += [json.loads(x)["t"] for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        say(f"[limits] script's own 24 h attempt counter now: {sum(1 for t in prior if t > time.time() - 86400)} of "
            f"{CFG['openrouter_limits']['per_day']} | per minute {CFG['openrouter_limits']['per_minute']}")
        CFG["models"] = {JUDGE_MODEL: CFG["models"][JUDGE_MODEL]}   # v5: endpoints read for the judge only
        res = endpoints_ok()
        why = res[JUDGE_MODEL]
        say(f"[endpoints] {JUDGE_MODEL}: {'READY (pinned Decart, status 0, free)' if why is None else 'WOULD NOT START: ' + why}")
        key = load_keys(["OPENROUTER_API_KEY"])["OPENROUTER_API_KEY"]
        Spend(key, dry_dir).check("dry run (no model calls)")
        return

    # --run --i-approve --model z-ai/glm-5.3:free
    saved = dry_dir / "messages.jsonl"
    if not saved.is_file() or saved.read_text(encoding="utf-8") != "".join(lines):
        raise SystemExit(f"REFUSED: {a.run_dir}/dryrun/messages.jsonl missing or different from the messages built now")
    CFG["models"] = {JUDGE_MODEL: CFG["models"][JUDGE_MODEL]}
    RUN_DIR.mkdir(exist_ok=True)
    keys = load_keys(["OPENROUTER_API_KEY"])
    scrub = Scrub(list(keys.values()))
    spend = Spend(keys["OPENROUTER_API_KEY"], RUN_DIR)
    res = endpoints_ok()
    spend.check("before")
    if spend.alarm.is_set():
        sys.exit(2)
    r = Runner(keys, scrub, spend, validate)
    if a.retry_failed:                                   # v6: the one extra round
        elig, recs = retry_eligible(r.calls, JUDGE_MODEL)
        failed_all = sum(1 for rs in recs.values() if all(x.get("status") == "failed" for x in rs))
        retried = sum(1 for rs in recs.values() if any(x.get("round") == "retry1" for x in rs))
        r.round, r.round_total = "retry1", len(elig)
        say(f"[retry round] failed replies {failed_all} | already in the retry round {retried} | eligible now "
            f"(every attempt 429 / 5xx / timeout) {len(elig)} | not yet sent in the main round "
            f"{sum(1 for j in jobs if (JUDGE_MODEL, j['code']) not in r.done)} (not touched here)")
        if res[JUDGE_MODEL]:
            r.stopped[JUDGE_MODEL] = res[JUDGE_MODEL]; say(f"*** {JUDGE_MODEL} NOT STARTED: {res[JUDGE_MODEL]}")
        elif elig:
            t = threading.Thread(target=r.run_model, args=(JUDGE_MODEL, [j for j in jobs if j["code"] in elig], True), daemon=True)
            t.start()
            while t.is_alive():
                t.join(1)
        if not spend.alarm.is_set():
            spend.check("after")
        say(f"\n=== summary (retry round) === stopped: {r.stopped or 'none'} | sent {sum(r.count.values())} of {len(elig)}: answered "
            f"{r.count['ok'] + r.count['invalid_json']} (invalid JSON {r.count['invalid_json']}), failed twice {r.count['failed']}, "
            f"retries {r.n_retries} | results are in {a.run_dir}/calls.jsonl only (sealed)")
        return
    say(f"[resume] final records already in {a.run_dir}/calls.jsonl: {len(r.done)} (never re-sent) | to send: "
        f"{sum(1 for j in jobs if (JUDGE_MODEL, j['code']) not in r.done)}")
    if res[JUDGE_MODEL]:
        r.stopped[JUDGE_MODEL] = res[JUDGE_MODEL]; say(f"*** {JUDGE_MODEL} NOT STARTED: {res[JUDGE_MODEL]}")
    else:
        t = threading.Thread(target=r.run_model, args=(JUDGE_MODEL, jobs), daemon=True)
        t.start()
        while t.is_alive():
            t.join(1)
    if not spend.alarm.is_set():
        spend.check("after")
    say(f"\n=== summary === stopped: {r.stopped or 'none'} | this session: answered {r.count['ok'] + r.count['invalid_json']} "
        f"(invalid JSON {r.count['invalid_json']}), failed twice {r.count['failed']}, retries {r.n_retries} | "
        f"results are in {a.run_dir}/calls.jsonl only (sealed)")


if __name__ == "__main__":
    main()
