"""run_pilot.py: Pilot 5 runner. English, 24 documents x 3 FREE models x 5 replies = 360 calls.

Modes (pick one):
  --check              no model calls. Checks the answer-key hash, builds all 24 prompts, checks the
                       model ids (OpenRouter ids must end in ":free"), reads OpenRouter spend (/api/v1/key),
                       looks up the pinned OpenRouter providers, and says whether rate_limits.json is filled in.
  --test               one real call per model, on DOC-01 only. Log: test/calls.jsonl.
  --dry-run            no network, no keys: a fake client. Log: dryrun/calls.jsonl. Proves resume works.
  --run --i-approve    the full pilot. Log: calls.jsonl. Refuses to start without --i-approve.
  --status [--dry-run|--test]   count done / failed / left in a log and check for repeated calls.
Extra: --retry-failed  also try again calls that were marked failed (by default they are skipped).

Safety rules built in:
  * Keys come from the environment or ../.env, are held in memory only and sent only in request headers.
    They are never printed, logged or saved; any key text in a response or error is replaced by [REMOVED].
  * OpenRouter: any model id not ending in ":free" is refused. Spend (/api/v1/key "usage") is read before
    the run, every N OpenRouter calls, and at the end; if it is above 0 or has gone up, everything stops for
    good (ALARM_STOP.json is written and the runner refuses to start while it exists).
  * Answer key: its SHA-256 is checked at start and before every call; if it differs, stop for good.
  * Provider pinning: OpenRouter calls send provider.order=[pinned] with allow_fallbacks=false. Each reply's
    serving provider must match the pinned one (for Google: the returned model version must match), or that
    model's queue stops. If the pinned provider is missing from the endpoints list, that model does not start.
  * Rate limits: OpenRouter, shared by both models: per minute and per rolling 24 hours. Gemini: from
    rate_limits.json. EVERY attempt counts (failed and 429 included); attempts are written to attempts.jsonl
    before they are sent, so a crash cannot under-count.
  * 429 / quota: wait (Retry-After if given, else 30 s, 60 s, 120 s ... up to 15 min). Never switches model
    or provider. After too many waits on one call, that model's queue stops (the call stays "left").
  * Other failures: retry once after a pause, then mark the call failed and move on. If a model fails
    several calls in a row, its queue stops (provider probably down).
  * Failures keep evidence: whenever an attempt fails (error, 429, provider down) or returns an empty reply,
    the raw API response or error body (key removed) is kept in that call's log line under "failed_attempts",
    with the length of any reasoning/thinking text the API returned in a separate field and a flag saying
    whether the reply was empty while reasoning was not. A call whose last try was empty gets status "empty"
    (not "ok", not done); it is treated like "failed" (skipped on restart unless --retry-failed).
  * Resume: a call is done only when a line with status "ok" and the reply text has been written and
    flushed to disk. On restart, done calls are never sent again.
  * Calls at once: each OpenRouter model runs 1 to 3 calls at the same time (run_config.json
    "openrouter_calls_at_once"; anything else is refused). Gemini runs one at a time. The workers of a model take
    calls from one shared queue, so no call is taken twice. All limits above still apply to every attempt,
    whatever worker sends it. A 429 on one worker pauses all workers of that model for the same wait.
    The "failed in a row" count is shared by a model's workers (in the order calls finish). When a model is
    stopped, no new call starts; calls already in flight finish and are saved as usual.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import queue
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CFG = json.loads((HERE / "run_config.json").read_text(encoding="utf-8"))
OR_BASE = "https://openrouter.ai/api/v1"
GOOGLE_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
PRINT_LOCK = threading.Lock()


def say(*a):
    with PRINT_LOCK:
        print(*a, flush=True)


def now_iso():
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    return sha256_bytes(Path(p).read_bytes())


def cfg_path(rel):
    return (HERE / rel).resolve()


# ---------------------------------------------------------------- keys (never printed)
def load_keys():
    keys = {k: os.environ.get(k, "") for k in ("OPENROUTER_API_KEY", "GEMINI_API_KEY")}
    env = ROOT / ".env"
    if env.is_file():
        for ln in env.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$", ln)
            if m and m.group(1) in keys and not keys[m.group(1)]:
                keys[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return keys


class Scrubber:
    """Removes key text from anything before it is printed or saved."""
    PATTERNS = [re.compile(r"sk-or-[A-Za-z0-9_-]{10,}"), re.compile(r"AIza[0-9A-Za-z_-]{30,}")]

    def __init__(self, secrets):
        self.secrets = [s for s in secrets if s]

    def text(self, s):
        for x in self.secrets:
            s = s.replace(x, "[REMOVED]")
        for p in self.PATTERNS:
            s = p.sub("[REMOVED]", s)
        return s

    def obj(self, o):
        return json.loads(self.text(json.dumps(o, ensure_ascii=False)))


# ---------------------------------------------------------------- prompts and hashes
def load_build_prompt():
    sys.dont_write_bytecode = True          # do not write __pycache__ into study_config/
    sys.path.insert(0, str(cfg_path(CFG["build_prompt_dir"])))
    import build_prompt  # noqa: E402  (read only)
    return build_prompt.build_prompt


def key_hash_ok():
    h = sha256_file(cfg_path(CFG["answer_key_file"]))
    return h == CFG["answer_key_sha256"], h


# ---------------------------------------------------------------- stop flags and alarms
class Stops:
    def __init__(self, folder):
        self.folder = folder
        self.all = threading.Event()
        self.models = {}            # model -> reason
        self.lock = threading.Lock()

    def alarm(self, reason):
        """Stop for good: spend or key-hash alarm."""
        rec = {"at": now_iso(), "reason": reason}
        (self.folder / "ALARM_STOP.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
        self.all.set()
        say(f"\n!!! ALARM - STOPPING FOR GOOD: {reason}\n!!! Wrote {self.folder.name}/ALARM_STOP.json. "
            f"The runner will not start again while that file exists.")

    def stop_model(self, model, reason):
        with self.lock:
            if model not in self.models:
                self.models[model] = reason
                say(f"\n*** STOPPING QUEUE for {model}: {reason}\n")

    def stopped(self, model):
        return self.all.is_set() or model in self.models


# ---------------------------------------------------------------- rate limiter (counts every attempt)
class Limiter:
    def __init__(self, name, models, per_min, per_day, attempts_file, sleeper, stops):
        self.name, self.models = name, set(models)
        self.per_min, self.per_day = per_min, per_day
        self.file, self.sleep, self.stops = attempts_file, sleeper, stops
        self.lock = threading.Lock()
        self.times = []
        cutoff = time.time() - 86400
        if attempts_file.is_file():   # attempts from earlier runs in the last 24 h count too
            for ln in attempts_file.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                if r.get("model") in self.models and r.get("t", 0) > cutoff:
                    self.times.append(r["t"])
        self.times.sort()

    def counts(self):
        t = time.time()
        return sum(1 for x in self.times if x > t - 60), sum(1 for x in self.times if x > t - 86400)

    def acquire(self, model, key, kind):
        """Block until an attempt is allowed, then record it (to disk first). Returns False if stopped."""
        while True:
            if self.stops.stopped(model):
                return False
            with self.lock:
                t = time.time()
                self.times = [x for x in self.times if x > t - 86400]
                last_min = [x for x in self.times if x > t - 60]
                if len(last_min) < self.per_min and len(self.times) < self.per_day:
                    self.times.append(t)
                    with open(self.file, "a", encoding="utf-8") as fh:
                        fh.write(json.dumps({"t": t, "at": now_iso(), "limiter": self.name, "model": model,
                                             "key": key, "kind": kind}) + "\n")
                        fh.flush(); os.fsync(fh.fileno())
                    return True
                if len(self.times) >= self.per_day:
                    wait = self.times[0] + 86400 - t + 1
                    reason = f"daily limit {self.per_day} reached"
                else:
                    wait = last_min[0] + 60 - t + 0.1
                    reason = None
            if reason:
                say(f"[{self.name}] {reason}; waiting {wait/60:.0f} min")
            self.sleep(min(max(wait, 0.05), 30))


# ---------------------------------------------------------------- errors
class CallFailed(Exception):
    """A failed attempt that keeps whatever came back: the raw response (dict) or error body (text)."""
    status = "failed"

    def __init__(self, msg, raw=None, reasoning=None):
        super().__init__(msg); self.raw, self.reasoning = raw, reasoning or {}


class EmptyReply(CallFailed):
    status = "empty"


class RateLimited(CallFailed):
    def __init__(self, msg, retry_after=None, raw=None):
        super().__init__(msg, raw); self.retry_after = retry_after


class ProviderDown(CallFailed):
    pass


def _body(text):
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        return text


# ---------------------------------------------------------------- real clients
def http(method, url, headers, body=None, timeout=60):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "pilot-runner", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def classify_http_error(e, scrub):
    full = scrub.text(e.read().decode("utf-8", "replace"))
    raw = {"http_status": e.code, "body": _body(full)}          # the whole error body is kept
    body = full[:1500]
    ra = e.headers.get("Retry-After") if e.headers else None
    low = body.lower()
    if e.code == 429 or "resource_exhausted" in low or "quota" in low or "rate limit" in low:
        raise RateLimited(f"HTTP {e.code}: {body}", float(ra) if ra and ra.replace('.', '', 1).isdigit() else None, raw=raw)
    if e.code == 404 or "no endpoints found" in low or "no allowed providers" in low:
        raise ProviderDown(f"HTTP {e.code}: {body}", raw=raw)
    raise CallFailed(f"HTTP {e.code}: {body}", raw=raw)


class RealClient:
    def __init__(self, keys, scrub):
        self.keys, self.scrub = keys, scrub
        self.timeout = CFG["request_timeout_seconds"]

    def send(self, model, prompt):
        m = CFG["models"][model]
        try:
            if m["api"] == "google":
                return http("POST", f"{GOOGLE_BASE}/{model}:generateContent",
                            {"x-goog-api-key": self.keys["GEMINI_API_KEY"]},
                            {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                             "generationConfig": {"maxOutputTokens": m["max_output_tokens"]}}, self.timeout)
            if not model.endswith(":free"):
                raise SystemExit(f"REFUSED: {model} does not end in ':free'")
            resp = http("POST", f"{OR_BASE}/chat/completions",
                        {"Authorization": "Bearer " + self.keys["OPENROUTER_API_KEY"]},
                        {"model": model, "messages": [{"role": "user", "content": prompt}],
                         "max_tokens": m["max_output_tokens"],
                         "provider": {"order": [m["provider_slug"]], "allow_fallbacks": False}}, self.timeout)
        except urllib.error.HTTPError as e:
            classify_http_error(e, self.scrub)
        if "error" in resp and not resp.get("choices"):
            err = resp["error"]; txt = self.scrub.text(json.dumps(err))[:1500]
            code = err.get("code") if isinstance(err, dict) else None
            if code == 429 or "rate limit" in txt.lower() or "quota" in txt.lower():
                raise RateLimited("API error: " + txt, raw=resp)
            if code == 404 or "no endpoints" in txt.lower():
                raise ProviderDown("API error: " + txt, raw=resp)
            raise CallFailed("API error: " + txt, raw=resp)
        return resp

    def key_info(self):
        return http("GET", f"{OR_BASE}/key", {"Authorization": "Bearer " + self.keys["OPENROUTER_API_KEY"]})["data"]

    @staticmethod
    def endpoints(model):
        return http("GET", f"{OR_BASE}/models/{model}/endpoints", {})["data"]["endpoints"]


# ---------------------------------------------------------------- fake client (dry run)
class FakeClient:
    """No network. Sleeps a little and returns a reply in the study format. Some calls get a fake 429 or a
    one-off error so the wait and retry paths run too. Behaviour depends only on (key, attempt), so a
    restart sees the same thing."""
    def __init__(self):
        self.tries = {}
        self.lock = threading.Lock()

    def send(self, model, prompt, key=None):
        with self.lock:
            n = self.tries[key] = self.tries.get(key, 0) + 1
        rnd = random.Random(f"{key}|{n}")
        time.sleep(rnd.uniform(0.02, 0.12))
        if n == 1 and rnd.random() < 0.05:
            raise RateLimited("fake 429", retry_after=1)
        if n == 1 and rnd.random() < 0.04:
            raise RuntimeError("fake one-off error")
        empty = n == 1 and rnd.random() < 0.04          # fake empty reply with reasoning (first try only)
        s = [rnd.randint(2, 4) for _ in range(5)]
        reply = (f"Score: {sum(s)}/20\nCompany and products: {s[0]}/4\nTarget market and customers: {s[1]}/4\n"
                 f"Competition: {s[2]}/4\nStrategy and growth plans: {s[3]}/4\nFinancial summary: {s[4]}/4\n"
                 f"Problems:\n1. \"Fake sentence.\" - fake problem ({key})")
        m = CFG["models"][model]
        if m["api"] == "google":
            parts = [{"text": "fake thinking text", "thought": True}] + ([] if empty else [{"text": reply}])
            return {"candidates": [{"content": {"parts": parts}, "finishReason": "STOP"}],
                    "usageMetadata": {"promptTokenCount": len(prompt) // 4, "candidatesTokenCount": 60,
                                      "thoughtsTokenCount": 500}, "modelVersion": m["expected_model_version"]}
        return {"model": model, "provider": m["provider_name"],
                "choices": [{"finish_reason": "stop", "native_finish_reason": "stop",
                             "message": {"content": "" if empty else reply, "reasoning": "fake thinking text"}}],
                "usage": {"prompt_tokens": len(prompt) // 4, "completion_tokens": 560, "cost": 0,
                          "completion_tokens_details": {"reasoning_tokens": 500}}}

    def key_info(self):
        return {"usage": 0, "_fake": True}


# ---------------------------------------------------------------- reading a response
def reasoning_info(model, resp):
    """Length of reasoning/thinking text the API returned in a separate field (0 if none was returned)."""
    if CFG["models"][model]["api"] == "google":
        parts = ((resp.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
        th = [p.get("text", "") for p in parts if p.get("thought")]
        return {"reasoning_field_present": bool(th), "reasoning_chars": sum(map(len, th)), "reasoning_encrypted_parts": 0}
    msg = ((resp.get("choices") or [{}])[0].get("message") or {})
    texts = [msg["reasoning"]] if isinstance(msg.get("reasoning"), str) and msg["reasoning"] else []
    enc = 0
    for d in msg.get("reasoning_details") or []:
        if d.get("type") == "reasoning.encrypted":
            enc += 1
        elif isinstance(d.get("text") or d.get("summary"), str) and not texts:
            texts.append(d.get("text") or d.get("summary"))   # used only if "reasoning" itself was empty
    return {"reasoning_field_present": "reasoning" in msg or "reasoning_details" in msg,
            "reasoning_chars": sum(map(len, texts)), "reasoning_encrypted_parts": enc}


def extract(model, resp):
    """Return dict with reply text, version, provider, tokens, finish reason. Raises if there is no reply
    (EmptyReply, carrying the raw response and the reasoning info)."""
    m = CFG["models"][model]
    if m["api"] == "google":
        cands = resp.get("candidates") or []
        if not cands:
            raise RuntimeError("no candidates in response: " + json.dumps(resp.get("promptFeedback"))[:500])
        c = cands[0]
        reply = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []) if not p.get("thought"))
        u = resp.get("usageMetadata", {})
        out = dict(reply=reply, model_returned=resp.get("modelVersion"), provider=m["served_by"],
                   tokens_in=u.get("promptTokenCount"), tokens_out_visible=u.get("candidatesTokenCount"),
                   tokens_thinking=u.get("thoughtsTokenCount"), tokens_total=u.get("totalTokenCount"),
                   tokens_out_note="Google: tokens_out_visible excludes thinking",
                   finish_reason=c.get("finishReason"), native_finish_reason=None)
        out["finish_ok"] = out["finish_reason"] == "STOP"
    else:
        ch = (resp.get("choices") or [{}])[0]
        reply = (ch.get("message") or {}).get("content") or ""
        u = resp.get("usage", {})
        comp = u.get("completion_tokens")
        think = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
        out = dict(reply=reply, model_returned=resp.get("model"), provider=resp.get("provider"),
                   tokens_in=u.get("prompt_tokens"), tokens_out=comp, tokens_thinking=think,
                   tokens_out_visible=(comp - think) if comp is not None and think is not None else None,
                   tokens_total=u.get("total_tokens"), cost_reported=u.get("cost"),
                   tokens_out_note="OpenRouter: tokens_out includes thinking",
                   finish_reason=ch.get("finish_reason"), native_finish_reason=ch.get("native_finish_reason"))
        out["finish_ok"] = out["finish_reason"] == "stop"
    out.update(reasoning_info(model, resp))
    if not reply.strip():
        r = {k: out[k] for k in ("reasoning_field_present", "reasoning_chars", "reasoning_encrypted_parts", "tokens_thinking")}
        r["empty_reply_but_reasoning"] = bool(out["reasoning_chars"] or out["reasoning_encrypted_parts"] or (out["tokens_thinking"] or 0))
        raise EmptyReply(f"empty reply (finish reason {out['finish_reason']}; reasoning chars {out['reasoning_chars']}, "
                         f"thinking tokens {out['tokens_thinking']})", raw=resp, reasoning=r)
    out["empty_reply_but_reasoning"] = False
    return out


def serving_matches(model, info):
    m = CFG["models"][model]
    if m["api"] == "google":
        ok = info["model_returned"] == m["expected_model_version"]
        return ok, f"returned model version {info['model_returned']!r}, expected {m['expected_model_version']!r}"
    ok_p = (info["provider"] or "").lower() == m["provider_name"].lower()
    ok_m = (info["model_returned"] or "").split(":")[0] == model.split(":")[0]
    return ok_p and ok_m, (f"served by {info['provider']!r} (pinned {m['provider_name']!r}), "
                           f"model returned {info['model_returned']!r}")


# ---------------------------------------------------------------- the log
class Log:
    def __init__(self, path):
        self.path, self.lock = path, threading.Lock()
        self.ok, self.failed, self.bad_lines = set(), set(), 0
        if path.is_file():
            for ln in path.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(ln)
                except json.JSONDecodeError:
                    self.bad_lines += 1       # e.g. a line cut off by a crash: it does not count as done
                    continue
                if r.get("status") == "ok":
                    self.ok.add(r["key"])
                elif r.get("status") in ("failed", "empty"):
                    self.failed.add(r["key"])

    def write(self, rec):
        with self.lock:
            if rec["status"] == "ok" and rec["key"] in self.ok:
                say(f"!! {rec['key']} already done; NOT writing a second copy")
                return
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush(); os.fsync(fh.fileno())
            if rec["status"] == "ok":
                self.ok.add(rec["key"]); self.failed.discard(rec["key"])
            elif rec["status"] in ("failed", "empty"):
                self.failed.add(rec["key"])


# ---------------------------------------------------------------- spend guard
class Spend:
    def __init__(self, client, folder, stops):
        self.client, self.file, self.stops = client, folder / "spend_checks.jsonl", stops
        self.baseline = None
        self.lock = threading.Lock()
        self.n_calls = 0

    def check(self, when):
        try:
            d = self.client.key_info()
        except Exception as e:  # noqa: BLE001
            self.stops.alarm(f"could not read OpenRouter spend ({when}): {type(e).__name__}")
            return None
        keep = {k: d.get(k) for k in ("usage", "usage_daily", "usage_weekly", "usage_monthly", "limit",
                                      "limit_remaining", "is_free_tier", "_fake")}
        with open(self.file, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": now_iso(), "when": when, **keep}) + "\n")
        u = d.get("usage")
        say(f"[spend] {when}: usage = {u} (daily {d.get('usage_daily')}, limit {d.get('limit')}, "
            f"remaining {d.get('limit_remaining')})")
        if self.baseline is None:
            self.baseline = u
        if u is None or u > 0 or u > self.baseline:
            self.stops.alarm(f"OpenRouter spend is {u} ({when}); must be 0 and not rising")
        return u

    def after_call(self):
        with self.lock:
            self.n_calls += 1
            due = self.n_calls % CFG["spend_check_every_n_openrouter_calls"] == 0
        if due:
            self.check(f"after {self.n_calls} OpenRouter calls")


# ---------------------------------------------------------------- one call
class Runner:
    def __init__(self, mode, folder, client, scrub, limiters, spend, stops, build_prompt, run_info,
                 retry_failed=False, time_scale=1.0):
        self.mode, self.folder, self.client, self.scrub = mode, folder, client, scrub
        self.limiters, self.spend, self.stops = limiters, spend, stops
        self.build_prompt, self.run_info = build_prompt, run_info
        self.retry_failed, self.scale = retry_failed, time_scale
        self.log = Log(folder / "calls.jsonl")
        self.fail_streak = {}
        self.odd_finishes = []
        self.total = 0
        self.flight_lock = threading.Lock()   # guards fail_streak, hold, in_flight, max_in_flight
        self.hold = {}                        # model -> time until which no worker of that model may send (429)
        self.in_flight, self.max_in_flight = {}, {}

    def sleep(self, s):
        time.sleep(s * self.scale)

    def wait_hold(self, model):
        """After a 429 on one worker, the other workers of that model wait too."""
        while not self.stops.stopped(model):
            with self.flight_lock:
                left = self.hold.get(model, 0) - time.time()
            if left <= 0:
                return
            time.sleep(min(left, 5))

    def progress(self):
        d, f = len(self.log.ok), len(self.log.failed)
        return f"done {d} | failed {f} | left {self.total - d - f}"

    def one_call(self, call):
        model, doc, rep = call["model"], call["doc"], call["replica"]
        key = f"{doc}|{model}|{rep}"
        ok, h = key_hash_ok()
        if not ok:
            self.stops.alarm(f"answer key hash is {h}, expected {CFG['answer_key_sha256']}")
            return
        prompt = self.build_prompt(doc)
        base = dict(key=key, doc=doc, model_requested=model, replica=rep, mode=self.mode,
                    order_index=call.get("i"), seed=self.run_info.get("seed"),
                    prompt_sha256=sha256_bytes(prompt.encode("utf-8")), prompt_chars=len(prompt),
                    prompt_file_sha256=sha256_file(cfg_path(CFG["prompt_file"])),
                    scheme_file_sha256=sha256_file(cfg_path(CFG["scheme_file"])),
                    answer_key_sha256=h, pinned_provider=CFG["models"][model].get("provider_name",
                                                                                    CFG["models"][model].get("served_by")),
                    max_output_tokens=CFG["models"][model]["max_output_tokens"])
        limiter = self.limiters[model]
        tries, rl_waits, errors, failed_attempts = 0, 0, [], []

        def keep(e, t0):
            """Record one failed attempt with what came back (key removed)."""
            raw = e.raw if isinstance(e, CallFailed) else None
            failed_attempts.append({"at": now_iso(), "seconds": round(time.time() - t0, 1),
                                    "kind": e.status if isinstance(e, CallFailed) else "failed",
                                    "error": self.scrub.text(f"{type(e).__name__}: {e}")[:600],
                                    **(e.reasoning if isinstance(e, CallFailed) else {}),
                                    "raw_response": self.scrub.obj(raw) if raw is not None else None,
                                    "raw_note": None if raw is not None else "no response body received"})
        while True:
            self.wait_hold(model)
            if not limiter.acquire(model, key, "retry" if tries or rl_waits else "first"):
                return
            started = now_iso(); t0 = time.time()
            try:
                if isinstance(self.client, FakeClient):
                    resp = self.client.send(model, prompt, key=key)
                else:
                    resp = self.client.send(model, prompt)
                info = extract(model, resp)
            except RateLimited as e:
                rl_waits += 1
                errors.append(self.scrub.text(str(e))[:400]); keep(e, t0)
                if rl_waits > CFG["max_rate_limit_waits_per_call"]:
                    self.log.write({**base, "status": "rate_limited_stop", "at": now_iso(), "errors": errors,
                                    "failed_attempts": failed_attempts})
                    self.stops.stop_model(model, f"still rate-limited after {rl_waits - 1} waits on {key}")
                    return
                wait = e.retry_after if e.retry_after else min(30 * 2 ** (rl_waits - 1), 900)
                say(f"[{model}] {key}: rate limit / quota; waiting {wait:.0f}s (wait {rl_waits}), same model")
                with self.flight_lock:            # hold the model's other workers for the same wait
                    self.hold[model] = max(self.hold.get(model, 0), time.time() + wait * self.scale)
                self.sleep(wait)
                continue
            except ProviderDown as e:
                errors.append(self.scrub.text(str(e))[:400]); keep(e, t0)
                self.log.write({**base, "status": "provider_down", "at": now_iso(), "errors": errors,
                                "failed_attempts": failed_attempts})
                self.stops.stop_model(model, "pinned provider down or not available: " + self.scrub.text(str(e))[:300])
                return
            except SystemExit:
                raise
            except Exception as e:  # noqa: BLE001
                tries += 1
                errors.append(self.scrub.text(f"{type(e).__name__}: {e}")[:600]); keep(e, t0)
                if tries < 2:
                    say(f"[{model}] {key}: failed ({errors[-1][:120]}); retrying once")
                    self.sleep(CFG["retry_pause_seconds"])
                    continue
                final = failed_attempts[-1]["kind"] if failed_attempts[-1]["kind"] == "empty" else "failed"
                self.log.write({**base, "status": final, "at": now_iso(), "errors": errors,
                                "failed_attempts": failed_attempts})
                with self.flight_lock:
                    n = self.fail_streak[model] = self.fail_streak.get(model, 0) + 1
                say(f"[{model}] {key}: FAILED twice, marked {final} | {self.progress()}")
                if n >= CFG["stop_model_after_failed_calls_in_a_row"]:
                    self.stops.stop_model(model, f"{n} calls failed in a row (provider probably down)")
                return
            secs = round(time.time() - t0, 1)
            if CFG["models"][model]["api"] == "openrouter" and self.spend:
                self.spend.after_call()
            raw = self.scrub.obj(resp)
            match, why = serving_matches(model, info)
            rec = {**base, "started_at": started, "at": now_iso(), "seconds": secs, "tries": tries + 1,
                   "rate_limit_waits": rl_waits, "errors": errors, "failed_attempts": failed_attempts,
                   **info, "raw_response": raw}
            if not match:
                rec["status"] = "provider_mismatch"
                self.log.write(rec)
                self.stops.stop_model(model, "serving provider/version does not match the pin: " + why)
                return
            rec["status"] = "ok"
            self.log.write(rec)
            with self.flight_lock:
                self.fail_streak[model] = 0
            flag = "" if info["finish_ok"] else f"  <-- finish reason {info['finish_reason']} (not a normal stop)"
            if flag:
                self.odd_finishes.append((key, info["finish_reason"], info.get("native_finish_reason")))
            say(f"[{model}] {key}: ok {secs}s via {info['provider']} | in {info['tokens_in']} "
                f"think {info['tokens_thinking']} | {self.progress()}{flag}")
            return

    def run_queue(self, model, calls):
        """One worker: takes calls from the model's shared queue (a list is turned into a queue) until empty."""
        if isinstance(calls, list):
            q = queue.Queue()
            for c in calls:
                q.put(c)
            calls = q
        while not self.stops.stopped(model):
            try:
                call = calls.get_nowait()
            except queue.Empty:
                return
            key = f"{call['doc']}|{model}|{call['replica']}"
            if key in self.log.ok or (key in self.log.failed and not self.retry_failed):
                continue
            with self.flight_lock:
                n = self.in_flight[model] = self.in_flight.get(model, 0) + 1
                self.max_in_flight[model] = max(self.max_in_flight.get(model, 0), n)
            try:
                self.one_call(call)
            finally:
                with self.flight_lock:
                    self.in_flight[model] -= 1

    def run(self, calls):
        self.total = len(calls)
        say(f"Log {self.log.path.relative_to(HERE)}: {len(self.log.ok)} already done, "
            f"{len(self.log.failed)} failed, {self.log.bad_lines} unreadable line(s) ignored | {self.progress()}")
        threads = []
        for model in CFG["models"]:
            q = queue.Queue()
            for c in calls:
                if c["model"] == model:
                    q.put(c)
            n = workers_for(model)
            say(f"[workers] {model}: {n} call(s) at once")
            for w in range(n):
                th = threading.Thread(target=self.run_queue, args=(model, q), name=f"{model}#{w + 1}", daemon=True)
                th.start(); threads.append(th)
        for th in threads:
            while th.is_alive():
                th.join(1)


# ---------------------------------------------------------------- plan and order
def all_calls():
    return [{"doc": d, "model": m, "replica": r} for d in CFG["docs"] for m in CFG["models"]
            for r in range(1, CFG["replicas"] + 1)]


def load_or_make_order():
    p = HERE / "run_order.json"
    if p.is_file():
        o = json.loads(p.read_text(encoding="utf-8"))
        return o["calls"], {"seed": o["seed"]}
    seed = random.SystemRandom().randrange(2 ** 32)
    calls = all_calls()
    random.Random(seed).shuffle(calls)
    for i, c in enumerate(calls):
        c["i"] = i
    p.write_text(json.dumps({"made_at": now_iso(), "seed": seed, "n": len(calls),
                             "how": "random.Random(seed).shuffle over doc x model x replica (docs, models in run_config order, replicas 1..5)",
                             "calls": calls}, indent=1), encoding="utf-8")
    say(f"Made run_order.json with seed {seed} ({len(calls)} calls)")
    return calls, {"seed": seed}


# ---------------------------------------------------------------- guards
def guard_free_ids():
    for model, m in CFG["models"].items():
        if m["api"] == "openrouter" and not model.endswith(":free"):
            raise SystemExit(f"REFUSED: OpenRouter model {model} does not end in ':free'")
        if m["api"] not in ("openrouter", "google"):
            raise SystemExit(f"unknown api for {model}")
    if len(CFG["models"]) != 3:
        raise SystemExit("expected exactly 3 models in run_config.json")


def workers_for(model):
    """How many calls of this model may run at once: OpenRouter 1-3 from run_config.json, Gemini always 1."""
    if CFG["models"][model]["api"] != "openrouter":
        return 1
    n = CFG.get("openrouter_calls_at_once", {}).get(model, 1)
    if type(n) is not int or not 1 <= n <= 3:
        raise SystemExit(f"run_config.json openrouter_calls_at_once for {model} is {n!r}; must be 1, 2 or 3")
    return n


def gemini_limits(required):
    rl = json.loads((HERE / "rate_limits.json").read_text(encoding="utf-8"))["gemini-3.5-flash-lite"]
    rpm, rpd = rl.get("requests_per_minute"), rl.get("requests_per_day")
    filled = all(isinstance(x, int) and not isinstance(x, bool) and x > 0 for x in (rpm, rpd))
    if required and not filled:
        raise SystemExit("REFUSED: rate_limits.json is not filled in (requests_per_minute and requests_per_day "
                         "for gemini-3.5-flash-lite must be whole numbers above 0). Also confirm the AI Studio "
                         "project has NO billing attached.")
    return filled, rpm, rpd


def check_endpoints(stops):
    """Pinned provider must be in the live endpoints list. If not, that model is stopped before it starts."""
    rows = []
    for model, m in CFG["models"].items():
        if m["api"] != "openrouter":
            continue
        try:
            eps = RealClient.endpoints(model)
        except Exception as e:  # noqa: BLE001
            stops.stop_model(model, f"could not read endpoints list: {type(e).__name__}")
            continue
        names = [(e.get("tag"), e.get("provider_name"), e.get("status"), e.get("max_completion_tokens"),
                  e.get("pricing", {}).get("prompt"), e.get("pricing", {}).get("completion")) for e in eps]
        pin = [n for n in names if (n[0] or "").split("/")[0] == m["provider_slug"]]
        rows.append((model, names, pin))
        say(f"[endpoints] {model}: " + "; ".join(f"{n[1]} (tag {n[0]}, status {n[2]}, max out {n[3]}, price {n[4]}/{n[5]})" for n in names))
        if not pin:
            stops.stop_model(model, f"pinned provider {m['provider_slug']} is not in the endpoints list")
        elif pin[0][2] not in (0, None):
            stops.stop_model(model, f"pinned provider {m['provider_slug']} has status {pin[0][2]} (not 0 = not up)")
        elif str(pin[0][4]) != "0" or str(pin[0][5]) != "0":
            stops.stop_model(model, f"pinned provider {m['provider_slug']} is not priced at 0")
        elif pin[0][3] and m["max_output_tokens"] > pin[0][3]:
            stops.stop_model(model, f"max_output_tokens {m['max_output_tokens']} is above the provider limit {pin[0][3]}")
        else:
            say(f"[endpoints] {model}: pinned {m['provider_name']} is listed, up, free")
    return rows


def status(folder, n_expected):
    p = folder / "calls.jsonl"
    if not p.is_file():
        say(f"{p.relative_to(HERE)}: no log yet"); return
    lines = p.read_text(encoding="utf-8").splitlines()
    recs, bad = [], 0
    for ln in lines:
        try:
            recs.append(json.loads(ln))
        except json.JSONDecodeError:
            bad += 1
    from collections import Counter
    ok = Counter(r["key"] for r in recs if r.get("status") == "ok")
    st = Counter(r.get("status") for r in recs)
    failed = {r["key"] for r in recs if r.get("status") in ("failed", "empty")} - set(ok)
    repeats = {k: n for k, n in ok.items() if n > 1}
    say(f"{p.relative_to(HERE)}: {len(lines)} lines ({bad} unreadable); statuses {dict(st)}")
    fa = [a for r in recs for a in r.get("failed_attempts") or []]
    say(f"failed attempts kept with evidence: {len(fa)} (kinds {dict(Counter(a['kind'] for a in fa))}; "
        f"raw kept {sum(1 for a in fa if a['raw_response'] is not None)}; "
        f"empty reply but reasoning present {sum(1 for a in fa if a.get('empty_reply_but_reasoning'))})")
    say(f"distinct calls done: {len(ok)} | failed or empty: {len(failed)} | left: {n_expected - len(ok) - len(failed)} "
        f"(of {n_expected}) | calls saved more than once: {len(repeats)} {repeats if repeats else ''}")
    att = folder / "attempts.jsonl"
    if att.is_file():
        a = [json.loads(x) for x in att.read_text(encoding="utf-8").splitlines() if x.strip()]
        ak = Counter(x["key"] for x in a)
        say(f"attempts.jsonl: {len(a)} attempts sent for {len(ak)} distinct calls "
            f"({sum(1 for x in a if x['kind'] == 'retry')} were retries / waits after 429)")
    odd = [(r["key"], r.get("finish_reason")) for r in recs if r.get("status") == "ok" and not r.get("finish_ok")]
    say(f"replies whose finish reason is not a normal stop: {odd if odd else 'none'}")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--test", action="store_true")
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--run", action="store_true")
    g.add_argument("--status", action="store_true")
    ap.add_argument("--i-approve", action="store_true")
    ap.add_argument("--retry-failed", action="store_true")
    ap.add_argument("--of", choices=["run", "test", "dry-run"], default="run", help="which log --status reads")
    a = ap.parse_args()

    if a.status:
        folder = {"run": HERE, "test": HERE / "test", "dry-run": HERE / "dryrun"}[a.of]
        return status(folder, 3 if a.of == "test" else len(all_calls()))

    guard_free_ids()
    for m in CFG["models"]:
        workers_for(m)                     # refuse a bad openrouter_calls_at_once before anything else
    folder = HERE / "dryrun" if a.dry_run else HERE / "test" if a.test else HERE
    folder.mkdir(exist_ok=True)
    stops = Stops(folder)
    if (folder / "ALARM_STOP.json").is_file():
        raise SystemExit(f"REFUSED: {folder.name}/ALARM_STOP.json exists (an earlier spend or key-hash alarm). "
                         "Look into it before deleting that file.")
    if a.run and not a.i_approve:
        raise SystemExit("REFUSED: --run needs --i-approve")

    ok, h = key_hash_ok()
    say(f"[key] answer_key_study.json sha256 {h} -> {'MATCHES' if ok else 'DIFFERENT'} expected {CFG['answer_key_sha256'][:8]}...")
    if not ok:
        stops.alarm(f"answer key hash is {h}"); sys.exit(2)
    build = load_build_prompt()
    say(f"[files] prompt_v2.txt sha256 {sha256_file(cfg_path(CFG['prompt_file']))}")
    say(f"[files] marking_scheme_v2.txt sha256 {sha256_file(cfg_path(CFG['scheme_file']))}")

    if a.dry_run:
        client, scrub, scale = FakeClient(), Scrubber([]), 0.01
        rpm_g, rpd_g, rpm_o, rpd_o = 6000, 100000, 6000, 100000
        say("[dry-run] fake client, no network, no keys; waits shortened 100x; fake limits")
    else:
        keys = load_keys()
        if not keys["OPENROUTER_API_KEY"] or not keys["GEMINI_API_KEY"]:
            raise SystemExit("missing OPENROUTER_API_KEY or GEMINI_API_KEY (environment or .env)")
        scrub = Scrubber(keys.values())
        client, scale = RealClient(keys, scrub), 1.0
        filled, rpm_g, rpd_g = gemini_limits(required=not a.check)
        rpm_o, rpd_o = CFG["openrouter_limits"]["per_minute"], CFG["openrouter_limits"]["per_day"]

    spend = Spend(client, folder, stops)

    if a.check:
        say("[check] building all 24 prompts (read only):")
        for d in CFG["docs"]:
            p = build(d)
            say(f"   {d}: {len(p)} chars, sha256 {sha256_bytes(p.encode('utf-8'))[:16]}...")
        say("[check] OpenRouter ids all end in ':free': yes")
        check_endpoints(stops)
        spend.check("check (no calls made)")
        say(f"[check] rate_limits.json filled in: {'yes' if filled else 'NO - --test and --run will refuse to start'}")
        if stops.models:
            say(f"[check] models that would be stopped: {stops.models}")
        say("[check] REMINDER: confirm in AI Studio that the Gemini key's project has NO billing attached.")
        return

    attempts = folder / "attempts.jsonl"
    or_models = [m for m, c in CFG["models"].items() if c["api"] == "openrouter"]
    lim_or = Limiter("openrouter", or_models, rpm_o, rpd_o, attempts, lambda s: time.sleep(s * scale), stops)
    lim_g = Limiter("gemini", ["gemini-3.5-flash-lite"], rpm_g, rpd_g, attempts, lambda s: time.sleep(s * scale), stops)
    if not a.dry_run and a.test:
        # test calls share the real quotas: count attempts already made by the full run, and vice versa
        for lim in (lim_or, lim_g):
            other = HERE / "attempts.jsonl"
            if other.is_file():
                lim.times += [r["t"] for r in map(json.loads, other.read_text(encoding="utf-8").splitlines())
                              if r.get("model") in lim.models and r["t"] > time.time() - 86400]
    if a.run:
        tf = HERE / "test" / "attempts.jsonl"
        if tf.is_file():
            for lim in (lim_or, lim_g):
                lim.times += [r["t"] for r in map(json.loads, tf.read_text(encoding="utf-8").splitlines())
                              if r.get("model") in lim.models and r["t"] > time.time() - 86400]
    limiters = {m: (lim_g if c["api"] == "google" else lim_or) for m, c in CFG["models"].items()}
    say(f"[limits] OpenRouter (both models): {rpm_o}/min, {rpd_o}/24h, used in last 24h: {lim_or.counts()[1]} | "
        f"Gemini: {rpm_g}/min, {rpd_g}/24h, used in last 24h: {lim_g.counts()[1]}")

    if not a.dry_run:
        check_endpoints(stops)
        spend.check("before")
        if stops.all.is_set():
            sys.exit(2)

    if a.test:
        calls, info = [{"doc": "DOC-01", "model": m, "replica": 1, "i": k} for k, m in enumerate(CFG["models"])], {"seed": None}
    else:
        calls, info = load_or_make_order()
        if len(calls) != 360 or len({(c["doc"], c["model"], c["replica"]) for c in calls}) != 360:
            raise SystemExit("run_order.json does not hold 360 distinct calls")
    mode = "dry-run" if a.dry_run else "test" if a.test else "run"
    r = Runner(mode, folder, client, scrub, limiters, spend if not a.dry_run else None, stops, build, info,
               retry_failed=a.retry_failed, time_scale=scale)
    r.run(calls)

    if not a.dry_run and not stops.all.is_set():
        spend.check("after")
    say("\n=== summary ===")
    say(r.progress())
    for m in CFG["models"]:
        mine = [c for c in calls if c["model"] == m]
        d = sum(1 for c in mine if f"{c['doc']}|{m}|{c['replica']}" in r.log.ok)
        f = sum(1 for c in mine if f"{c['doc']}|{m}|{c['replica']}" in r.log.failed)
        say(f"  {m}: done {d}, failed {f}, left {len(mine) - d - f}" + (f"  [STOPPED: {stops.models[m]}]" if m in stops.models else ""))
    say(f"replies with a finish reason that is not a normal stop (this session): {r.odd_finishes or 'none'}")
    say(f"most calls in flight at once (this session): {r.max_in_flight or 'none'}")
    if stops.all.is_set():
        say("STOPPED FOR GOOD by an alarm."); sys.exit(2)


if __name__ == "__main__":
    main()
