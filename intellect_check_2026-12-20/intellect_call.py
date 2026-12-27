"""intellect_call.py (2026-12-20): a 2-call test of prime-intellect/intellect-4:free on OpenRouter. Not pilot data.

  python -I intellect_call.py --run --i-approve

Calls (at most 2 requests in total; one attempt each; no retry; no wait after a 429):
  1. EN: DOC-01, prompt = build_prompt.build_prompt("DOC-01") (the pilot's own function; prompt_v2.txt, LF).
  2. TE: DOC-01 in Telugu, prompt = prompt_v2.txt with its one [document] replaced by telugu_doc/telugu_doc_1.txt,
     CRLF -> LF, nothing else changed (the same construction as names_check_2026-12-14/names_call.py).
     Sent only if call 1 ended "ok".

Request (both calls): POST https://openrouter.ai/api/v1/chat/completions with model, one user message,
max_tokens 131072 and provider {"order": ["primeintellect"], "allow_fallbacks": false}. Nothing else is sent:
no temperature, no response_format / structured output, no reasoning settings (model defaults apply).

Guards:
  * pinned input files (hashes below) must match, or nothing runs. The pilot runner is imported read only;
    run_pilot.py and run_config.json are not changed: the model's entry is added to the runner's settings in
    memory only, after the runner's own guard_free_ids() has passed, and removed again at the end.
  * the public endpoints page must show exactly 1 endpoint: PrimeIntellect, price 0/0, status 0; else no call.
  * OpenRouter spend (key usage) read before and after each call; must be 0 and not rising, else ALARM_STOP.json
    and stop (the runner's Spend guard).
  * every reply must come from PrimeIntellect and name the requested model (the runner's serving_matches()),
    else status provider_mismatch and stop.
  * every attempt is written to attempts.jsonl before it is sent; OpenRouter attempts of the last 24 h in the
    pilot's attempts files are counted (read only) against the per-minute / per-day limits.
  * refuses to start if calls_log.jsonl or ALARM_STOP.json already exists here (never sends a call twice).
Keys come from the environment or ../.env through the runner's load_keys(); held in memory, sent only in the
request header, never printed or saved (the runner's Scrubber removes them from everything written).

Writes only in this folder: prompt_sha256.txt, attempts.jsonl, calls_log.jsonl (with wall-clock start, end and
seconds per call), spend_checks.jsonl, EN_raw.json / EN_reply.txt, TE_raw.json / TE_reply.txt,
EN_failed_raw.json / TE_failed_raw.json (only if a call fails), ALARM_STOP.json (only on an alarm).
Exit code: 0 both calls ok, 1 stopped after a failed call or mismatch, 2 alarm or refused.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PILOT = ROOT / "pilot5_english_free"
sys.dont_write_bytecode = True                 # write nothing into pilot5_english_free/ or study_config/
sys.path.insert(0, str(PILOT))
import run_pilot as rp  # noqa: E402  (read only)

MODEL = "prime-intellect/intellect-4:free"
ENTRY = {"api": "openrouter", "provider_slug": "primeintellect", "provider_name": "PrimeIntellect",
         "max_output_tokens": 131072,
         "_note": "intellect_call.py 2026-12-20, in memory only; 131072 = the provider's output limit."}
DOC = "DOC-01"
TEMPLATE = ROOT / "corpus_main" / "study_config" / "prompt_v2.txt"
TELUGU = ROOT / "telugu_doc" / "telugu_doc_1.txt"
PINNED = {
    PILOT / "run_pilot.py": "f4722ac72a1e764167fe136141a17b50cc2f928e74ccef3a662b217f4ef44d43",
    PILOT / "run_config.json": "07f9e17c83b0b7786748b4a30ec47279e1995d0e353e1f5c006366ca8e7b5534",
    TEMPLATE: "c1c9d8cca6365190c794bb91d85a74701698d6ecddccd750fba99b9308238110",
    ROOT / "corpus_main" / "study_config" / "marking_scheme_v2.txt": "70eed6ed253edf0b4068fdbbbaaff0264183de6d76c891338f295343d75a6ca8",
    ROOT / "corpus_main" / "study_config" / "build_prompt.py": "59eb6dc319bbefa68232c06d99edc8dd3695df9a547689782973b8d585313b80",
    ROOT / "corpus_main" / "flaw_build" / "flawed" / DOC / "document.txt": "ca32275e916667595ca2e6f7cbb5aa7bd0202f90f356bd114aaffd354ba67d5c",
    TELUGU: "0bc7999487fefa5408e0d1ada6d0f939e8b06cea0bd2deb808ae541c98598e7f",
}
OTHER_ATTEMPTS = [PILOT / "attempts.jsonl", PILOT / "test" / "attempts.jsonl"]
MAX_SENDS = 2
SENT_SETTINGS = {"endpoint": "POST https://openrouter.ai/api/v1/chat/completions", "max_tokens": 131072,
                 "provider": {"order": ["primeintellect"], "allow_fallbacks": False},
                 "temperature": "not sent", "response_format": "not sent", "reasoning": "not sent"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build_telugu_prompt():
    """Copied from names_check_2026-12-14/names_call.py (unchanged logic)."""
    template = TEMPLATE.read_bytes().decode("utf-8")
    if template.count("[document]") != 1 or "\r" in template:
        raise SystemExit("prompt_v2.txt must hold exactly one [document] and be LF only")
    doc = TELUGU.read_bytes().decode("utf-8")
    if "[document]" in doc:
        raise SystemExit("Telugu text contains [document]")
    doc = doc.replace("\r\n", "\n")
    if "\r" in doc:
        raise SystemExit("lone carriage return in the Telugu text; not changing it")
    return template.replace("[document]", doc, 1)


def endpoint_ok(eps):
    if len(eps) != 1:
        return False, f"{len(eps)} endpoints listed, expected 1"
    e = eps[0]; pr = e.get("pricing", {})
    ok = (e.get("provider_name") == "PrimeIntellect" and e.get("status") == 0
          and float(pr.get("prompt", 1)) == 0 and float(pr.get("completion", 1)) == 0)
    return ok, (f"provider {e.get('provider_name')!r}, status {e.get('status')}, price "
                f"{pr.get('prompt')}/{pr.get('completion')}, max out {e.get('max_completion_tokens')}")


def run(argv, keys_fn=None, out_dir=HERE, other_attempts=OTHER_ATTEMPTS, sleeper=time.sleep):
    out = Path(out_dir)
    if argv != ["--run", "--i-approve"]:
        raise SystemExit("REFUSED: run with exactly --run --i-approve (no other mode)")
    for f in ("calls_log.jsonl", "ALARM_STOP.json"):
        if (out / f).exists():
            raise SystemExit(f"REFUSED: {f} already exists in {out.name}/; calls are never sent twice")
    bad = [p.name for p, h in PINNED.items() if sha(p) != h]
    if bad:
        raise SystemExit(f"REFUSED: pinned file hash differs: {bad}")
    print(f"[files] {len(PINNED)} pinned files match")

    rp.guard_free_ids()                                    # the runner's own check, on the unchanged 3-model config
    if not MODEL.endswith(":free") or MODEL in rp.CFG["models"]:
        raise SystemExit("REFUSED: model id must end in ':free' and not already be in the runner's settings")
    rp.CFG["models"][MODEL] = ENTRY                        # in memory only; removed in finally
    try:
        return _calls(out, keys_fn or rp.load_keys, other_attempts, sleeper)
    finally:
        rp.CFG["models"].pop(MODEL, None)


def _calls(out, keys_fn, other_attempts, sleeper):
    ok, why = endpoint_ok(rp.RealClient.endpoints(MODEL))  # public page, no key
    print(f"[endpoints] {MODEL}: {why} -> {'OK' if ok else 'NOT AS EXPECTED'}")
    if not ok:
        print("no call made"); return 2

    prompts = {"EN": rp.load_build_prompt()(DOC), "TE": build_telugu_prompt()}
    for k, p in prompts.items():
        if "\r" in p or "Target market and customers" not in p or "Strategy and growth plans" not in p \
                or "Customers and market" in p or "Strategy and outlook" in p:
            raise SystemExit(f"{k} prompt is not the renamed LF prompt; refusing")
    psha = {k: rp.sha256_bytes(p.encode("utf-8")) for k, p in prompts.items()}
    (out / "prompt_sha256.txt").write_text(
        "".join(f"{psha[k]}  {k} {DOC} prompt (UTF-8, LF), {len(prompts[k])} characters\n" for k in prompts)
        + "".join(f"{h}  {p.relative_to(ROOT).as_posix()}\n" for p, h in PINNED.items()), encoding="utf-8")
    for k in prompts:
        print(f"[prompt {k}] {len(prompts[k])} chars, sha256 {psha[k]}")

    keys = keys_fn()
    if not keys.get("OPENROUTER_API_KEY"):
        raise SystemExit("missing OPENROUTER_API_KEY")
    scrub = rp.Scrubber(keys.values())
    client = rp.RealClient(keys, scrub)
    stops = rp.Stops(out)
    lo = rp.CFG["openrouter_limits"]
    or_models = [m for m, c in rp.CFG["models"].items() if c["api"] == "openrouter"]
    lim = rp.Limiter("openrouter", or_models, lo["per_minute"], lo["per_day"], out / "attempts.jsonl", sleeper, stops)
    for f in other_attempts:                               # read only
        if Path(f).is_file():
            lim.times += [r["t"] for r in map(json.loads, Path(f).read_text(encoding="utf-8").splitlines())
                          if r.get("model") in lim.models and r["t"] > time.time() - 86400]
    lim.times.sort()
    print(f"[limits] OpenRouter attempts in the last 24 h incl. pilot files: {lim.counts()[1]}/{lo['per_day']} "
          f"(per minute {lo['per_minute']})")
    spend = rp.Spend(client, out, stops)
    spend.check("before")
    if stops.all.is_set():
        return 2

    sends, statuses = 0, {}
    for lang in ("EN", "TE"):
        if stops.all.is_set():
            break
        if lang == "TE" and statuses.get("EN") != "ok":
            break
        key = f"INTELLECT-{lang}-{DOC}|{MODEL}|1"
        base = {"key": key, "lang": lang, "doc": DOC, "model_requested": MODEL, "pinned_provider": "PrimeIntellect",
                "prompt_sha256": psha[lang], "prompt_chars": len(prompts[lang]), "request_settings": SENT_SETTINGS}
        if sends >= MAX_SENDS:
            raise SystemExit("hard stop: 2 requests already sent")
        if not lim.acquire(MODEL, key, "first"):
            break
        sends += 1
        started, t0 = rp.now_iso(), time.time()
        try:
            resp = client.send(MODEL, prompts[lang])
            info = rp.extract(MODEL, resp)
        except Exception as e:  # noqa: BLE001  one attempt only: log and stop
            ended, secs = rp.now_iso(), round(time.time() - t0, 1)
            raw = e.raw if isinstance(e, rp.CallFailed) else None
            status = ("rate_limited" if isinstance(e, rp.RateLimited) else "provider_down" if isinstance(e, rp.ProviderDown)
                      else e.status if isinstance(e, rp.CallFailed) else "failed")
            if raw is not None:
                (out / f"{lang}_failed_raw.json").write_text(json.dumps(scrub.obj(raw), indent=1, ensure_ascii=False), encoding="utf-8")
            rec = {**base, "status": status, "started_at": started, "ended_at": ended, "seconds": secs,
                   "error": scrub.text(f"{type(e).__name__}: {e}")[:1500],
                   **(e.reasoning if isinstance(e, rp.CallFailed) else {}),
                   "raw_file": f"{lang}_failed_raw.json" if raw is not None else None}
            with open(out / "calls_log.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            statuses[lang] = status
            print(f"[{lang}] {status.upper()} after {secs}s: {rec['error'][:200]}; stopping (no retry)")
            if not stops.all.is_set():
                spend.check(f"after {lang}")
            break
        ended, secs = rp.now_iso(), round(time.time() - t0, 1)
        (out / f"{lang}_raw.json").write_text(json.dumps(scrub.obj(resp), indent=1, ensure_ascii=False), encoding="utf-8")
        (out / f"{lang}_reply.txt").write_text(info["reply"], encoding="utf-8")
        match, why = rp.serving_matches(MODEL, info)
        status = "ok" if match else "provider_mismatch"
        rec = {**base, "status": status, "started_at": started, "ended_at": ended, "seconds": secs, "serving": why,
               **{k: v for k, v in info.items() if k != "reply"},
               "reply_file": f"{lang}_reply.txt", "raw_file": f"{lang}_raw.json"}
        with open(out / "calls_log.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(scrub.obj(rec), ensure_ascii=False) + "\n")
        statuses[lang] = status
        print(f"[{lang}] {status} {secs}s via {info['provider']} ({info['model_returned']}) | in {info['tokens_in']} "
              f"out {info.get('tokens_out_visible')} think {info['tokens_thinking']} | finish {info['finish_reason']}")
        spend.check(f"after {lang}")
        if not match:
            print(f"[{lang}] PROVIDER MISMATCH: {why}; stopping")
            break

    print(f"[done] requests sent {sends} | " + ", ".join(f"{k} {v}" for k, v in statuses.items()))
    if stops.all.is_set():
        print("STOPPED FOR GOOD by an alarm (see ALARM_STOP.json)."); return 2
    return 0 if statuses == {"EN": "ok", "TE": "ok"} else 1


if __name__ == "__main__":
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(__doc__); sys.exit(0)
    sys.exit(run(sys.argv[1:]))
