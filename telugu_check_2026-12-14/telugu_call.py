"""telugu_call.py (2026-12-14): Telugu check on DOC-01. ONE call per model (3 calls), free only. Not pilot data.

The prompt is study_config/prompt_v2.txt with its one [document] placeholder replaced by
telugu_doc/telugu_doc_1.txt (UTF-8). CRLF is turned into LF (as for the English prompts); the Telugu text
is not changed in any other way. Both input files are read only.

Guards and settings are the pilot runner's own code, imported read-only from ../pilot5_english_free/run_pilot.py:
  * OpenRouter ids must end in ":free"; spend (/api/v1/key usage) read before and after, must be 0.
  * answer key hash must be 6badb819...; pinned providers (Nvidia, Meta) with allow_fallbacks=false, and the
    reply's provider must match; flash-lite must return exactly gemini-3.5-flash-lite.
  * same max output tokens as the English test; defaults for everything else (thinking not changed).
  * rate limits: rate_limits.json (Gemini) and the OpenRouter limits. Attempts made by the pilot runner
    (pilot5_english_free/attempts.jsonl and test/attempts.jsonl, read only) are counted, and every attempt
    made here is written to attempts.jsonl in this folder before it is sent.
  * one retry on failure; if a call still fails, stop and report. 429: wait (Retry-After or back-off).
Keys come from the environment or ../.env, stay in memory, go only in request headers, never saved.

Writes in this folder: calls_log.jsonl, attempts.jsonl, spend_checks.jsonl, <model>_raw.json, <model>_reply.txt,
prompt_sha256.txt.

Change 2026-12-14 (after the first run): a model that already has an "ok" line in calls_log.jsonl is skipped,
so it is never called twice. Every failed or empty attempt now keeps its raw API response or error body
(key removed) in the log line under "failed_attempts" and in <model>_attempt<N>_raw.json, with the length of
any reasoning text returned in a separate field and whether the reply was empty while reasoning was not.
A model whose last try was empty is logged with status "empty".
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
TELUGU = ROOT / "telugu_doc" / "telugu_doc_1.txt"
MODELS = list(rp.CFG["models"])                # the same three models, same caps


def build_telugu_prompt():
    template = TEMPLATE.read_bytes().decode("utf-8")
    if template.count("[document]") != 1:
        raise SystemExit("prompt_v2.txt must hold exactly one [document]")
    if "\r" in template:
        raise SystemExit("prompt_v2.txt has a carriage return; expected LF only")
    doc = TELUGU.read_bytes().decode("utf-8")
    if "[document]" in doc:
        raise SystemExit("Telugu text contains [document]")
    doc = doc.replace("\r\n", "\n")
    if "\r" in doc:
        raise SystemExit("lone carriage return in the Telugu text; not changing it")
    prompt = template.replace("[document]", doc, 1)
    return prompt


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

    prompt = build_telugu_prompt()
    p_sha = rp.sha256_bytes(prompt.encode("utf-8"))
    (HERE / "prompt_sha256.txt").write_text(
        f"{p_sha}  final Telugu prompt for DOC-01 (UTF-8, LF), {len(prompt)} characters\n"
        f"{rp.sha256_file(TEMPLATE)}  corpus_main/study_config/prompt_v2.txt\n"
        f"{rp.sha256_file(TELUGU)}  telugu_doc/telugu_doc_1.txt (as on disk, CRLF)\n", encoding="utf-8")
    print(f"[prompt] {len(prompt)} chars, sha256 {p_sha}")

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
    for lim in (lim_or, lim_g):            # count the pilot runner's attempts too (read only)
        for f in (PILOT / "attempts.jsonl", PILOT / "test" / "attempts.jsonl"):
            if f.is_file():
                lim.times += [r["t"] for r in map(json.loads, f.read_text(encoding="utf-8").splitlines())
                              if r.get("model") in lim.models and r["t"] > time.time() - 86400]
    print(f"[limits] used in last 24h incl. pilot runner: OpenRouter {lim_or.counts()[1]}/{lo['per_day']}, "
          f"Gemini {lim_g.counts()[1]}/{rpd_g}")

    rp.check_endpoints(stops)
    spend = rp.Spend(client, HERE, stops)
    spend.check("before")
    if stops.all.is_set():
        sys.exit(2)

    done = set()
    if (HERE / "calls_log.jsonl").is_file():
        done = {json.loads(l)["model_requested"] for l in (HERE / "calls_log.jsonl").read_text(encoding="utf-8").splitlines()
                if l.strip() and json.loads(l).get("status") == "ok"}
    failed_stop = False
    for model in MODELS:
        if model in done:
            print(f"[{model}] already has a saved reply; not called again")
            continue
        if stops.stopped(model):
            print(f"[{model}] not run: {stops.models.get(model, 'alarm')}")
            continue
        key = f"TELUGU-DOC-01|{model}|1"
        tag = re.sub(r"[^A-Za-z0-9.-]+", "_", model)
        lim = lim_g if rp.CFG["models"][model]["api"] == "google" else lim_or
        tries, rl_waits, errors, failed_attempts = 0, 0, [], []

        def keep(e, t0):
            """Keep one failed attempt with what came back (key removed), in the log and in its own file."""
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
            if not lim.acquire(model, key, "retry" if tries or rl_waits else "first"):
                break
            started, t0 = rp.now_iso(), time.time()
            try:
                resp = client.send(model, prompt)
                info = rp.extract(model, resp)
            except rp.RateLimited as e:
                rl_waits += 1; errors.append(scrub.text(str(e))[:400]); keep(e, t0)
                if rl_waits > rp.CFG["max_rate_limit_waits_per_call"]:
                    log_line({"key": key, "model_requested": model, "status": "rate_limited_stop", "at": rp.now_iso(),
                              "errors": errors, "failed_attempts": failed_attempts, "prompt_sha256": p_sha})
                    stops.stop_model(model, "still rate-limited"); break
                wait = e.retry_after or min(30 * 2 ** (rl_waits - 1), 900)
                print(f"[{model}] rate limit; waiting {wait:.0f}s, same model"); time.sleep(wait); continue
            except rp.ProviderDown as e:
                errors.append(scrub.text(str(e))[:400]); keep(e, t0)
                log_line({"key": key, "model_requested": model, "status": "provider_down", "at": rp.now_iso(),
                          "errors": errors, "failed_attempts": failed_attempts, "prompt_sha256": p_sha})
                stops.stop_model(model, "pinned provider down: " + scrub.text(str(e))[:300]); break
            except Exception as e:  # noqa: BLE001
                tries += 1; errors.append(scrub.text(f"{type(e).__name__}: {e}")[:600]); keep(e, t0)
                if tries < 2:
                    print(f"[{model}] failed ({errors[-1][:120]}); retrying once"); time.sleep(20); continue
                final = "empty" if failed_attempts[-1]["kind"] == "empty" else "failed"
                log_line({"key": key, "model_requested": model, "status": final, "at": rp.now_iso(), "errors": errors,
                          "failed_attempts": failed_attempts, "prompt_sha256": p_sha})
                print(f"[{model}] FAILED twice (status {final}). Stopping; no further calls.")
                failed_stop = True; break
            secs = round(time.time() - t0, 1)
            raw = scrub.obj(resp)
            (HERE / f"{tag}_raw.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
            (HERE / f"{tag}_reply.txt").write_text(info["reply"], encoding="utf-8")
            match, why = rp.serving_matches(model, info)
            rec = {"key": key, "model_requested": model, "status": "ok" if match else "provider_mismatch",
                   "started_at": started, "at": rp.now_iso(), "seconds": secs, "tries": tries + 1,
                   "rate_limit_waits": rl_waits, "errors": errors, "failed_attempts": failed_attempts,
                   "prompt_sha256": p_sha,
                   "prompt_file_sha256": rp.sha256_file(TEMPLATE), "telugu_file_sha256": rp.sha256_file(TELUGU),
                   "answer_key_sha256": h, "max_output_tokens": rp.CFG["models"][model]["max_output_tokens"],
                   **{k: v for k, v in info.items() if k != "reply"}, "reply_file": f"{tag}_reply.txt",
                   "raw_file": f"{tag}_raw.json"}
            log_line(rec)
            if not match:
                stops.stop_model(model, "provider/version does not match the pin: " + why)
            else:
                print(f"[{model}] ok {secs}s via {info['provider']} ({info['model_returned']}) | in {info['tokens_in']} "
                      f"out {info.get('tokens_out_visible')} think {info['tokens_thinking']} | finish {info['finish_reason']}")
            break
        if stops.all.is_set() or failed_stop:
            break

    if not stops.all.is_set():
        spend.check("after")     # also after a failure stop
    print("stopped models:", stops.models or "none")


if __name__ == "__main__":
    main()
