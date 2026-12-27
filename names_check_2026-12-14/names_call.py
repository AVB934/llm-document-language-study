"""names_call.py (2026-12-14): check of the renamed criteria on DOC-01. 6 calls: 3 English + 3 Telugu, one per
model, free only. Not pilot data. Run once; a call that already has a line in calls_log.jsonl is never sent again.

Prompts (both built from the CURRENT corpus_main/study_config/prompt_v2.txt, with the new criterion names):
  * English: build_prompt.build_prompt("DOC-01"), the same function the pilot runner uses.
  * Telugu:  the template with its one [document] replaced by telugu_doc/telugu_doc_1.txt, CRLF -> LF, nothing
             else changed (the same construction as telugu_check_2026-12-14/telugu_call.py).

Guards are the pilot runner's own code, imported read-only from ../pilot5_english_free/run_pilot.py:
  * OpenRouter ids must end in ":free"; spend (/api/v1/key usage) read before, after every OpenRouter call, and
    at the end; it must be 0 and not rising, or everything stops (ALARM_STOP.json).
  * answer key hash 6badb819... checked at start and before every call; if it differs, everything stops.
  * pinned providers (Nvidia, Meta) with allow_fallbacks=false; the reply's provider (Google: model version)
    must match, or that model gets no further calls here.
  * same max output tokens as the pilot; defaults for everything else.
  * rate limits: rate_limits.json (Gemini) and the OpenRouter limits. Attempts in the last 24 h from the pilot
    runner (attempts.jsonl, test/attempts.jsonl) and the Telugu check (attempts.jsonl) are counted, read only;
    every attempt made here is written to attempts.jsonl in this folder before it is sent.
  * failure or empty reply: retry once (raw response kept for each failed attempt, key removed); if it still
    fails, log it (status "empty" / "failed" / "provider_down" / "rate_limited_stop") and CARRY ON with the
    next call (user's rule for this check). Only spend and key-hash alarms stop everything.
Keys come from the environment or ../.env, stay in memory, go only in request headers, never saved.

Writes in this folder: calls_log.jsonl, attempts.jsonl, spend_checks.jsonl, prompt_sha256.txt,
<lang>_<model>_raw.json, <lang>_<model>_reply.txt, <lang>_<model>_attempt<N>_raw.json, run_stdout.txt (via shell).
"""
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PILOT = ROOT / "pilot5_english_free"
sys.dont_write_bytecode = True                 # write nothing into pilot5_english_free/ or study_config/
sys.path.insert(0, str(PILOT))
import run_pilot as rp  # noqa: E402  (read only)

TEMPLATE = ROOT / "corpus_main" / "study_config" / "prompt_v2.txt"
SCHEME = ROOT / "corpus_main" / "study_config" / "marking_scheme_v2.txt"
TELUGU = ROOT / "telugu_doc" / "telugu_doc_1.txt"
MODELS = list(rp.CFG["models"])
OTHER_ATTEMPTS = [PILOT / "attempts.jsonl", PILOT / "test" / "attempts.jsonl",
                  ROOT / "telugu_check_2026-12-14" / "attempts.jsonl"]


def build_telugu_prompt():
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


def log_line(rec):
    with open(HERE / "calls_log.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        fh.flush()


def main():
    rp.guard_free_ids()
    stops = rp.Stops(HERE)
    if (HERE / "ALARM_STOP.json").is_file():
        raise SystemExit("ALARM_STOP.json exists here; refusing")
    ok, h = rp.key_hash_ok()
    print(f"[key] answer key sha256 {h} -> {'MATCHES' if ok else 'DIFFERENT'}")
    if not ok:
        stops.alarm(f"answer key hash is {h}"); sys.exit(2)

    prompts = {"EN": rp.load_build_prompt()("DOC-01"), "TE": build_telugu_prompt()}
    psha = {k: rp.sha256_bytes(p.encode("utf-8")) for k, p in prompts.items()}
    for k, p in prompts.items():
        if "\r" in p or "Target market and customers" not in p or "Strategy and growth plans" not in p \
                or "Customers and market" in p or "Strategy and outlook" in p:
            raise SystemExit(f"{k} prompt is not the renamed LF prompt; refusing")
    files = {"prompt_v2.txt": rp.sha256_file(TEMPLATE), "marking_scheme_v2.txt": rp.sha256_file(SCHEME),
             "telugu_doc_1.txt": rp.sha256_file(TELUGU)}
    (HERE / "prompt_sha256.txt").write_text(
        f"{psha['EN']}  English DOC-01 prompt (UTF-8, LF), {len(prompts['EN'])} characters\n"
        f"{psha['TE']}  Telugu DOC-01 prompt (UTF-8, LF), {len(prompts['TE'])} characters\n"
        f"{files['prompt_v2.txt']}  corpus_main/study_config/prompt_v2.txt\n"
        f"{files['marking_scheme_v2.txt']}  corpus_main/study_config/marking_scheme_v2.txt\n"
        f"{files['telugu_doc_1.txt']}  telugu_doc/telugu_doc_1.txt (as on disk, CRLF)\n", encoding="utf-8")
    for k in prompts:
        print(f"[prompt {k}] {len(prompts[k])} chars, sha256 {psha[k]}")

    keys = rp.load_keys()
    if not keys["OPENROUTER_API_KEY"] or not keys["GEMINI_API_KEY"]:
        raise SystemExit("missing a key")
    scrub = rp.Scrubber(keys.values())
    client = rp.RealClient(keys, scrub)
    _, rpm_g, rpd_g = rp.gemini_limits(required=True)
    lo = rp.CFG["openrouter_limits"]
    att = HERE / "attempts.jsonl"
    lim_or = rp.Limiter("openrouter", [m for m in MODELS if rp.CFG["models"][m]["api"] == "openrouter"],
                        lo["per_minute"], lo["per_day"], att, time.sleep, stops)
    lim_g = rp.Limiter("gemini", ["gemini-3.5-flash-lite"], rpm_g, rpd_g, att, time.sleep, stops)
    for lim in (lim_or, lim_g):            # count other folders' attempts too (read only)
        for f in OTHER_ATTEMPTS:
            if f.is_file():
                lim.times += [r["t"] for r in map(json.loads, f.read_text(encoding="utf-8").splitlines())
                              if r.get("model") in lim.models and r["t"] > time.time() - 86400]
    print(f"[limits] used in last 24h incl. other folders: OpenRouter {lim_or.counts()[1]}/{lo['per_day']}, "
          f"Gemini {lim_g.counts()[1]}/{rpd_g}")

    rp.check_endpoints(stops)
    spend = rp.Spend(client, HERE, stops)
    spend.check("before")
    if stops.all.is_set():
        sys.exit(2)

    logged = set()
    if (HERE / "calls_log.jsonl").is_file():
        logged = {json.loads(l)["key"] for l in (HERE / "calls_log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    for lang in ("EN", "TE"):
        for model in MODELS:
            key = f"NAMES-{lang}-DOC-01|{model}|1"
            if key in logged:
                print(f"[{lang} {model}] already logged; not sent again"); continue
            if stops.all.is_set():
                break
            if stops.stopped(model):
                print(f"[{lang} {model}] not run: {stops.models.get(model)}"); continue
            prompt = prompts[lang]
            tag = lang + "_" + re.sub(r"[^A-Za-z0-9.-]+", "_", model)
            api = rp.CFG["models"][model]["api"]
            lim = lim_g if api == "google" else lim_or
            tries, rl_waits, errors, failed_attempts = 0, 0, [], []
            base = {"key": key, "lang": lang, "doc": "DOC-01", "model_requested": model, "prompt_sha256": psha[lang],
                    "prompt_chars": len(prompt), **{f"{k}_sha256": v for k, v in files.items()}}

            def keep(e, t0):
                raw = e.raw if isinstance(e, rp.CallFailed) else None
                n = len(list(HERE.glob(f"{tag}_attempt*_raw.json"))) + 1
                fname = f"{tag}_attempt{n}_raw.json"
                if raw is not None:
                    (HERE / fname).write_text(json.dumps(scrub.obj(raw), indent=1, ensure_ascii=False), encoding="utf-8")
                failed_attempts.append({"at": rp.now_iso(), "seconds": round(time.time() - t0, 1),
                                        "kind": e.status if isinstance(e, rp.CallFailed) else "failed",
                                        "error": scrub.text(f"{type(e).__name__}: {e}")[:600],
                                        **(e.reasoning if isinstance(e, rp.CallFailed) else {}),
                                        "raw_response": scrub.obj(raw) if raw is not None else None,
                                        "raw_file": fname if raw is not None else None,
                                        "raw_note": None if raw is not None else "no response body received"})
            while True:
                ok, kh = rp.key_hash_ok()
                if not ok:
                    stops.alarm(f"answer key hash changed to {kh}"); break
                if not lim.acquire(model, key, "retry" if tries or rl_waits else "first"):
                    break
                started, t0 = rp.now_iso(), time.time()
                try:
                    resp = client.send(model, prompt)
                    info = rp.extract(model, resp)
                except rp.RateLimited as e:
                    rl_waits += 1; errors.append(scrub.text(str(e))[:400]); keep(e, t0)
                    if rl_waits > rp.CFG["max_rate_limit_waits_per_call"]:
                        log_line({**base, "status": "rate_limited_stop", "at": rp.now_iso(), "errors": errors,
                                  "failed_attempts": failed_attempts})
                        stops.stop_model(model, "still rate-limited"); break
                    wait = e.retry_after or min(30 * 2 ** (rl_waits - 1), 900)
                    print(f"[{lang} {model}] rate limit; waiting {wait:.0f}s, same model"); time.sleep(wait); continue
                except rp.ProviderDown as e:
                    errors.append(scrub.text(str(e))[:400]); keep(e, t0)
                    log_line({**base, "status": "provider_down", "at": rp.now_iso(), "errors": errors,
                              "failed_attempts": failed_attempts})
                    print(f"[{lang} {model}] pinned provider down; logged, carrying on")
                    stops.stop_model(model, "pinned provider down: " + scrub.text(str(e))[:300]); break
                except Exception as e:  # noqa: BLE001
                    tries += 1; errors.append(scrub.text(f"{type(e).__name__}: {e}")[:600]); keep(e, t0)
                    if tries < 2:
                        print(f"[{lang} {model}] failed ({errors[-1][:120]}); retrying once"); time.sleep(20); continue
                    final = "empty" if failed_attempts[-1]["kind"] == "empty" else "failed"
                    log_line({**base, "status": final, "at": rp.now_iso(), "errors": errors,
                              "failed_attempts": failed_attempts})
                    print(f"[{lang} {model}] FAILED twice (status {final}); logged, carrying on with the next call")
                    break
                secs = round(time.time() - t0, 1)
                (HERE / f"{tag}_raw.json").write_text(json.dumps(scrub.obj(resp), indent=1, ensure_ascii=False), encoding="utf-8")
                (HERE / f"{tag}_reply.txt").write_text(info["reply"], encoding="utf-8")
                match, why = rp.serving_matches(model, info)
                log_line({**base, "status": "ok" if match else "provider_mismatch", "started_at": started,
                          "at": rp.now_iso(), "seconds": secs, "tries": tries + 1, "rate_limit_waits": rl_waits,
                          "errors": errors, "failed_attempts": failed_attempts, "answer_key_sha256": kh,
                          "max_output_tokens": rp.CFG["models"][model]["max_output_tokens"],
                          **{k: v for k, v in info.items() if k != "reply"},
                          "reply_file": f"{tag}_reply.txt", "raw_file": f"{tag}_raw.json"})
                if not match:
                    stops.stop_model(model, "provider/version does not match the pin: " + why)
                    print(f"[{lang} {model}] PROVIDER MISMATCH: {why}")
                else:
                    print(f"[{lang} {model}] ok {secs}s via {info['provider']} ({info['model_returned']}) | in "
                          f"{info['tokens_in']} out {info.get('tokens_out_visible')} think {info['tokens_thinking']} | "
                          f"finish {info['finish_reason']}")
                break
            if api == "openrouter" and not stops.all.is_set():
                spend.check(f"after {lang} {model}")

    if not stops.all.is_set():
        spend.check("after")
    print("stopped models:", stops.models or "none")
    if stops.all.is_set():
        print("STOPPED FOR GOOD by an alarm."); sys.exit(2)


if __name__ == "__main__":
    main()
