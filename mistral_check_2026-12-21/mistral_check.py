"""mistral_check.py (mistral_check_2026-12-21): does the Mistral key work? Three checks, each run on its own:

  python -I mistral_check.py --check A                      offline: key found? format fine?   (no network)
  python -I mistral_check.py --check B                      GET /v1/models once: HTTP status + names with "nano"
  python -I mistral_check.py --check B2                     GET /v1/models once: HTTP status + count + ALL names
  python -I mistral_check.py --check B3                     GET /v1/models once: count, "nano" names, names new since B2
  python -I mistral_check.py --check C --model <nano name>  ONE call to a nano model, max_tokens 500, no retry

* Key: load_mistral_key() = load_openrouter_key() from ../flint_check_2026-12-20/flint_call.py with only the name
  changed (the environment first, else the one matching line of the key file). Nothing else from the file is kept.
* Every printed line and every log record passes through KeyScrub = the Scrubber of ../pilot5_english_free/run_pilot.py
  (hash-checked before import) + removal of any key piece of 6 or more characters + anything after "Bearer ".
  The key, any part of it and its length are never printed or saved. Only fixed line formats are printed.
* Logs (append only, in this folder): check_A_log.jsonl, check_B_log.jsonl, check_C_log.jsonl. No headers in any log.
* B: refused after a successful run (HTTP 200 + readable list); allowed again after any failure. Every run logged.
* C: refused if check_C_log.jsonl has any earlier run that may have reached the model (a 'started' record is written
  BEFORE sending); a rerun is allowed only if every earlier run was rejected before the model answered (HTTP 400 or
  above, no token counts, no reply). Also refused if NANO_ALLOWLIST is empty, if it holds any name without "nano", or
  if --model is not in it. No temperature and no reasoning_effort are sent (the model's defaults). No retry.
"""
import argparse, datetime as dt, hashlib, importlib.util, json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ENV_FILE = ROOT / ".env"
KEY_NAME = "MISTRAL_API_KEY"
RUN_PILOT = ROOT / "pilot5_english_free" / "run_pilot.py"
RUN_PILOT_SHA = "f4722ac72a1e764167fe136141a17b50cc2f928e74ccef3a662b217f4ef44d43"

BASE = "https://api.mistral.ai/v1"
MODELS_URL = BASE + "/models"
CHAT_URL = BASE + "/chat/completions"
TIMEOUT = 60
MAX_TOKENS = 500
PROMPT = "Reply with the word ready"
NANO_ALLOWLIST = ("mistral-5-nano",)   # exactly one name, added with the user's OK after check B3 (2026-12-21).
LOG_A, LOG_B, LOG_C = "check_A_log.jsonl", "check_B_log.jsonl", "check_C_log.jsonl"
LOG_B2 = "check_B2_log.jsonl"
LOG_B3 = "check_B3_log.jsonl"

P_DUP = "more than one MISTRAL_API_KEY line"
P_EMPTY = "empty value"
P_SPACE = "space before or after the key"
P_QUOTE = "quote marks"
P_BREAK = "line break inside the key (next line looks like the rest of it)"
P_INSIDE = "space inside the key"
P_NONASCII = "non-ASCII character"
P_OTHER = "characters other than letters, digits, - or _"
P_BOM = "file starts with a hidden BOM mark (the key line is not seen)"
LOADER_RE = re.compile(r"\s*(?:export\s+)?MISTRAL_API_KEY\s*=\s*(.*)\s*$")      # the loader's own pattern


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check_pin(path, sha):
    if _sha(path) != sha:
        raise SystemExit(f"STOP: {Path(path).name} hash differs from the pinned value; nothing imported")


check_pin(RUN_PILOT, RUN_PILOT_SHA)                                  # before any of its code runs
_spec = importlib.util.spec_from_file_location("run_pilot_readonly", RUN_PILOT)
rp = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rp)


# ---------------------------------------------------------------- key, scrubbing, output
def load_mistral_key(env_file=ENV_FILE):
    """Only MISTRAL_API_KEY: the environment first, else the one matching line of .env. Nothing else is kept."""
    k = os.environ.get("MISTRAL_API_KEY", "")
    if not k and Path(env_file).is_file():
        for ln in Path(env_file).read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:export\s+)?MISTRAL_API_KEY\s*=\s*(.*)\s*$", ln)
            if m:
                k = m.group(1).strip().strip('"').strip("'")
                break
    return {"MISTRAL_API_KEY": k}


class KeyScrub(rp.Scrubber):
    """pilot5 Scrubber + every piece of a secret that is min_piece (6) characters or longer + 'Bearer <token>'."""
    BEARER = re.compile(r"Bearer\s+[A-Za-z0-9._\-]+")

    def __init__(self, secrets, min_piece=6):
        super().__init__(secrets)
        pieces = set()
        for s in self.secrets:
            for n in range(len(s), min_piece - 1, -1):
                for i in range(len(s) - n + 1):
                    pieces.add(s[i:i + n])
        self.pieces = sorted(pieces, key=len, reverse=True)

    def text(self, s):
        s = super().text(s)
        for p in self.pieces:
            s = s.replace(p, "[REMOVED]")
        return self.BEARER.sub("Bearer [REMOVED]", s)


def sayer(scrub):
    def say(line):
        print(scrub.text(line), flush=True)
    return say


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def read_log(path):
    path = Path(path)
    if not path.is_file():
        return []
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def append_log(path, rec, scrub):
    with open(path, "a", encoding="utf-8") as fh:                     # append only
        fh.write(json.dumps(scrub.obj(rec), ensure_ascii=False) + "\n")


def short(text, n):
    return re.sub(r"[\r\n]+", " ", text)[:n]


def send(opener, req):
    """One attempt. Returns (status or None, body bytes or None, error text or None). Never retries."""
    try:
        with opener(req, timeout=TIMEOUT) as r:
            return r.status, r.read(), None
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        return e.code, body, None
    except Exception as e:                                           # timeout, no connection, ...
        return None, None, f"{type(e).__name__}: {e}"


# ---------------------------------------------------------------- check A (offline)
def _envlike(name):
    n = name.lower()
    return n.startswith(".env") or n in ("env", "env.txt", "_env", "dot.env")


def format_check(env_file=ENV_FILE):
    """Looks at the key line only; returns facts and fixed problem words, never the value."""
    env_file = Path(env_file)
    present = env_file.is_file()
    other = sorted(p.name for p in env_file.parent.iterdir()
                   if p.is_file() and p.name != env_file.name and _envlike(p.name)) if env_file.parent.is_dir() else []
    env_val = os.environ.get(KEY_NAME, "")
    problems, raw, nxt, dup = [], None, "", False
    if env_val:
        raw = env_val
    elif present:
        text = env_file.read_text(encoding="utf-8")
        lines = text.splitlines()
        ms = [(i, m) for i, ln in enumerate(lines) if (m := LOADER_RE.match(ln))]
        if not ms and lines and text.startswith("\ufeff") and LOADER_RE.match(lines[0][1:]):
            problems.append(P_BOM)
        elif ms:
            i, m = ms[0]
            raw, dup = m.group(1), len(ms) > 1
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
    if raw is not None:
        if dup:
            problems.append(P_DUP)
        if raw.strip() == "":
            problems.append(P_EMPTY)
        else:
            if raw != raw.strip():
                problems.append(P_SPACE)
            if '"' in raw or "'" in raw:
                problems.append(P_QUOTE)
            n = nxt.strip()
            if n and "=" not in n and not n.startswith("#") and re.fullmatch(r"[A-Za-z0-9_\-]+", n):
                problems.append(P_BREAK)
            v = raw.strip().strip('"').strip("'")
            if re.search(r"\s", v):
                problems.append(P_INSIDE)
            if any(ord(c) > 127 for c in v):
                problems.append(P_NONASCII)
            elif not re.fullmatch(r"[A-Za-z0-9_\-]+", re.sub(r"\s", "", v)):
                problems.append(P_OTHER)
    return dict(env_present=present, other=other, source="environment" if env_val else ".env", problems=problems)


def run_a(env_file=ENV_FILE, out_dir=HERE):
    fc = format_check(env_file)
    key = load_mistral_key(env_file)[KEY_NAME]
    scrub = KeyScrub([key]); say = sayer(scrub)
    found = bool(key)
    say(f"[A] .env file: {'present' if fc['env_present'] else 'missing'}")
    say(f"[A] other .env-like files: {', '.join(fc['other']) or 'none'}")
    say(f"[A] MISTRAL_API_KEY found: yes (source: {fc['source']})" if found else "[A] MISTRAL_API_KEY found: no")
    if fc["problems"]:
        say("[A] format problem: " + "; ".join(fc["problems"]))
    else:
        say("[A] format: looks fine" if found else "[A] format: not checked (no key line)")
    append_log(Path(out_dir) / LOG_A, dict(t=now(), check="A", env_file_present=fc["env_present"], other_files=fc["other"],
                                           found=found, source=fc["source"] if found else None,
                                           format_problems=fc["problems"]), scrub)
    say(f"[A] logged to {LOG_A}")
    return 0 if found and not fc["problems"] else 1


# ---------------------------------------------------------------- check B (model list, no model call)
def run_b(env_file=ENV_FILE, out_dir=HERE, opener=None):
    opener = opener or urllib.request.urlopen
    log = Path(out_dir) / LOG_B
    key = load_mistral_key(env_file)[KEY_NAME]
    scrub = KeyScrub([key]); say = sayer(scrub)
    rec = dict(t=now(), check="B", url=MODELS_URL)

    def done(code, **kw):
        append_log(log, {**rec, **kw}, scrub); say(f"[B] logged to {LOG_B}")
        return code

    if any(r.get("outcome") == "ok" for r in read_log(log)):
        say("[B] REFUSED: check B already succeeded (see check_B_log.jsonl); not sent again")
        return done(2, outcome="refused")
    if not key:
        say("[B] STOP: MISTRAL_API_KEY not found; nothing sent")
        return done(1, outcome="no_key")
    say("[B] request: GET https://api.mistral.ai/v1/models (no body)")
    req = urllib.request.Request(MODELS_URL, headers={"Authorization": f"Bearer {key}", "Accept": "application/json"}, method="GET")
    t0 = time.monotonic()
    status, body, err = send(opener, req)
    secs = round(time.monotonic() - t0, 2)
    if status is None:
        say("[B] HTTP status: none (no response)")
        e = short(scrub.text(err), 300); say(f"[B] error (scrubbed): {e}")
        say("[B] STOP: check B failed; a rerun is allowed")
        return done(1, outcome="no_response", http_status=None, error=e, seconds=secs)
    say(f"[B] HTTP status: {status}")
    if status != 200:
        e = short(scrub.text(body.decode("utf-8", "replace")), 300); say(f"[B] error (scrubbed): {e}")
        say("[B] STOP: check B failed; a rerun is allowed")
        return done(1, outcome="http_error", http_status=status, error=e, seconds=secs)
    try:
        data = json.loads(body.decode("utf-8"))["data"]
        ids = [d["id"] for d in data]
        if not all(isinstance(i, str) for i in ids):
            raise ValueError
    except Exception:
        say("[B] error (scrubbed): reply is not a readable model list")
        say("[B] STOP: check B failed; a rerun is allowed")
        return done(1, outcome="bad_json", http_status=status, seconds=secs)
    nano = sorted({i for i in ids if "nano" in i.lower()})
    say(f"[B] models in list: {len(ids)}")
    say(f'[B] names containing "nano": {", ".join(nano) or "none"}')
    return done(0, outcome="ok", http_status=status, n_models=len(ids), nano_names=nano, seconds=secs)


# ---------------------------------------------------------------- check B2 (full name list, no model call)
def safe_name(s, n=120):
    """One printable ASCII line: control characters -> '?', non-ASCII -> backslash escapes, cut to n characters."""
    s = re.sub(r"[\x00-\x1f\x7f]", "?", s)
    return s.encode("ascii", "backslashreplace").decode("ascii")[:n]


def run_b2(env_file=ENV_FILE, out_dir=HERE, opener=None):
    """Same single GET as check B; prints only status, count and every model name (the id used to call it), sorted.
    Separate log; refused after a success, allowed after a failure. Never touches the allowlist."""
    opener = opener or urllib.request.urlopen
    log = Path(out_dir) / LOG_B2
    key = load_mistral_key(env_file)[KEY_NAME]
    scrub = KeyScrub([key]); say = sayer(scrub)
    rec = dict(t=now(), check="B2", url=MODELS_URL)

    def done(code, **kw):
        append_log(log, {**rec, **kw}, scrub); say(f"[B2] logged to {LOG_B2}")
        return code

    if any(r.get("outcome") == "ok" for r in read_log(log)):
        say("[B2] REFUSED: check B2 already succeeded (see check_B2_log.jsonl); not sent again")
        return done(2, outcome="refused")
    if not key:
        say("[B2] STOP: MISTRAL_API_KEY not found; nothing sent")
        return done(1, outcome="no_key")
    say("[B2] request: GET https://api.mistral.ai/v1/models (no body)")
    req = urllib.request.Request(MODELS_URL, headers={"Authorization": f"Bearer {key}", "Accept": "application/json"}, method="GET")
    t0 = time.monotonic()
    status, body, err = send(opener, req)
    secs = round(time.monotonic() - t0, 2)
    if status is None:
        say("[B2] HTTP status: none (no response)")
        e = short(scrub.text(err), 300); say(f"[B2] error (scrubbed): {e}")
        say("[B2] STOP: check B2 failed; a rerun is allowed")
        return done(1, outcome="no_response", http_status=None, seconds=secs)
    say(f"[B2] HTTP status: {status}")
    if status != 200:
        e = short(scrub.text(body.decode("utf-8", "replace")), 300); say(f"[B2] error (scrubbed): {e}")
        say("[B2] STOP: check B2 failed; a rerun is allowed")
        return done(1, outcome="http_error", http_status=status, seconds=secs)
    try:
        ids = [d["id"] for d in json.loads(body.decode("utf-8"))["data"]]
        if not all(isinstance(i, str) for i in ids):
            raise ValueError
    except Exception:
        say("[B2] error (scrubbed): reply is not a readable model list")
        say("[B2] STOP: check B2 failed; a rerun is allowed")
        return done(1, outcome="bad_json", http_status=status, seconds=secs)
    names = sorted(safe_name(scrub.text(i)) for i in ids)
    say(f"[B2] models in list: {len(names)}")
    for n in names:
        say(f"[B2] name: {n}")
    if not names:
        say("[B2] names: none")
    return done(0, outcome="ok", http_status=status, n_models=len(names), names=names, seconds=secs)


# ---------------------------------------------------------------- check B3 (nano names + what changed since B2)
def run_b3(env_file=ENV_FILE, out_dir=HERE, opener=None):
    """Same single GET as B2; prints only status, count, names containing "nano", and names not in the latest
    successful B2 record (read only). Own log; refused after a success, allowed after a failure. No model call."""
    opener = opener or urllib.request.urlopen
    log = Path(out_dir) / LOG_B3
    key = load_mistral_key(env_file)[KEY_NAME]
    scrub = KeyScrub([key]); say = sayer(scrub)
    rec = dict(t=now(), check="B3", url=MODELS_URL)

    def done(code, **kw):
        append_log(log, {**rec, **kw}, scrub); say(f"[B3] logged to {LOG_B3}")
        return code

    if any(r.get("outcome") == "ok" for r in read_log(log)):
        say("[B3] REFUSED: check B3 already succeeded (see check_B3_log.jsonl); not sent again")
        return done(2, outcome="refused")
    if not key:
        say("[B3] STOP: MISTRAL_API_KEY not found; nothing sent")
        return done(1, outcome="no_key")
    say("[B3] request: GET https://api.mistral.ai/v1/models (no body)")
    req = urllib.request.Request(MODELS_URL, headers={"Authorization": f"Bearer {key}", "Accept": "application/json"}, method="GET")
    t0 = time.monotonic()
    status, body, err = send(opener, req)
    secs = round(time.monotonic() - t0, 2)
    if status is None:
        say("[B3] HTTP status: none (no response)")
        e = short(scrub.text(err), 300); say(f"[B3] error (scrubbed): {e}")
        say("[B3] STOP: check B3 failed; a rerun is allowed")
        return done(1, outcome="no_response", http_status=None, seconds=secs)
    say(f"[B3] HTTP status: {status}")
    if status != 200:
        e = short(scrub.text(body.decode("utf-8", "replace")), 300); say(f"[B3] error (scrubbed): {e}")
        say("[B3] STOP: check B3 failed; a rerun is allowed")
        return done(1, outcome="http_error", http_status=status, seconds=secs)
    try:
        ids = [d["id"] for d in json.loads(body.decode("utf-8"))["data"]]
        if not all(isinstance(i, str) for i in ids):
            raise ValueError
    except Exception:
        say("[B3] error (scrubbed): reply is not a readable model list")
        say("[B3] STOP: check B3 failed; a rerun is allowed")
        return done(1, outcome="bad_json", http_status=status, seconds=secs)
    names = sorted(safe_name(scrub.text(i)) for i in ids)
    nano = sorted({n for n in names if "nano" in n.lower()})
    say(f"[B3] models in list: {len(names)}")
    for n in nano:
        say(f"[B3] nano name: {n}")
    if not nano:
        say("[B3] nano names: none")
    b2_ok = [r for r in read_log(Path(out_dir) / LOG_B2) if r.get("outcome") == "ok" and isinstance(r.get("names"), list)]
    if not b2_ok:
        say("[B3] B2 log: not found (no successful B2 run); no comparison")
        return done(0, outcome="ok", http_status=status, n_models=len(names), nano_names=nano, b2_log_found=False,
                    n_new=None, new_names=None, seconds=secs)
    new = sorted(set(names) - set(b2_ok[-1]["names"]))
    say(f"[B3] names not in the B2 log: {len(new)}")
    for n in new:
        say(f"[B3] new name: {n}")
    return done(0, outcome="ok", http_status=status, n_models=len(names), nano_names=nano, b2_log_found=True,
                n_new=len(new), new_names=new, seconds=secs)


# ---------------------------------------------------------------- check C (one tiny call, nano only)
ANSWER_KEYS = ("usage", "reply", "reasoning_tokens", "model_returned", "prompt_tokens", "completion_tokens", "total_tokens")


def c_rerun_allowed(records):
    """True if there is no earlier run, or if EVERY earlier run was rejected before the model answered: each result is
    an http_error with HTTP status 400 or above and holds no token counts and no reply, and every 'started' has a
    result. Any other record (ok, no_response, bad_reply, unknown) -> False."""
    starts = results = 0
    for r in records:
        ev = r.get("event")
        if ev == "started":
            starts += 1
        elif ev == "result":
            results += 1
            st = r.get("http_status")
            if not (r.get("outcome") == "http_error" and isinstance(st, int) and not isinstance(st, bool) and st >= 400):
                return False
            if any(r.get(k) not in (None, "", {}, []) for k in ANSWER_KEYS):
                return False
        elif ev != "rerun_allowed":
            return False
    return starts == results


def run_c(model, env_file=ENV_FILE, out_dir=HERE, opener=None, allowlist=None):
    opener = opener or urllib.request.urlopen
    allow = NANO_ALLOWLIST if allowlist is None else tuple(allowlist)
    log = Path(out_dir) / LOG_C
    say0 = sayer(KeyScrub([]))
    earlier = read_log(log)
    if not c_rerun_allowed(earlier):
        say0("[C] REFUSED: check_C_log.jsonl has an earlier run that may have reached the model; check C is not run again; nothing sent"); return 2
    if not allow:
        say0("[C] REFUSED: the allowlist is empty; nothing sent"); return 2
    if any("nano" not in a.lower() for a in allow):
        say0('[C] REFUSED: the allowlist has a name without "nano"; nothing sent'); return 2
    if model not in allow:
        say0(f"[C] REFUSED: {model} is not in the allowlist; nothing sent"); return 2
    key = load_mistral_key(env_file)[KEY_NAME]
    scrub = KeyScrub([key]); say = sayer(scrub)
    if not key:
        say("[C] STOP: MISTRAL_API_KEY not found; nothing sent"); return 1
    if earlier:
        say("[C] note: rerun allowed: every earlier run was rejected before the model answered (HTTP 400 or above, no tokens, no reply)")
        append_log(log, dict(t=now(), event="rerun_allowed", check="C", earlier_runs=sum(r.get("event") == "result" for r in earlier),
                             note="rerun allowed because every earlier run was rejected before the model answered "
                                  "(HTTP 400 or above, no token counts, no reply)"), scrub)
    say(f"[C] model: {model} (in allowlist)")
    say("[C] request: POST https://api.mistral.ai/v1/chat/completions, max_tokens 500, one attempt, no retry")
    body = {"model": model, "messages": [{"role": "user", "content": PROMPT}], "max_tokens": MAX_TOKENS}
    append_log(log, dict(t=now(), event="started", check="C", url=CHAT_URL, model=model, max_tokens=MAX_TOKENS), scrub)
    req = urllib.request.Request(CHAT_URL, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "Accept": "application/json"})
    t0 = time.monotonic()
    status, resp, err = send(opener, req)
    secs = round(time.monotonic() - t0, 2)

    def done(code, **kw):
        append_log(log, dict(t=now(), event="result", check="C", seconds=secs, **kw), scrub); say(f"[C] logged to {LOG_C}")
        return code

    if status is None:
        say("[C] HTTP status: none (no response)")
        e = short(scrub.text(err), 300); say(f"[C] error (scrubbed): {e}")
        say("[C] STOP: check C failed; no retry")
        return done(1, outcome="no_response", http_status=None, error=e)
    say(f"[C] HTTP status: {status}")
    if status != 200:
        e = short(scrub.text(resp.decode("utf-8", "replace")), 300); say(f"[C] error (scrubbed): {e}")
        say("[C] STOP: check C failed; no retry")
        return done(1, outcome="http_error", http_status=status, error=e)
    try:
        j = json.loads(resp.decode("utf-8"))
        usage = j.get("usage") or {}
        reply = j["choices"][0]["message"]["content"]
        returned = j.get("model")
        finish = j["choices"][0].get("finish_reason")
    except Exception:
        say("[C] error (scrubbed): reply is not readable")
        say("[C] STOP: check C failed; no retry")
        return done(1, outcome="bad_reply", http_status=status)
    cost = j.get("cost", usage.get("cost"))
    cost_txt = "not in response" if cost is None else json.dumps(cost)
    finish_txt = "not in response" if finish is None else str(finish)
    rt = usage.get("reasoning_tokens")
    if rt is None:
        rt = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
    rt = "not in response" if rt is None else rt
    say(f"[C] model returned: {returned}")
    if returned != model:
        say("[C] note: model returned differs from the one requested")
    say(f"[C] finish_reason: {finish_txt}")
    say(f"[C] tokens prompt/completion/total: {usage.get('prompt_tokens')}/{usage.get('completion_tokens')}/{usage.get('total_tokens')}")
    say(f"[C] seconds: {secs:.2f}")
    say(f"[C] reply: {short(scrub.text(str(reply)), 200)}")
    say(f"[C] cost: {cost_txt}")
    return done(0, outcome="ok", http_status=status, model_returned=returned, usage=usage,
                reply=scrub.text(str(reply)), cost=cost_txt, finish_reason=finish_txt, reasoning_tokens=rt)


# ---------------------------------------------------------------- command line
def main(argv=None, env_file=ENV_FILE, out_dir=HERE, opener=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", required=True, choices=["A", "B", "B2", "B3", "C"])
    ap.add_argument("--model")
    a = ap.parse_args(argv)
    say0 = sayer(KeyScrub([]))
    if a.model and a.check != "C":
        say0("REFUSED: --model is only for check C"); return 2
    if a.check == "C" and not a.model:
        say0("REFUSED: --model is required for check C"); return 2
    if a.check == "A":
        return run_a(env_file, out_dir)
    if a.check == "B":
        return run_b(env_file, out_dir, opener)
    if a.check == "B2":
        return run_b2(env_file, out_dir, opener)
    if a.check == "B3":
        return run_b3(env_file, out_dir, opener)
    return run_c(a.model, env_file, out_dir, opener)


if __name__ == "__main__":
    sys.exit(main())
