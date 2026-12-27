"""intellect_te_retry.py (2026-12-20): Telugu-only retry of the intellect_call.py test. ONE call. Not pilot data.

  python -I -B intellect_te_retry.py --run --i-approve

The call: Telugu DOC-01 to prime-intellect/intellect-4:free, the same prompt as intellect_call.py's TE call (built
by its own build_telugu_prompt(); the prompt hash must equal the earlier TE prompt 5d5f8884...) and the same request:
model, one user message, max_tokens 131072, provider {"order": ["primeintellect"], "allow_fallbacks": false}.
No temperature, no response_format, no reasoning settings. One attempt; no retry, no wait after a 429.

Guards (same as intellect_call.py): pinned file hashes (intellect_call.py included); the runner's guard_free_ids()
on its unchanged settings, then the model entry added in memory only and removed at the end; the public endpoints
page must show 1 endpoint, PrimeIntellect, price 0/0, status 0; spend read before and after (must be 0 and not
rising, the runner's Spend check); the reply must come from PrimeIntellect (the runner's serving_matches()).
Every attempt is written to te_retry_attempts.jsonl before it is sent; OpenRouter attempts of the last 24 h in the
pilot's attempts files and in this folder's attempts.jsonl are counted, read only.

On an HTTP error the full error body (key removed), the time, the Retry-After header (raw text, or null) and any
rate-limit headers are logged. The request goes through the runner's own http() and the error through the runner's
own classify_http_error(); only the header capture is added here.

Writes ONLY these new files in this folder (no earlier file is opened for writing):
  te_retry_prompt_sha256.txt, te_retry_attempts.jsonl, te_retry_calls_log.jsonl, te_retry_spend_checks.jsonl,
  TE_retry_raw.json + TE_retry_reply.txt (reply) or TE_retry_failed_raw.json (failure),
  TE_RETRY_ALARM_STOP.json (only on a spend alarm).
Refuses to start if te_retry_calls_log.jsonl, TE_RETRY_ALARM_STOP.json or ALARM_STOP.json exists here.
Exit code: 0 ok, 1 failed or mismatch, 2 alarm or no call made.
"""
import hashlib
import json
import sys
import time
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import intellect_call as IC  # noqa: E402  (read only: prompt builder, pins, endpoint check)
rp = IC.rp

MODEL, DOC = IC.MODEL, IC.DOC
TE_PROMPT_SHA = "5d5f8884045f71985b0962427d1d538df3b9782ef3185b09bb966137dc906ca8"   # the TE prompt of the first run
PINNED = {**IC.PINNED, HERE / "intellect_call.py": "1e64d737a8b1c9f1299dc9e2de57aaa32450b6e7cd1713f841f2ee013e1923f2"}
OTHER_ATTEMPTS = IC.OTHER_ATTEMPTS + [HERE / "attempts.jsonl"]
F = {"log": "te_retry_calls_log.jsonl", "attempts": "te_retry_attempts.jsonl", "spend": "te_retry_spend_checks.jsonl",
     "prompt": "te_retry_prompt_sha256.txt", "raw": "TE_retry_raw.json", "reply": "TE_retry_reply.txt",
     "failed": "TE_retry_failed_raw.json", "alarm": "TE_RETRY_ALARM_STOP.json"}


class RetryStops(rp.Stops):
    """The runner's Stops, but an alarm writes TE_RETRY_ALARM_STOP.json (not ALARM_STOP.json)."""
    def alarm(self, reason):
        (self.folder / F["alarm"]).write_text(json.dumps({"at": rp.now_iso(), "reason": reason}, indent=1), encoding="utf-8")
        self.all.set()
        print(f"\n!!! ALARM - STOPPING: {reason}\n!!! Wrote {F['alarm']}.")


def rate_headers(headers, scrub):
    items = list(headers.items()) if headers is not None else []
    ra = next((v for k, v in items if k.lower() == "retry-after"), None)
    rl = {k: scrub.text(v) for k, v in items if "ratelimit" in k.lower() or "rate-limit" in k.lower()}
    return {"retry_after_header": scrub.text(ra) if ra is not None else None, "rate_limit_headers": rl}


def send(keys, scrub, prompt):
    """Same request as rp.RealClient.send for an OpenRouter model, plus header capture on an HTTP error."""
    m = rp.CFG["models"][MODEL]
    try:
        resp = rp.http("POST", f"{rp.OR_BASE}/chat/completions",
                       {"Authorization": "Bearer " + keys["OPENROUTER_API_KEY"]},
                       {"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": m["max_output_tokens"],
                        "provider": {"order": [m["provider_slug"]], "allow_fallbacks": False}},
                       rp.CFG["request_timeout_seconds"])
    except urllib.error.HTTPError as e:
        hdrs = rate_headers(e.headers, scrub)
        try:
            rp.classify_http_error(e, scrub)                 # always raises (keeps the full body in .raw)
        except rp.CallFailed as ce:
            ce.headers = hdrs
            raise
    if "error" in resp and not resp.get("choices"):          # same handling as rp.RealClient.send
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


def run(argv, keys_fn=None, out_dir=HERE, other_attempts=OTHER_ATTEMPTS, sleeper=time.sleep):
    out = Path(out_dir)
    if argv != ["--run", "--i-approve"]:
        raise SystemExit("REFUSED: run with exactly --run --i-approve (no other mode)")
    for f in (F["log"], F["alarm"], "ALARM_STOP.json"):
        if (out / f).exists():
            raise SystemExit(f"REFUSED: {f} already exists in {out.name}/; the retry is never sent twice")
    bad = [p.name for p, h in PINNED.items() if IC.sha(p) != h]
    if bad:
        raise SystemExit(f"REFUSED: pinned file hash differs: {bad}")
    print(f"[files] {len(PINNED)} pinned files match")
    rp.guard_free_ids()
    if MODEL in rp.CFG["models"]:
        raise SystemExit("REFUSED: model already in the runner's settings")
    rp.CFG["models"][MODEL] = IC.ENTRY                       # in memory only; removed in finally
    try:
        return _call(out, keys_fn or rp.load_keys, other_attempts, sleeper)
    finally:
        rp.CFG["models"].pop(MODEL, None)


def _call(out, keys_fn, other_attempts, sleeper):
    ok, why = IC.endpoint_ok(rp.RealClient.endpoints(MODEL))
    print(f"[endpoints] {MODEL}: {why} -> {'OK' if ok else 'NOT AS EXPECTED'}")
    if not ok:
        print("no call made"); return 2
    prompt = IC.build_telugu_prompt()
    psha = rp.sha256_bytes(prompt.encode("utf-8"))
    if psha != TE_PROMPT_SHA or "\r" in prompt:
        raise SystemExit(f"REFUSED: Telugu prompt hash {psha} is not the earlier TE prompt {TE_PROMPT_SHA}")
    (out / F["prompt"]).write_text(f"{psha}  TE {DOC} prompt (UTF-8, LF), {len(prompt)} characters (same as the first run)\n"
                                   + "".join(f"{h}  {p.relative_to(IC.ROOT).as_posix()}\n" for p, h in PINNED.items()),
                                   encoding="utf-8")
    print(f"[prompt TE] {len(prompt)} chars, sha256 {psha} (same as the first run)")

    keys = keys_fn()
    if not keys.get("OPENROUTER_API_KEY"):
        raise SystemExit("missing OPENROUTER_API_KEY")
    scrub = rp.Scrubber(keys.values())
    client = rp.RealClient(keys, scrub)                      # used only for the spend check (key info)
    stops = RetryStops(out)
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
    spend.file = out / F["spend"]                            # new file name; spend_checks.jsonl is not touched
    spend.check("before")
    if stops.all.is_set():
        return 2

    key = f"INTELLECT-TE-RETRY-{DOC}|{MODEL}|1"
    base = {"key": key, "lang": "TE", "doc": DOC, "model_requested": MODEL, "pinned_provider": "PrimeIntellect",
            "prompt_sha256": psha, "prompt_chars": len(prompt), "request_settings": IC.SENT_SETTINGS}
    if not lim.acquire(MODEL, key, "first"):
        return 2
    started, t0 = rp.now_iso(), time.time()
    try:
        resp = send(keys, scrub, prompt)
        info = rp.extract(MODEL, resp)
    except Exception as e:  # noqa: BLE001  one attempt only: log everything and stop
        ended, secs = rp.now_iso(), round(time.time() - t0, 1)
        raw = e.raw if isinstance(e, rp.CallFailed) else None
        status = ("rate_limited" if isinstance(e, rp.RateLimited) else "provider_down" if isinstance(e, rp.ProviderDown)
                  else e.status if isinstance(e, rp.CallFailed) else "failed")
        if raw is not None:
            (out / F["failed"]).write_text(json.dumps(scrub.obj(raw), indent=1, ensure_ascii=False), encoding="utf-8")
        rec = {**base, "status": status, "started_at": started, "ended_at": ended, "error_at": ended, "seconds": secs,
               "error": scrub.text(f"{type(e).__name__}: {e}"),
               "error_body_full": scrub.obj(raw) if raw is not None else None,
               **(getattr(e, "headers", None) or {"retry_after_header": None, "rate_limit_headers": {}}),
               **(e.reasoning if isinstance(e, rp.CallFailed) else {}),
               "raw_file": F["failed"] if raw is not None else None}
        with open(out / F["log"], "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"[TE retry] {status.upper()} after {secs}s | Retry-After {rec['retry_after_header']!r} | "
              f"{rec['error'][:200]}; stopping (no retry)")
        if not stops.all.is_set():
            spend.check("after TE retry")
        return 2 if stops.all.is_set() else 1
    ended, secs = rp.now_iso(), round(time.time() - t0, 1)
    (out / F["raw"]).write_text(json.dumps(scrub.obj(resp), indent=1, ensure_ascii=False), encoding="utf-8")
    (out / F["reply"]).write_text(info["reply"], encoding="utf-8")
    match, why = rp.serving_matches(MODEL, info)
    status = "ok" if match else "provider_mismatch"
    rec = {**base, "status": status, "started_at": started, "ended_at": ended, "seconds": secs, "serving": why,
           **{k: v for k, v in info.items() if k != "reply"}, "reply_file": F["reply"], "raw_file": F["raw"]}
    with open(out / F["log"], "a", encoding="utf-8") as fh:
        fh.write(json.dumps(scrub.obj(rec), ensure_ascii=False) + "\n")
    print(f"[TE retry] {status} {secs}s via {info['provider']} ({info['model_returned']}) | in {info['tokens_in']} "
          f"out {info.get('tokens_out_visible')} think {info['tokens_thinking']} | finish {info['finish_reason']}")
    spend.check("after TE retry")
    if stops.all.is_set():
        return 2
    return 0 if match else 1


if __name__ == "__main__":
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(__doc__); sys.exit(0)
    sys.exit(run(sys.argv[1:]))
