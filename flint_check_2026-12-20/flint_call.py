"""flint_call.py (2026-12-20): 2-call test of recursive/flint-v1.1:free on DOC-01 (English, then Telugu). Not pilot data.

  python -I -B flint_call.py --run --i-approve

Same request as the intellect-4 2-call test (intellect_check_2026-12-20/), with flint's model id and provider:
  * POST https://openrouter.ai/api/v1/chat/completions with ONLY model, messages, max_tokens 235929 and
    provider {"order": ["recursive"], "allow_fallbacks": false}. No temperature, no response_format, no reasoning.
  * English prompt = the frozen prompt_v2 + marking scheme v2 for DOC-01 (build_prompt.py), sha f490187a...
    Telugu prompt = prompt_v2 with telugu_doc/telugu_doc_1.txt (intellect_call.build_telugu_prompt), sha 5d5f8884...
    Both hashes must equal the intellect test's prompts, or nothing is sent.
  * Telugu is sent only if English came back "ok".
  * Patient 429 rule, per language: up to 5 attempts; after a real 429 (HTTP 429, or code 429 in a 200 body) wait
    max(20 s, Retry-After); if that wait would be over 300 s, stop ("retry_after_too_long"). Any other error,
    an empty reply or the wrong provider stops at once (no retry). After the 5th 429: stop ("rate_limited_after_5").
  * Hard cap: 10 model requests in all. Per-call timeout: run_config.json request_timeout_seconds (1800 s).

Read only, hash pinned BEFORE import: ../intellect_check_2026-12-20/intellect_call.py, intellect_te_retry.py,
intellect_te_patient.py (used: build_telugu_prompt, sha, is_429, wait_for) and, through them,
../pilot5_english_free/run_pilot.py (+ run_config.json; the model entry is added in memory only, removed in finally).

Other requests (no model): 1 public endpoints GET (no key) and 3 spend checks (before, after EN, after TE). The spend
log keeps numbers only (usage, limits, is_free_tier, OpenRouter's free_model_daily_requests numbers), never the label.
Only OPENROUTER_API_KEY is loaded; every printed or saved text passes through the runner's Scrubber.

Daily count: all ':free' attempts in the last 24 h in the earlier attempts files (read only) + this folder; refuses
if that count + 10 > 1000.

Writes ONLY into this folder: prompt_sha256.txt, attempts.jsonl, calls_log.jsonl, spend_checks.jsonl,
<LANG>_raw.json + <LANG>_reply.txt, <LANG>_failed_raw_<n>.json, run_stdout.txt (copy of the screen, command line
only), FLINT_ALARM_STOP.json (only on a spend alarm).
Refuses to start without exactly --run --i-approve, or if calls_log.jsonl, FLINT_ALARM_STOP.json or ALARM_STOP.json
exists here (rev1: run_stdout.txt is no longer in this list; main() creates it before run() checks).
Exit code: 0 both ok, 1 failed / stopped / mismatch, 2 alarm, refused by a check, or no call made.
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CHECK = ROOT / "intellect_check_2026-12-20"
PILOT = ROOT / "pilot5_english_free"
IMPORT_PINS = {
    CHECK / "intellect_call.py": "1e64d737a8b1c9f1299dc9e2de57aaa32450b6e7cd1713f841f2ee013e1923f2",
    CHECK / "intellect_te_retry.py": "13466a56c249b520c3f296150e28b2680223ae119aa72f19be2eed1d8793d104",
    CHECK / "intellect_te_patient.py": "eb7b5c09293f5b0920a6196d9ff815f47d315d7cd6d4b9016c2cc915ee423ba9",
    PILOT / "run_pilot.py": "f4722ac72a1e764167fe136141a17b50cc2f928e74ccef3a662b217f4ef44d43",
}
for _p, _h in IMPORT_PINS.items():                      # checked before any of them is imported
    if hashlib.sha256(_p.read_bytes()).hexdigest() != _h:
        raise SystemExit(f"REFUSED: {_p.name} hash differs; nothing imported")
sys.path.insert(0, str(CHECK))
import intellect_te_patient as TP  # noqa: E402  (read only: is_429, wait_for)
IC, TR, rp = TP.IC, TP.TR, TP.rp

MODEL = "recursive/flint-v1.1:free"
PROVIDER_SLUG, PROVIDER_NAME = "recursive", "Recursive"
MAX_TOKENS = 235929
ENTRY = {"api": "openrouter", "provider_slug": PROVIDER_SLUG, "provider_name": PROVIDER_NAME,
         "max_output_tokens": MAX_TOKENS,
         "_note": "flint_call.py 2026-12-20, in memory only; 235929 = the provider's output limit."}
DOC = "DOC-01"
LANGS = ("EN", "TE")
PROMPT_SHA = {"EN": "f490187ab8b445157726cd2cca5cea2de15469d311f5db88c3d0132eac813d7a",
              "TE": "5d5f8884045f71985b0962427d1d538df3b9782ef3185b09bb966137dc906ca8"}
PINNED = {**IC.PINNED, **IMPORT_PINS}                    # 7 input files of the intellect test + the 4 imported files
MAX_ATTEMPTS = 5                                         # per language
MAX_REQUESTS = 10                                        # model requests in all, a hard stop
MIN_WAIT, MAX_WAIT = TP.MIN_WAIT, TP.MAX_WAIT            # 20 s, 300 s
DAILY_LIMIT = 1000
OTHER_ATTEMPTS = [PILOT / "attempts.jsonl", PILOT / "test" / "attempts.jsonl",
                  CHECK / "attempts.jsonl", CHECK / "te_retry_attempts.jsonl", CHECK / "te_patient_attempts.jsonl",
                  ROOT / "intellect_pilot_2026-12-20" / "attempts.jsonl",
                  ROOT / "judge_2026-12-17" / "judge_pilot_run1" / "attempts.jsonl",
                  ROOT / "judge_2026-12-17" / "practice_run" / "attempts.jsonl",
                  ROOT / "judge_2026-12-17" / "practice_run_2" / "attempts.jsonl",
                  ROOT / "judge_2026-12-17" / "practice_run_3" / "attempts.jsonl",
                  ROOT / "judge_2026-12-17" / "practice_run_4" / "attempts.jsonl"]
F = {"log": "calls_log.jsonl", "attempts": "attempts.jsonl", "spend": "spend_checks.jsonl",
     "prompt": "prompt_sha256.txt", "raw": "{lang}_raw.json", "reply": "{lang}_reply.txt",
     "failed": "{lang}_failed_raw_{n}.json", "alarm": "FLINT_ALARM_STOP.json", "stdout": "run_stdout.txt"}
REFUSE_IF = (F["log"], F["alarm"], "ALARM_STOP.json")   # rev1: run_stdout.txt removed (main() creates it first)
SENT_SETTINGS = {"endpoint": "POST https://openrouter.ai/api/v1/chat/completions", "max_tokens": MAX_TOKENS,
                 "provider": {"order": [PROVIDER_SLUG], "allow_fallbacks": False},
                 "temperature": "not sent", "response_format": "not sent", "reasoning": "not sent"}
NUM = (int, float)


def load_openrouter_key(env_file=ROOT / ".env"):
    """Only OPENROUTER_API_KEY: the environment first, else the one matching line of .env. Nothing else is kept."""
    k = os.environ.get("OPENROUTER_API_KEY", "")
    if not k and Path(env_file).is_file():
        for ln in Path(env_file).read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:export\s+)?OPENROUTER_API_KEY\s*=\s*(.*)\s*$", ln)
            if m:
                k = m.group(1).strip().strip('"').strip("'")
                break
    return {"OPENROUTER_API_KEY": k}


def endpoint_ok(eps):
    if len(eps) != 1:
        return False, f"{len(eps)} endpoints listed, expected 1"
    e = eps[0]; pr = e.get("pricing", {})
    mx = e.get("max_completion_tokens")
    ok = (e.get("provider_name") == PROVIDER_NAME and e.get("status") == 0
          and float(pr.get("prompt", 1)) == 0 and float(pr.get("completion", 1)) == 0
          and isinstance(mx, NUM) and mx >= MAX_TOKENS)
    return ok, (f"provider {e.get('provider_name')!r}, status {e.get('status')}, price "
                f"{pr.get('prompt')}/{pr.get('completion')}, max out {mx}")


def free_attempts_24h(files, now=None):
    now = now or time.time()
    ts = []
    for f in files:
        f = Path(f)
        if not f.is_file():
            continue
        for ln in f.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if str(r.get("model", "")).endswith(":free") and isinstance(r.get("t"), NUM) and r["t"] > now - 86400:
                ts.append(r["t"])
    return sorted(ts)


class FlintStops(rp.Stops):
    """The runner's Stops, but an alarm writes FLINT_ALARM_STOP.json."""
    def alarm(self, reason):
        (self.folder / F["alarm"]).write_text(json.dumps({"at": rp.now_iso(), "reason": reason}, indent=1), encoding="utf-8")
        self.all.set()
        print(f"\n!!! ALARM - STOPPING: {reason}\n!!! Wrote {F['alarm']}.")


class FlintSpend(rp.Spend):
    """The runner's spend check, numbers only (never the label), plus free_model_daily_requests numbers."""
    def check(self, when):
        try:
            d = self.client.key_info()
        except Exception as e:  # noqa: BLE001
            self.stops.alarm(f"could not read OpenRouter spend ({when}): {type(e).__name__}")
            return None
        free = d.get("free_model_daily_requests")
        if isinstance(free, dict):
            free = {k: v for k, v in free.items() if isinstance(v, NUM) and not isinstance(v, bool)}
        elif not isinstance(free, NUM) or isinstance(free, bool):
            free = None
        keep = {k: d.get(k) for k in ("usage", "usage_daily", "usage_weekly", "usage_monthly", "limit",
                                      "limit_remaining", "is_free_tier")}
        keep = {k: v for k, v in keep.items() if v is None or isinstance(v, (bool, int, float))}
        keep["free_model_daily_requests"] = free
        with open(self.file, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": rp.now_iso(), "when": when, **keep}) + "\n")
        u = keep.get("usage")
        print(f"[spend] {when}: usage = {u} (daily {keep.get('usage_daily')}) | free_model_daily_requests {free}")
        if self.baseline is None:
            self.baseline = u
        if u is None or u > 0 or u > self.baseline:
            self.stops.alarm(f"OpenRouter spend is {u} ({when}); must be 0 and not rising")
        return u


def send(keys, scrub, prompt):
    """Same request as intellect_te_retry.send, for flint: header capture on an HTTP error."""
    try:
        resp = rp.http("POST", f"{rp.OR_BASE}/chat/completions",
                       {"Authorization": "Bearer " + keys["OPENROUTER_API_KEY"]},
                       {"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": MAX_TOKENS,
                        "provider": {"order": [PROVIDER_SLUG], "allow_fallbacks": False}},
                       rp.CFG["request_timeout_seconds"])
    except urllib.error.HTTPError as e:
        hdrs = TR.rate_headers(e.headers, scrub)
        try:
            rp.classify_http_error(e, scrub)                 # always raises (keeps the full body in .raw)
        except rp.CallFailed as ce:
            ce.headers = hdrs
            raise
    if "error" in resp and not resp.get("choices"):
        err = resp["error"]; txt = scrub.text(json.dumps(err))[:1500]
        code = err.get("code") if isinstance(err, dict) else None
        if code == 429 or "rate limit" in txt.lower() or "quota" in txt.lower():
            ex = rp.RateLimited("API error: " + txt, raw=resp)
        elif code == 404 or "no endpoints" in txt.lower():
            ex = rp.ProviderDown("API error: " + txt, raw=resp)
        else:
            ex = rp.CallFailed("API error: " + txt, raw=resp)
        ex.headers = {"retry_after_header": None, "rate_limit_headers": {}, "note": "error came in a 200 response"}
        raise ex
    return resp


def run(argv, keys_fn=None, out_dir=HERE, other_attempts=OTHER_ATTEMPTS, sleeper=time.sleep, pinned=None):
    out = Path(out_dir)
    if argv != ["--run", "--i-approve"]:
        raise SystemExit("REFUSED: run with exactly --run --i-approve (no other mode)")
    for f in REFUSE_IF:
        if (out / f).exists():
            raise SystemExit(f"REFUSED: {f} already exists in {out.name}/; this run is never started twice")
    pinned = PINNED if pinned is None else pinned
    bad = [p.name for p, h in pinned.items() if IC.sha(p) != h]
    if bad:
        raise SystemExit(f"REFUSED: pinned file hash differs: {bad}")
    print(f"[files] {len(pinned)} pinned files match")
    rp.guard_free_ids()
    if not MODEL.endswith(":free"):
        raise SystemExit("REFUSED: model id must end in ':free'")
    if MODEL in rp.CFG["models"]:
        raise SystemExit("REFUSED: model already in the runner's settings")
    rp.CFG["models"][MODEL] = ENTRY                          # in memory only; removed in finally
    try:
        return _calls(out, keys_fn or load_openrouter_key, other_attempts, sleeper)
    finally:
        rp.CFG["models"].pop(MODEL, None)


def _calls(out, keys_fn, other_attempts, sleeper):
    ok, why = endpoint_ok(rp.RealClient.endpoints(MODEL))   # public page, no key
    print(f"[endpoints] {MODEL}: {why} -> {'OK' if ok else 'NOT AS EXPECTED'}")
    if not ok:
        print("no call made"); return 2

    prompts = {"EN": rp.load_build_prompt()(DOC), "TE": IC.build_telugu_prompt()}
    psha = {k: rp.sha256_bytes(p.encode("utf-8")) for k, p in prompts.items()}
    for k in LANGS:
        if psha[k] != PROMPT_SHA[k] or "\r" in prompts[k]:
            raise SystemExit(f"REFUSED: {k} prompt hash {psha[k]} is not the intellect test's {PROMPT_SHA[k]}")
    (out / F["prompt"]).write_text(
        "".join(f"{psha[k]}  {k} {DOC} prompt (UTF-8, LF), {len(prompts[k])} characters (same as the intellect test)\n"
                for k in LANGS)
        + "".join(f"{h}  {p.relative_to(ROOT).as_posix()}\n" for p, h in PINNED.items()), encoding="utf-8")
    for k in LANGS:
        print(f"[prompt {k}] {len(prompts[k])} chars, sha256 {psha[k]} (same as the intellect test)")

    earlier = free_attempts_24h(list(other_attempts) + [out / F["attempts"]])
    print(f"[limits] OpenRouter ':free' attempts in the last 24 h (local files): {len(earlier)}/{DAILY_LIMIT}; "
          f"this run adds at most {MAX_REQUESTS}")
    if len(earlier) + MAX_REQUESTS > DAILY_LIMIT:
        print(f"REFUSED: {len(earlier)} + {MAX_REQUESTS} > {DAILY_LIMIT}; no call made"); return 2

    keys = keys_fn()
    if set(keys) != {"OPENROUTER_API_KEY"} or not keys["OPENROUTER_API_KEY"]:
        raise SystemExit("missing OPENROUTER_API_KEY (or other keys passed)")
    scrub = rp.Scrubber(keys.values())
    client = rp.RealClient(keys, scrub)                      # used only for the spend check (key info)
    stops = FlintStops(out)
    lo = rp.CFG["openrouter_limits"]
    lim = rp.Limiter("openrouter", [MODEL], lo["per_minute"], DAILY_LIMIT, out / F["attempts"], sleeper, stops)
    lim.times = sorted(set(lim.times) | set(earlier))        # the daily limit is account-wide
    spend = FlintSpend(client, out, stops)
    spend.file = out / F["spend"]
    spend.check("before")
    if stops.all.is_set():
        return 2

    requests, statuses, stop_reason = 0, {}, None
    for lang in LANGS:
        if stops.all.is_set() or stop_reason:
            break
        if lang == "TE" and statuses.get("EN") != "ok":
            stop_reason = "en_not_ok"; break
        base = {"lang": lang, "doc": DOC, "model_requested": MODEL, "pinned_provider": PROVIDER_NAME,
                "prompt_sha256": psha[lang], "prompt_chars": len(prompts[lang]), "request_settings": SENT_SETTINGS}
        for n in range(1, MAX_ATTEMPTS + 1):
            key = f"FLINT-{lang}-{DOC}|{MODEL}|{n}"
            if requests >= MAX_REQUESTS:
                raise SystemExit(f"hard stop: {MAX_REQUESTS} requests already sent")
            if not lim.acquire(MODEL, key, "first" if n == 1 else "retry"):
                stop_reason = "stopped"; break
            requests += 1
            started, t0 = rp.now_iso(), time.time()
            try:
                resp = send(keys, scrub, prompts[lang])
                info = rp.extract(MODEL, resp)
            except Exception as e:  # noqa: BLE001  log everything; wait only after a real 429
                ended, secs = rp.now_iso(), round(time.time() - t0, 1)
                raw = e.raw if isinstance(e, rp.CallFailed) else None
                status = ("rate_limited" if isinstance(e, rp.RateLimited) else "provider_down" if isinstance(e, rp.ProviderDown)
                          else e.status if isinstance(e, rp.CallFailed) else "failed")
                hdrs = getattr(e, "headers", None) or {"retry_after_header": None, "rate_limit_headers": {}}
                real429 = TP.is_429(e)
                last = n == MAX_ATTEMPTS
                wait = TP.wait_for(hdrs.get("retry_after_header")) if real429 and not last else None
                too_long = wait is not None and wait > MAX_WAIT
                if too_long:
                    stop_reason = "retry_after_too_long"
                elif real429 and last:
                    stop_reason = "rate_limited_after_5"
                elif not real429:
                    stop_reason = "not_a_429"
                raw_name = F["failed"].format(lang=lang, n=n) if raw is not None else None
                if raw is not None:
                    (out / raw_name).write_text(json.dumps(scrub.obj(raw), indent=1, ensure_ascii=False), encoding="utf-8")
                rec = {"key": key, "attempt": n, **base, "status": status, "is_429": real429,
                       "started_at": started, "ended_at": ended, "seconds": secs,
                       "error": scrub.text(f"{type(e).__name__}: {e}"),
                       "error_body_full": scrub.obj(raw) if raw is not None else None, **scrub.obj(hdrs),
                       **(e.reasoning if isinstance(e, rp.CallFailed) else {}), "raw_file": raw_name,
                       **({"retry_after_value": scrub.text(str(hdrs.get("retry_after_header"))),
                           "wait_would_be_seconds": wait} if too_long else {}),
                       "wait_seconds": wait if wait is not None and not too_long else None,
                       "stop_reason": None if wait is not None and not too_long else stop_reason}
                with open(out / F["log"], "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(scrub.obj(rec), ensure_ascii=False) + "\n")
                nxt = (f"wait {wait:.0f}s then attempt {n + 1}" if wait is not None and not too_long
                       else f"stop: {stop_reason}")
                print(scrub.text(f"[{lang} {n}/{MAX_ATTEMPTS}] {status.upper()} after {secs}s | Retry-After "
                                 f"{hdrs.get('retry_after_header')!r} | {rec['error'][:200]} | {nxt}"))
                statuses[lang] = status
                if wait is None or too_long:
                    break
                sleeper(wait)
                continue
            ended, secs = rp.now_iso(), round(time.time() - t0, 1)
            (out / F["raw"].format(lang=lang)).write_text(json.dumps(scrub.obj(resp), indent=1, ensure_ascii=False), encoding="utf-8")
            (out / F["reply"].format(lang=lang)).write_text(scrub.text(info["reply"]), encoding="utf-8")
            match, why = rp.serving_matches(MODEL, info)
            status = "ok" if match else "provider_mismatch"
            if not match:
                stop_reason = "provider_mismatch"
            rec = {"key": key, "attempt": n, **base, "status": status, "started_at": started, "ended_at": ended,
                   "seconds": secs, "retry_after_header": None, "serving": why,
                   **{k: v for k, v in info.items() if k != "reply"},
                   "reply_file": F["reply"].format(lang=lang), "raw_file": F["raw"].format(lang=lang),
                   "stop_reason": stop_reason}
            with open(out / F["log"], "a", encoding="utf-8") as fh:
                fh.write(json.dumps(scrub.obj(rec), ensure_ascii=False) + "\n")
            print(scrub.text(f"[{lang} {n}/{MAX_ATTEMPTS}] {status} {secs}s via {info['provider']} ({info['model_returned']}) | "
                             f"in {info['tokens_in']} out {info.get('tokens_out_visible')} think {info['tokens_thinking']} | "
                             f"finish {info['finish_reason']}"))
            statuses[lang] = status
            break
        if not stops.all.is_set():
            spend.check(f"after {lang}")

    print(f"[done] model requests sent {requests} | " + ", ".join(f"{k} {v}" for k, v in statuses.items())
          + (f" | stop: {stop_reason}" if stop_reason else ""))
    if stops.all.is_set():
        print(f"STOPPED by an alarm (see {F['alarm']})."); return 2
    return 0 if statuses == {"EN": "ok", "TE": "ok"} else 1


class Tee:
    def __init__(self, path, stream):
        self.fh, self.stream = open(path, "x", encoding="utf-8"), stream

    def write(self, s):
        self.stream.write(s); self.fh.write(s); self.fh.flush()
        return len(s)

    def flush(self):
        self.stream.flush(); self.fh.flush()


def main(argv):
    if argv in (["-h"], ["--help"]):
        print(__doc__); return 0
    if argv != ["--run", "--i-approve"]:
        raise SystemExit("REFUSED: run with exactly --run --i-approve (no other mode)")
    for f in REFUSE_IF:
        if (HERE / f).exists():
            raise SystemExit(f"REFUSED: {f} already exists in {HERE.name}/; this run is never started twice")
    sys.stdout = Tee(HERE / F["stdout"], sys.__stdout__)
    print(f"[start] {rp.now_iso()} argv {argv}")
    code = run(argv)
    print(f"[end] {rp.now_iso()} exit {code}")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
