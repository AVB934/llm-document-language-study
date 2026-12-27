"""intellect_te_patient.py (2026-12-20): patient Telugu retry of the intellect_call.py test. Not pilot data.

  python -I -B intellect_te_patient.py --run --i-approve

The request is the same as intellect_te_retry.py's (imported read only; its send() is used unchanged): Telugu DOC-01
to prime-intellect/intellect-4:free, prompt sha 5d5f8884..., max_tokens 131072, provider {"order": ["primeintellect"],
"allow_fallbacks": false}; no temperature, no response_format, no reasoning settings. The same guards: pinned file
hashes (now intellect_te_retry.py too), guard_free_ids(), model entry in memory only, the endpoints page check
(1 endpoint, PrimeIntellect, price 0/0, status 0), the runner's Spend check, serving_matches().

The only changes:
  * up to 5 attempts, one at a time (MAX_ATTEMPTS = 5; a hard stop, no more under any path)
  * after a 429, wait max(20 s, Retry-After) before the next attempt (Retry-After read as seconds; missing or
    not a number -> 20 s); if that wait would be over 300 s, do not wait: stop, log "retry_after_too_long"
    with the value, exit 1
  * stop at the first success, or on any error that is not a 429 (a 429 = HTTP status 429, or error code 429
    inside a 200 body; a "rate limit"/"quota" text under another status counts as NOT a 429 and stops)
  * every attempt logged in te_patient_calls_log.jsonl: attempt no., start, end, seconds, status, Retry-After,
    the wait chosen, full error body (key removed), rate-limit headers
  * spend read before the first attempt and after the last; must be 0 and not rising

Writes ONLY these new files in this folder (no earlier file is opened for writing):
  te_patient_prompt_sha256.txt, te_patient_attempts.jsonl, te_patient_calls_log.jsonl, te_patient_spend_checks.jsonl,
  TE_patient_failed_raw_<n>.json (one per failed attempt with a body), TE_patient_raw.json + TE_patient_reply.txt
  (reply), TE_PATIENT_ALARM_STOP.json (only on a spend alarm).
Refuses to start without exactly --run --i-approve, or if te_patient_calls_log.jsonl, TE_PATIENT_ALARM_STOP.json,
TE_RETRY_ALARM_STOP.json or ALARM_STOP.json exists here.
Exit code: 0 ok, 1 failed / still 429 after 5 / mismatch, 2 alarm or no call made.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import intellect_te_retry as TR  # noqa: E402  (read only: send(), pins, prompt hash)
IC, rp = TR.IC, TR.rp

MODEL, DOC = IC.MODEL, IC.DOC
MAX_ATTEMPTS = 5
MIN_WAIT = 20.0
MAX_WAIT = 300.0
PINNED = {**TR.PINNED, HERE / "intellect_te_retry.py": "13466a56c249b520c3f296150e28b2680223ae119aa72f19be2eed1d8793d104"}
OTHER_ATTEMPTS = TR.OTHER_ATTEMPTS + [HERE / "te_retry_attempts.jsonl"]
F = {"log": "te_patient_calls_log.jsonl", "attempts": "te_patient_attempts.jsonl",
     "spend": "te_patient_spend_checks.jsonl", "prompt": "te_patient_prompt_sha256.txt", "raw": "TE_patient_raw.json",
     "reply": "TE_patient_reply.txt", "failed": "TE_patient_failed_raw_{n}.json", "alarm": "TE_PATIENT_ALARM_STOP.json"}
REFUSE_IF = (F["log"], F["alarm"], "TE_RETRY_ALARM_STOP.json", "ALARM_STOP.json")


class PatientStops(rp.Stops):
    """The runner's Stops, but an alarm writes TE_PATIENT_ALARM_STOP.json (not ALARM_STOP.json)."""
    def alarm(self, reason):
        (self.folder / F["alarm"]).write_text(json.dumps({"at": rp.now_iso(), "reason": reason}, indent=1), encoding="utf-8")
        self.all.set()
        print(f"\n!!! ALARM - STOPPING: {reason}\n!!! Wrote {F['alarm']}.")


def is_429(e):
    """True only for a real 429: HTTP status 429, or error code 429 in a 200 body."""
    if not isinstance(e, rp.RateLimited):
        return False
    raw = e.raw if isinstance(e.raw, dict) else {}
    if raw.get("http_status") == 429:
        return True
    err = raw.get("error")
    return "http_status" not in raw and isinstance(err, dict) and err.get("code") == 429


def wait_for(retry_after_text):
    """max(20 s, Retry-After seconds); a missing or non-numeric Retry-After counts as 0."""
    try:
        ra = float(retry_after_text)
    except (TypeError, ValueError):
        ra = 0.0
    if ra != ra or ra < 0:          # NaN or negative
        ra = 0.0
    return max(MIN_WAIT, ra)


def run(argv, keys_fn=None, out_dir=HERE, other_attempts=OTHER_ATTEMPTS, sleeper=time.sleep):
    out = Path(out_dir)
    if argv != ["--run", "--i-approve"]:
        raise SystemExit("REFUSED: run with exactly --run --i-approve (no other mode)")
    for f in REFUSE_IF:
        if (out / f).exists():
            raise SystemExit(f"REFUSED: {f} already exists in {out.name}/; this run is never started twice")
    bad = [p.name for p, h in PINNED.items() if IC.sha(p) != h]
    if bad:
        raise SystemExit(f"REFUSED: pinned file hash differs: {bad}")
    print(f"[files] {len(PINNED)} pinned files match")
    rp.guard_free_ids()
    if MODEL in rp.CFG["models"]:
        raise SystemExit("REFUSED: model already in the runner's settings")
    rp.CFG["models"][MODEL] = IC.ENTRY                       # in memory only; removed in finally
    try:
        return _calls(out, keys_fn or rp.load_keys, other_attempts, sleeper)
    finally:
        rp.CFG["models"].pop(MODEL, None)


def _calls(out, keys_fn, other_attempts, sleeper):
    ok, why = IC.endpoint_ok(rp.RealClient.endpoints(MODEL))
    print(f"[endpoints] {MODEL}: {why} -> {'OK' if ok else 'NOT AS EXPECTED'}")
    if not ok:
        print("no call made"); return 2
    prompt = IC.build_telugu_prompt()
    psha = rp.sha256_bytes(prompt.encode("utf-8"))
    if psha != TR.TE_PROMPT_SHA or "\r" in prompt:
        raise SystemExit(f"REFUSED: Telugu prompt hash {psha} is not the earlier TE prompt {TR.TE_PROMPT_SHA}")
    (out / F["prompt"]).write_text(f"{psha}  TE {DOC} prompt (UTF-8, LF), {len(prompt)} characters (same as the first run)\n"
                                   + "".join(f"{h}  {p.relative_to(IC.ROOT).as_posix()}\n" for p, h in PINNED.items()),
                                   encoding="utf-8")
    print(f"[prompt TE] {len(prompt)} chars, sha256 {psha} (same as the first run)")

    keys = keys_fn()
    if not keys.get("OPENROUTER_API_KEY"):
        raise SystemExit("missing OPENROUTER_API_KEY")
    scrub = rp.Scrubber(keys.values())
    client = rp.RealClient(keys, scrub)                      # used only for the spend check (key info)
    stops = PatientStops(out)
    lo = rp.CFG["openrouter_limits"]
    or_models = [m for m, c in rp.CFG["models"].items() if c["api"] == "openrouter"]
    lim = rp.Limiter("openrouter", or_models, lo["per_minute"], lo["per_day"], out / F["attempts"], sleeper, stops)
    for f in other_attempts:                                 # read only
        if Path(f).is_file():
            lim.times += [r["t"] for r in map(json.loads, Path(f).read_text(encoding="utf-8").splitlines())
                          if r.get("model") in lim.models and r["t"] > time.time() - 86400]
    lim.times.sort()
    print(f"[limits] OpenRouter attempts in the last 24 h incl. earlier files: {lim.counts()[1]}/{lo['per_day']}")
    spend = rp.Spend(client, out, stops)
    spend.file = out / F["spend"]                            # new file name; no earlier spend file is touched
    spend.check("before")
    if stops.all.is_set():
        return 2

    base = {"lang": "TE", "doc": DOC, "model_requested": MODEL, "pinned_provider": "PrimeIntellect",
            "prompt_sha256": psha, "prompt_chars": len(prompt), "request_settings": IC.SENT_SETTINGS}
    result = 1
    for n in range(1, MAX_ATTEMPTS + 1):
        key = f"INTELLECT-TE-PATIENT-{DOC}|{MODEL}|{n}"
        if not lim.acquire(MODEL, key, "first" if n == 1 else "retry"):
            result = 2; break
        started, t0 = rp.now_iso(), time.time()
        try:
            resp = TR.send(keys, scrub, prompt)
            info = rp.extract(MODEL, resp)
        except Exception as e:  # noqa: BLE001  log everything; wait only after a real 429
            ended, secs = rp.now_iso(), round(time.time() - t0, 1)
            raw = e.raw if isinstance(e, rp.CallFailed) else None
            status = ("rate_limited" if isinstance(e, rp.RateLimited) else "provider_down" if isinstance(e, rp.ProviderDown)
                      else e.status if isinstance(e, rp.CallFailed) else "failed")
            hdrs = getattr(e, "headers", None) or {"retry_after_header": None, "rate_limit_headers": {}}
            real429 = is_429(e)
            last = n == MAX_ATTEMPTS
            wait = wait_for(hdrs.get("retry_after_header")) if real429 and not last else None
            too_long = wait is not None and wait > MAX_WAIT
            raw_name = F["failed"].format(n=n) if raw is not None else None
            if raw is not None:
                (out / raw_name).write_text(json.dumps(scrub.obj(raw), indent=1, ensure_ascii=False), encoding="utf-8")
            rec = {"key": key, "attempt": n, **base, "status": status, "is_429": real429,
                   "started_at": started, "ended_at": ended, "error_at": ended, "seconds": secs,
                   "error": scrub.text(f"{type(e).__name__}: {e}"),
                   "error_body_full": scrub.obj(raw) if raw is not None else None, **hdrs,
                   **(e.reasoning if isinstance(e, rp.CallFailed) else {}), "raw_file": raw_name,
                   **({"stop_reason": "retry_after_too_long", "retry_after_value": hdrs.get("retry_after_header"),
                       "wait_would_be_seconds": wait} if too_long else {}),
                   "next": (f"stop: retry_after_too_long ({hdrs.get('retry_after_header')!r} s > {MAX_WAIT:.0f} s)" if too_long
                            else f"wait {wait:.0f}s then attempt {n + 1}" if wait is not None
                            else f"stop: {MAX_ATTEMPTS} attempts used" if real429 else "stop: not a 429")}
            with open(out / F["log"], "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"[TE patient {n}/{MAX_ATTEMPTS}] {status.upper()} after {secs}s | Retry-After "
                  f"{rec['retry_after_header']!r} | {rec['error'][:200]} | {rec['next']}")
            if wait is None or too_long:
                result = 1; break
            sleeper(wait)
            continue
        ended, secs = rp.now_iso(), round(time.time() - t0, 1)
        (out / F["raw"]).write_text(json.dumps(scrub.obj(resp), indent=1, ensure_ascii=False), encoding="utf-8")
        (out / F["reply"]).write_text(info["reply"], encoding="utf-8")
        match, why = rp.serving_matches(MODEL, info)
        status = "ok" if match else "provider_mismatch"
        rec = {"key": key, "attempt": n, **base, "status": status, "started_at": started, "ended_at": ended,
               "seconds": secs, "retry_after_header": None, "serving": why, **{k: v for k, v in info.items() if k != "reply"},
               "reply_file": F["reply"], "raw_file": F["raw"], "next": "stop: reply received"}
        with open(out / F["log"], "a", encoding="utf-8") as fh:
            fh.write(json.dumps(scrub.obj(rec), ensure_ascii=False) + "\n")
        print(f"[TE patient {n}/{MAX_ATTEMPTS}] {status} {secs}s via {info['provider']} ({info['model_returned']}) | "
              f"in {info['tokens_in']} out {info.get('tokens_out_visible')} think {info['tokens_thinking']} | "
              f"finish {info['finish_reason']}")
        result = 0 if match else 1
        break
    if not stops.all.is_set():
        spend.check("after last attempt")
    return 2 if stops.all.is_set() else result


if __name__ == "__main__":
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(__doc__); sys.exit(0)
    sys.exit(run(sys.argv[1:]))
