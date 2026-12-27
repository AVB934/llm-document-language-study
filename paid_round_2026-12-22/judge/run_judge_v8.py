"""run_judge_v8.py (2026-12-24): blind judge of the paid English PILOT round (480 replies).
Judge z-ai/glm-5.3:free, provider Decart pinned. Based on judge_2026-12-17/run_judge_2026-12-18_v7.py (unchanged).

  --dry-run --run-dir judge_run<N>                NO model calls. Hash checks, 480 messages built, leak check, messages
                                                  saved to <run-dir>/dryrun/messages.jsonl; reads the public endpoints
                                                  list and the key's usage figures (GET only, no prompt sent).
  --run --i-approve --model z-ai/glm-5.3:free --run-dir judge_run<N> [--max-calls N] [--retry-failed]

Kept from v7: request settings (temperature 0, json_object, max_tokens 65536, no seed, fallbacks off,
require_parameters), Decart status 0 needed at the start, at most 18 a minute, one retry of a failed call in the main
round, one attempt per reply in the one --retry-failed round (only replies whose every attempt was 429 / 5xx / timeout),
stop after 3 failed in a row, stop if another provider or model served, invalid JSON recorded and never re-sent, a reply
with a final record never re-sent, attempts written before sending, keys never printed or saved.

New in v8:
  * Input: judge_inputs/judge_inputs_round.jsonl only (blind code, doc, problems), sent in judge_order. The script never
    opens parsed/ (models, ids, scores, code key). Records are keyed by the blind code, which is never sent.
  * Every message = judge_input_v3.user_message (hash-pinned) and must have the user_sha256 written by parse_round.py.
    The 20 practice messages are rebuilt with the same builder and must equal the saved ones (8d45ec27...).
  * DAILY LIMIT GUARD: the LARGER (not the sum) of (a) OpenRouter's own free-request count and (b) this project's judge
    attempts in the last 24 h. (a) = its last reading + attempts sent since that reading (it is read before the first
    call and every 10 answered calls). A reply is started only if all its attempts fit within daily_stop_at = 900.
    Reaching the guard is a normal stop (no alarm): run again later. No readable count = no sending.
  * SPEND: usage must not rise above the session's starting reading; a rise or an unreadable figure = stop for good
    (ALARM_STOP.json). Each session's starting figure is added to session_starts.jsonl, and the screen says whether it
    moved since the last session.
  * LEAK CHECK: whole words only. Whole message: the 4 model ids and qwen, qwen4, mistral, nano, gemini, flash, lite,
    alibaba (case ignored), any DOC-xx|rN id, all 480 blind codes, all flaw ids, S1-S4. Any hit = STOP: code, word and a
    short piece of text are shown, nothing is saved or sent. The ordinary words of v7's list (language, hand, mark ...)
    stop the run in our own part of the message; inside a reviewer's problems they are only counted, as in v7.
  * --max-calls N: at most N replies sent in this session (the one retry of a failed call belongs to its reply).
  * SEALED: the screen shows counts, failures, spend and limits only. This script has no option that opens, compares or
    prints judge output. Opening any of it, the hand-check set included, needs the user to type UNSEAL.
"""
import argparse, collections, csv, datetime as dt, hashlib, importlib.util, json, os, re, sys, threading, time
import urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RUNS = HERE                              # run folders and session_starts.jsonl live here
CONFIG_SHA = "da57ecc90a5bce0522630f9d33c465b6e86c4fb88d1640ec446e5e9ea0912fd4"
_raw = (HERE / "judge_config_v8.json").read_bytes()
if hashlib.sha256(_raw).hexdigest() != CONFIG_SHA:
    raise SystemExit("STOP: judge_config_v8.json hash differs from the pinned value")
CFG = json.loads(_raw.decode("utf-8"))
JUDGE_MODEL = CFG["model"]
OR_BASE = "https://openrouter.ai/api/v1"
OLD_RUN_DIRS = [ROOT / "judge_2026-12-17" / d for d in
                ("practice_run", "practice_run_2", "practice_run_3", "practice_run_4", "judge_pilot_run1")]   # attempt times only
STUDY_MODELS = ("qwen/qwen4-35b-a3b", "mistral-5-nano", "google/gemini-3.8-flash", "google/gemini-3.5-flash-lite")
MODEL_WORDS = ("qwen", "qwen4", "mistral", "nano", "gemini", "flash", "lite", "alibaba")
SOFT_WORDS = ("slot", "Slot", "replica", "Replica", "nemotron", "Nemotron", "muse", "Muse", "nvidia", "NVIDIA", "Nvidia",
              "meta/", "Meta:", "google/", "English", "Spanish", "Arabic", "Telugu", "language", "My mark", "mark", "hand")
ID_RE = re.compile(r"(?<![A-Za-z0-9])DOC-\d\d\|r\d(?![A-Za-z0-9])", re.I)
LIST_HEADING = "REVIEWER'S NUMBERED PROBLEM LIST"
CHARS_PER_TOKEN = 4.19                   # as v7 (lowest seen in practice_run_4, so estimates run high)
LABELS = ["F1", "F2", "F3", "F4"]
LOCK = threading.Lock()


def say(*a):
    with LOCK:
        print(*a, flush=True)


def clock():                             # replaced by a fake clock in the offline tests
    return time.time()


def pause(seconds):
    time.sleep(seconds)


def now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def inp(name):
    return (HERE / CFG["inputs"][name]["path"]).resolve()


def jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").split("\n") if x.strip()]


# ---------------------------------------------------------------- inputs and messages
def check_inputs():
    bad = []
    for name, d in CFG["inputs"].items():
        h = sha(inp(name).read_bytes()) if inp(name).is_file() else "missing"
        say(f"[hash] {name}: {h[:8]}... {'OK' if h == d['sha256'] else 'DIFFERENT (expected ' + d['sha256'][:8] + '...)'}")
        if h != d["sha256"]:
            bad.append(name)
    if bad:
        raise SystemExit(f"STOP: input hash differs: {bad}")


def load_module(name):
    spec = importlib.util.spec_from_file_location(name + "_readonly", inp(name))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def clash_group(f):
    if f["slot"] != "S4":
        return f["slot"]
    if f["type"].endswith("(close)"):
        return "S4 close"
    if f["type"].endswith("(far)"):
        return "S4 far"
    raise SystemExit(f"STOP: {f['id']} S4 type without (close)/(far)")


def load_flaws():
    """{doc: its 4 flaws, F1-F4 order}; each clash sentence must be the APPROVED one for the flaw's slot group."""
    clash = json.loads(inp("clash").read_text(encoding="utf-8"))["clash"]
    key = {f["id"]: f for f in json.loads(inp("answer_key").read_text(encoding="utf-8"))}
    by_doc = {}
    for r in jsonl(inp("flaws")):
        if clash[clash_group(key[r["flaw_id"]])] != r["clash"]:
            raise SystemExit(f"STOP: {r['flaw_id']} clash differs from the APPROVED file")
        by_doc.setdefault(r["doc"], []).append(r)
    if any(len(v) != 4 for v in by_doc.values()):
        raise SystemExit("STOP: a document does not have 4 flaws")
    return by_doc, sorted(key)


def build_jobs(builder, flaws):
    """One job per blind reply, in judge_order. The code is kept in the run folder only, never in the message."""
    system = inp("instructions").read_text(encoding="utf-8")
    reps = sorted(jsonl(inp("replies")), key=lambda r: r["judge_order"])
    n = CFG["n_replies"]
    if len(reps) != n or len({r["code"] for r in reps}) != n or [r["judge_order"] for r in reps] != list(range(1, n + 1)):
        raise SystemExit(f"STOP: expected {n} distinct replies with judge_order 1..{n}, got {len(reps)}")
    jobs = []
    for r in reps:
        if set(r) != {"judge_order", "code", "doc", "n_problems", "problems", "user_sha256"}:
            raise SystemExit(f"STOP: judge input #{r['judge_order']} has other fields than expected (not blind?)")
        user = builder.user_message(flaws[r["doc"]], {"status": "ok", "problems": r["problems"], "n_problems": r["n_problems"]})
        if sha(user.encode("utf-8")) != r["user_sha256"]:
            raise SystemExit(f"STOP: message #{r['judge_order']} differs from the one parse_round.py recorded")
        jobs.append(dict(n=r["judge_order"], code=r["code"], n_problems=r["n_problems"], system=system, user=user))
    return jobs


def practice_differences(builder, flaws):
    """The 20 practice messages of 17 Dec, rebuilt with the same builder: (how many, codes that differ)."""
    saved = jsonl(inp("practice_messages"))
    with open(inp("practice_code_key"), encoding="utf-8") as fh:
        ids = {r["reply_code"]: r["call_id"] for r in csv.DictReader(fh)}
    reps = {r["call_id"]: r for r in jsonl(inp("practice_replies"))}
    system = inp("instructions").read_text(encoding="utf-8")
    bad = []
    for s in saved:
        r = reps[ids[s["code"]]]
        user = builder.user_message(flaws[r["doc"]], {"status": r["parse_status"], "problems": r["problems"], "n_problems": r["n_problems"]})
        if user != s["user"] or system != s["system"]:
            bad.append(s["code"])
    return len(saved), bad


def _whole(words, flags=0):
    """One pattern for all words, longest first; a word counts only when no letter or digit touches it."""
    alt = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
    return re.compile(r"(?<![A-Za-z0-9])(?:" + alt + r")(?![A-Za-z0-9])", flags)


def leak_check(jobs, flaw_ids):
    """Returns (hits [(code, word, text around it)], counts of ordinary words inside reviewers' problems)."""
    hard = [_whole(STUDY_MODELS + MODEL_WORDS, re.I), ID_RE, _whole([j["code"] for j in jobs]),
            _whole(list(flaw_ids) + ["S1", "S2", "S3", "S4"])]
    soft = {w: _whole([w]) for w in SOFT_WORDS}
    hits, info = [], collections.Counter()
    for j in jobs:
        t = j["user"]
        cut = t.index(LIST_HEADING)
        found = [m for rx in hard for m in rx.finditer(t)]
        for w, rx in soft.items():
            ms = list(rx.finditer(t))
            found += [m for m in ms if m.start() < cut]
            info[w] += any(m.start() >= cut for m in ms)
        hits += [(j["code"], m.group(0), t[max(0, m.start() - 30):m.end() + 30].replace("\n", " ")) for m in found]
    return hits, {w: n for w, n in info.items() if n}


# ---------------------------------------------------------------- keys and http (keys never printed)
def load_key():
    name = "OPENROUTER_API_KEY"
    key = os.environ.get(name, "")
    env = ROOT / ".env"
    if not key and env.is_file():
        for ln in env.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$", ln)
            if m and m.group(1) == name and not key:
                key = m.group(2).strip().strip('"').strip("'")
    if not key:
        raise SystemExit(f"missing {name} (environment or .env)")
    return key


class Scrub:
    PAT = re.compile(r"sk-or-[A-Za-z0-9_-]{10,}")

    def __init__(self, secret):
        self.secret = secret

    def text(self, s):
        return self.PAT.sub("[REMOVED]", s.replace(self.secret, "[REMOVED]") if self.secret else s)

    def obj(self, o):
        return json.loads(self.text(json.dumps(o, ensure_ascii=False)))


def http(method, url, headers, body=None, timeout=60):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "judge-runner", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def endpoint_problem():
    """None if the pinned provider is listed, status 0, free and suitable; else the reason (rules of v7)."""
    try:
        eps = http("GET", f"{OR_BASE}/models/{JUDGE_MODEL}/endpoints", {})["data"]["endpoints"]
    except Exception as e:  # noqa: BLE001
        return f"could not read endpoints list: {type(e).__name__}"
    for e in eps:
        say(f"[endpoints] {e.get('provider_name')} (tag {e.get('tag')}, status {e.get('status')}, uptime 30 min "
            f"{e.get('uptime_last_30m')}, max out {e.get('max_completion_tokens')}, price "
            f"{e.get('pricing', {}).get('prompt')}/{e.get('pricing', {}).get('completion')})")
    pin = [e for e in eps if (e.get("tag") or "").split("/")[0] == CFG["provider_slug"]]
    if not pin:
        return f"pinned provider {CFG['provider_slug']} not listed"
    p = pin[0]
    if p.get("status") not in (0, None):
        return f"pinned provider {CFG['provider_name']} has status {p.get('status')} (not 0 = not fully up)"
    if str(p["pricing"].get("prompt")) != "0" or str(p["pricing"].get("completion")) != "0":
        return "pinned provider not priced at 0"
    if p.get("max_completion_tokens") and CFG["max_output_tokens"] > p["max_completion_tokens"]:
        return f"max_output_tokens above provider limit {p['max_completion_tokens']}"
    if not {"temperature", "response_format"} <= set(p.get("supported_parameters") or []):
        return "pinned provider does not list temperature and response_format"
    return None


# ---------------------------------------------------------------- spend (starting reading) and daily limit
def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


class Spend:
    def __init__(self, key, folder, mode):
        self.key, self.folder, self.mode = key, folder, mode
        self.base, self.n, self.moved = None, 0, ""
        self.or_used, self.since = None, 0           # OpenRouter's free-request count at the last reading; attempts since
        self.alarm = threading.Event()

    def check(self, when):
        try:
            d = http("GET", f"{OR_BASE}/key", {"Authorization": "Bearer " + self.key})["data"]
        except Exception as e:  # noqa: BLE001
            self.stop(f"could not read spend ({when}): {type(e).__name__}"); return
        keep = {k: d.get(k) for k in ("usage", "usage_daily", "limit", "limit_remaining", "is_free_tier",
                                      "free_model_daily_requests")}
        with open(self.folder / "spend_checks.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": now_iso(), "when": when, **keep}) + "\n")
        u, f = keep["usage"], keep["free_model_daily_requests"]
        used = f.get("used") if isinstance(f, dict) else None
        self.or_used, self.since = (used if number(used) else None), 0
        say(f"[spend] {when}: usage {u} | OpenRouter free requests today {used} of {f.get('limit') if isinstance(f, dict) else None}")
        if not number(u):
            self.stop(f"OpenRouter usage unreadable ({when})"); return
        if self.base is None:
            self.base = u; self.log_start(u)
        elif u > self.base:
            self.stop(f"OpenRouter usage rose from {self.base} (start of this session) to {u} ({when})")

    def log_start(self, u):
        p = RUNS / "session_starts.jsonl"
        old = jsonl(p) if p.is_file() else []
        last = old[-1] if old else None
        moved = round(u - last["usage"], 6) if last else None
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": now_iso(), "mode": self.mode, "run_dir": self.folder.relative_to(RUNS).as_posix(), "usage": u,
                                 "previous_start": last["usage"] if last else None, "moved_by": moved}) + "\n")
        if last is None:
            self.moved = f"starting figure {u}; first session, nothing to compare with"
        elif moved:
            self.moved = f"starting figure {u}; MOVED by {moved:+} since the last session ({last['usage']} at {last['at']})"
        else:
            self.moved = f"starting figure {u}; not moved since the last session ({last['at']})"
        say(f"[session] {self.moved}")

    def after_call(self):
        self.n += 1
        if self.n % CFG["spend_check_every_n_calls"] == 0:
            self.check(f"after {self.n} calls")

    def stop(self, reason):
        (self.folder / "ALARM_STOP.json").write_text(json.dumps({"at": now_iso(), "reason": reason}), encoding="utf-8")
        self.alarm.set()
        say(f"!!! ALARM - STOPPING FOR GOOD: {reason}")


def own_attempts():
    """Times of every judge attempt of this project (old run folders + every judge_run<N> here). Only the time is used."""
    files = [d / "attempts.jsonl" for d in OLD_RUN_DIRS] + sorted(RUNS.glob("judge_run*/attempts.jsonl"))
    return [r["t"] for f in files if f.is_file() for r in jsonl(f)]


# ---------------------------------------------------------------- one call
def request_body(job):
    r = CFG["request"]
    return {"model": JUDGE_MODEL,
            "messages": [{"role": "system", "content": job["system"]}, {"role": "user", "content": job["user"]}],
            "temperature": r["temperature"], "response_format": r["response_format"], "max_tokens": CFG["max_output_tokens"],
            "provider": {"order": [CFG["provider_slug"]], "allow_fallbacks": False, "require_parameters": r["require_parameters"]}}


def technical(att):
    """As v7: True only for HTTP 429, HTTP 5xx, a timeout, or an OpenRouter error body with code 429 / 5xx."""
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
    return False


def retry_eligible(recs):
    """As v7: every record 'failed', at least one attempt, every attempt technical(), no retry-round record yet."""
    out = set()
    for code, rs in recs.items():
        atts = [a for r in rs for a in (r.get("failed_attempts") or [])]
        if (all(r["status"] == "failed" for r in rs) and not any(r.get("round") for r in rs) and atts and all(map(technical, atts))):
            out.add(code)
    return out


class Runner:
    def __init__(self, key, spend, validate, run_dir, max_calls=None, retry_round=False):
        self.key, self.scrub, self.spend, self.validate = key, Scrub(key), spend, validate
        self.calls, self.attempts = run_dir / "calls.jsonl", run_dir / "attempts.jsonl"
        self.recs = {}                               # code -> its records
        for r in (jsonl(self.calls) if self.calls.is_file() else []):
            self.recs.setdefault(r["code"], []).append({k: r.get(k) for k in ("status", "round", "failed_attempts")})
        self.times = own_attempts()
        self.max_calls, self.round = max_calls, ("retry1" if retry_round else None)
        self.stopped = None
        self.count = collections.Counter()
        self.sent = self.n_retries = self.streak = 0

    # ---- daily limit guard: the larger of the two counts, never the sum
    def daily(self):
        t = clock()
        self.times = [x for x in self.times if x > t - 86400]
        if self.spend.or_used is None:
            return None, len(self.times)
        return self.spend.or_used + self.spend.since, len(self.times)

    def room(self, attempts_needed):
        a, b = self.daily()
        if a is None:
            self.stopped = "daily limit guard: OpenRouter's free-request count could not be read"
        elif max(a, b) + attempts_needed > CFG["daily_stop_at"]:
            self.stopped = (f"daily limit guard: larger count is {max(a, b)} (OpenRouter {a}, own last 24 h {b}); "
                            f"stop at {CFG['daily_stop_at']}")
        return self.stopped is None

    def acquire(self, job, kind):
        if self.spend.alarm.is_set() or not self.room(1):
            return False
        while True:
            t = clock()
            recent = [x for x in self.times if x > t - 60]
            if len(recent) < CFG["per_minute"]:
                break
            pause(2)
        self.times.append(t); self.spend.since += 1
        with open(self.attempts, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": t, "at": now_iso(), "model": JUDGE_MODEL, "code": job["code"], "kind": kind}) + "\n")
            fh.flush(); os.fsync(fh.fileno())
        return True

    def write(self, rec):
        if self.round:
            rec = {**rec, "round": self.round}
        with open(self.calls, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush(); os.fsync(fh.fileno())
        self.recs.setdefault(rec["code"], []).append({k: rec.get(k) for k in ("status", "round", "failed_attempts")})

    def send(self, job):
        try:
            resp = http("POST", f"{OR_BASE}/chat/completions", {"Authorization": "Bearer " + self.key}, request_body(job),
                        CFG["request_timeout_seconds"])
        except urllib.error.HTTPError as e:
            txt = self.scrub.text(e.read().decode("utf-8", "replace"))
            return None, {"kind": "http_error", "http_status": e.code,
                          "retry_after": e.headers.get("Retry-After") if e.headers else None, "body": txt[:4000]}
        except Exception as e:  # noqa: BLE001
            return None, {"kind": "error", "error": self.scrub.text(f"{type(e).__name__}: {e}")[:600]}
        if "error" in resp and not resp.get("choices"):
            return None, {"kind": "api_error", "body": self.scrub.obj(resp)}
        ch = (resp.get("choices") or [{}])[0]
        if not ((ch.get("message") or {}).get("content") or "").strip():
            return None, {"kind": "empty", "finish_reason": ch.get("finish_reason"), "body": self.scrub.obj(resp)}
        return resp, None

    def progress(self):
        c = self.count
        say(f"[progress] {'retry round' if self.round else 'main round'}: replies with a final record {len(self.recs)}/{CFG['n_replies']} | "
            f"this session: answered {c['ok'] + c['invalid_json']} (invalid JSON {c['invalid_json']}), failed {c['failed']}, "
            f"retries {self.n_retries}")

    def one(self, job):
        max_tries = 1 if self.round else 2
        if self.spend.alarm.is_set() or not self.room(max_tries):    # all its attempts must fit, so no reply is left half done
            return
        self.sent += 1
        tag = f"reply #{job['n']}/{CFG['n_replies']}"
        base = {"model": JUDGE_MODEL, "code": job["code"], "system_sha256": sha(job["system"].encode("utf-8")),
                "user_sha256": sha(job["user"].encode("utf-8"))}
        failed = []
        for k in range(max_tries):
            if not self.acquire(job, (self.round + " " if self.round else "") + ("first" if k == 0 else "retry")):
                return
            t0, started = clock(), now_iso()
            resp, err = self.send(job)
            secs = round(clock() - t0, 1)
            if resp is not None:
                break
            failed.append({**err, "at": now_iso(), "seconds": secs})
            if k + 1 < max_tries:
                wait = CFG["retry_pause_seconds"]
                if err.get("http_status") == 429:
                    ra = str(err.get("retry_after") or "")
                    wait = float(ra) if ra.replace(".", "", 1).isdigit() else 60
                self.n_retries += 1
                say(f"[failure] {tag}: {err['kind']} {err.get('http_status', '')}; retrying ONCE in {wait:.0f}s")
                pause(wait)
        if resp is None:
            self.write({**base, "status": "failed", "at": now_iso(), "tries": len(failed), "failed_attempts": failed})
            self.count["failed"] += 1; self.streak += 1
            say(f"[failure] {tag}: FAILED ({self.streak} in a row)")
            self.progress()
            if self.streak >= CFG["stop_model_after_failed_calls_in_a_row"]:
                self.stopped = f"{self.streak} calls failed in a row"
            return
        ch, u = resp["choices"][0], resp.get("usage") or {}
        reply = ch["message"]["content"]
        errs = self.validate(reply, LABELS, job["n_problems"])
        match = ((resp.get("provider") or "").lower() == CFG["provider_name"].lower()
                 and (resp.get("model") or "").split(":")[0] == JUDGE_MODEL.split(":")[0])
        status = "provider_mismatch" if not match else "invalid_json" if errs else "ok"
        self.write({**base, "status": status, "validator_errors": errs, "started_at": started, "at": now_iso(), "seconds": secs,
                    "tries": len(failed) + 1, "failed_attempts": failed, "provider": resp.get("provider"),
                    "model_returned": resp.get("model"), "pinned_provider": CFG["provider_name"],
                    "finish_reason": ch.get("finish_reason"), "native_finish_reason": ch.get("native_finish_reason"),
                    "tokens_in": u.get("prompt_tokens"), "tokens_out": u.get("completion_tokens"),
                    "tokens_reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                    "cost_reported": u.get("cost"),
                    "request": {k: v for k, v in request_body(job).items() if k != "messages"},
                    "user_message": job["user"], "reply": reply, "raw_response": self.scrub.obj(resp)})
        self.count[status] += 1; self.streak = 0
        if not match:
            self.stopped = f"served by {resp.get('provider')!r} / {resp.get('model')!r}, not the pin"
            return
        self.progress()
        self.spend.after_call()

    def run(self, jobs):
        for job in jobs:
            if self.stopped or self.spend.alarm.is_set():
                break
            if self.max_calls is not None and self.sent >= self.max_calls:
                self.stopped = f"--max-calls {self.max_calls} reached"
                break
            self.one(job)
        if self.stopped:
            say(f"*** STOPPED: {self.stopped}")


# ---------------------------------------------------------------- main
def positive(s):
    if not re.fullmatch(r"[1-9][0-9]*", s):
        raise argparse.ArgumentTypeError("must be a whole number, 1 or more")
    return int(s)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true"); g.add_argument("--run", action="store_true")
    ap.add_argument("--i-approve", action="store_true")
    ap.add_argument("--model", default=None)
    ap.add_argument("--run-dir", default=None, help="judge_run<N>, inside this folder")
    ap.add_argument("--max-calls", type=positive, default=None, help="with --run: at most N replies sent in this session")
    ap.add_argument("--retry-failed", action="store_true", help="with --run: the one extra round for technical failures")
    a = ap.parse_args(argv)
    if not a.run and (a.retry_failed or a.max_calls is not None):
        raise SystemExit("REFUSED: --retry-failed and --max-calls need --run --i-approve")
    if a.run and not a.i_approve:
        raise SystemExit("REFUSED: --run needs --i-approve")
    if a.run and a.model != JUDGE_MODEL:
        raise SystemExit(f"REFUSED: --run needs --model {JUDGE_MODEL} (the one judge)")
    if not a.run_dir or not re.fullmatch(r"judge_run[0-9]+", a.run_dir):
        raise SystemExit("REFUSED: needs --run-dir judge_run<N>")
    run_dir = RUNS / a.run_dir
    dry_dir = run_dir / "dryrun"
    for f in (run_dir, dry_dir):
        if (f / "ALARM_STOP.json").is_file():
            raise SystemExit(f"REFUSED: {f.relative_to(RUNS).as_posix()}/ALARM_STOP.json exists. Look into it first.")
    saved = dry_dir / "messages.jsonl"
    if a.dry_run and saved.exists():
        raise SystemExit(f"REFUSED: {a.run_dir}/dryrun/messages.jsonl already exists; never overwritten")

    check_inputs()
    builder, validate = load_module("message_builder"), load_module("validator").validate
    flaws, flaw_ids = load_flaws()
    n_same, bad = practice_differences(builder, flaws)
    say(f"[builder] the {n_same} practice messages rebuilt equal the saved ones: {'YES' if not bad else 'NO'}")
    if bad or n_same != 20:
        raise SystemExit("STOP: the builder does not give the practice messages")
    jobs = build_jobs(builder, flaws)
    say(f"[messages] {len(jobs)} built, each equal to the sha256 recorded by parse_round.py | system message "
        f"{sha(jobs[0]['system'].encode('utf-8'))[:8]}...")
    hits, info = leak_check(jobs, flaw_ids)
    if hits:
        say(f"STOP: LEAK check: {len(hits)} whole-word hit(s); nothing saved, nothing sent:")
        for code, w, ctx in hits[:50]:
            say(f"  - {code}: '{w}' in: ...{ctx}...")
        raise SystemExit(2)
    say(f"[leak check] 0 hits in {len(jobs)} messages | ordinary words inside reviewers' own problems (allowed), messages "
        f"per word: {info or 'none'}")
    text = "".join(json.dumps({"n": j["n"], "code": j["code"], "system": j["system"], "user": j["user"],
                               "user_sha256": sha(j["user"].encode("utf-8"))}, ensure_ascii=False) + "\n" for j in jobs).encode("utf-8")

    if a.dry_run:
        dry_dir.mkdir(parents=True, exist_ok=True)
        with open(saved, "xb") as fh:
            fh.write(text)
        say(f"[saved] {a.run_dir}/dryrun/messages.jsonl sha256 {sha(text)}")
        est = sorted(round((len(j["system"]) + len(j["user"])) / CHARS_PER_TOKEN) for j in jobs)
        say(f"[size] input tokens per message (estimate): min {est[0]}, median {est[len(est) // 2]}, max {est[-1]} | total {sum(est)} | "
            f"most problems in one reply {max(j['n_problems'] for j in jobs)}")
        say("[request settings] " + json.dumps({k: v for k, v in request_body(jobs[0]).items() if k != "messages"}))
        why = endpoint_problem()
        say(f"[endpoints] {'READY (Decart pinned, status 0, free)' if why is None else 'WOULD NOT START: ' + why}")
        key = load_key()
        spend = Spend(key, dry_dir, "dry run")
        spend.check("dry run (no model calls)")
        r = Runner(key, spend, validate, run_dir)
        a_or, b_own = r.daily()
        say(f"[limits] OpenRouter's count {a_or}, own last 24 h {b_own}; the larger one counts, stop at {CFG['daily_stop_at']}")
        return 2 if spend.alarm.is_set() else 0

    if not saved.is_file() or saved.read_bytes() != text:
        raise SystemExit(f"REFUSED: {a.run_dir}/dryrun/messages.jsonl missing or different from the messages built now")
    key = load_key()
    why = endpoint_problem()
    if why:
        say(f"*** NOT STARTED: {why}")
        return 3
    spend = Spend(key, run_dir, "retry round" if a.retry_failed else "main round")
    spend.check("before")
    if spend.alarm.is_set():
        return 2
    r = Runner(key, spend, validate, run_dir, a.max_calls, a.retry_failed)
    if a.retry_failed:
        elig = retry_eligible(r.recs)
        todo = [j for j in jobs if j["code"] in elig]
    else:
        todo = [j for j in jobs if j["code"] not in r.recs]
    say(f"[plan] {'retry round, eligible' if a.retry_failed else 'main round, not yet sent'}: {len(todo)} | replies with a final record: "
        f"{len(r.recs)} | this session at most {a.max_calls if a.max_calls is not None else len(todo)}")
    t = threading.Thread(target=r.run, args=(todo,), daemon=True)
    t.start()
    while t.is_alive():
        t.join(1)
    if not spend.alarm.is_set():
        spend.check("after")
    c = r.count
    say(f"=== summary === stopped: {'ALARM' if spend.alarm.is_set() else r.stopped or 'no, all done'} | replies sent {r.sent}: answered "
        f"{c['ok'] + c['invalid_json']} (invalid JSON {c['invalid_json']}), failed {c['failed']}, retries {r.n_retries} | {spend.moved} | "
        f"results only in {a.run_dir}/calls.jsonl (SEALED)")
    return 2 if spend.alarm.is_set() else 0


if __name__ == "__main__":
    sys.exit(main())
