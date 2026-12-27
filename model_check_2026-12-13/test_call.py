"""test_call.py (2026-12-13): PART B. Makes ONE call per run. Not a study call.

Usage:  python test_call.py MODEL CALL
  MODEL: gemini-3.5-flash | gemini-3.5-flash-lite (Google AI Studio)  or an OpenRouter id such as nvidia/nemotron-3-ultra-550b-a55b:free
  CALL:  real    = the real prompt for DOC-01 (English), from study_config/build_prompt.py (read only)
         telugu  = short Telugu text, asked in English to translate it and repeat the numbers
Default model settings: no temperature, no max tokens, thinking not changed. One retry on failure, then exit 1.
Keys come from ../.env into memory and go only into request headers. They are never printed or written.
Writes, in this folder: <tag>_raw.json (full API response, key text removed if any), <tag>_reply.txt, and one line in calls_log.jsonl.
"""
import json, re, subprocess, sys, time, urllib.request, urllib.error, datetime as dt
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TELUGU = "ఈ కంపెనీ గత సంవత్సరం 12% వృద్ధిని సాధించింది. ఆదాయం పెరిగింది, కానీ లాభం తగ్గింది."
TELUGU_ASK = ("Please translate the following Telugu text into English. "
              "Then list every number that appears in it.\n\nText:\n" + TELUGU)


def load_keys():
    vals = {}
    for ln in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$", ln)
        if m and m.group(1) in ("OPENROUTER_API_KEY", "GEMINI_API_KEY"):
            vals[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return vals


def post(url, headers, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "model-check-script", **headers})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    model, call = sys.argv[1], sys.argv[2]
    keys = load_keys(); secrets = [v for v in keys.values() if v]
    if call == "real":
        prompt = subprocess.run([sys.executable, "build_prompt.py", "DOC-01"], cwd=ROOT / "corpus_main" / "study_config",
                                capture_output=True, check=True).stdout.decode("utf-8")
    elif call == "telugu":
        prompt = TELUGU_ASK
    else:
        raise SystemExit("CALL must be real or telugu")
    google = model.startswith("gemini-")
    if google:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"x-goog-api-key": keys["GEMINI_API_KEY"]}
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
    else:
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {"Authorization": "Bearer " + keys["OPENROUTER_API_KEY"]}
        body = {"model": model, "messages": [{"role": "user", "content": prompt}]}
    tag = re.sub(r"[^A-Za-z0-9.-]+", "_", model) + "_" + call
    resp, err, t = None, None, 0.0
    for attempt in (1, 2):
        t0 = time.time()
        try:
            resp = post(url, headers, body); t = time.time() - t0
            if not google and "error" in resp and not resp.get("choices"):
                raise RuntimeError("API error: " + json.dumps(resp["error"])[:500])
            break
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:800]}"
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}"
        for s in secrets: err = err.replace(s, "[REMOVED]")
        print(f"attempt {attempt} failed after {time.time()-t0:.1f}s: {err}")
        resp = None
        if attempt == 1:
            time.sleep(20)  # one retry only, after a short pause
    stamp = dt.datetime.now().isoformat(timespec="seconds")
    log = dict(at=stamp, model=model, call=call, prompt_chars=len(prompt))
    if resp is None:
        log.update(ok=False, error=err)
        with open(HERE / "calls_log.jsonl", "a", encoding="utf-8") as fh: fh.write(json.dumps(log, ensure_ascii=False) + "\n")
        print("FAILED twice; stopping."); sys.exit(1)
    raw = json.dumps(resp, indent=1, ensure_ascii=False)
    for s in secrets: raw = raw.replace(s, "[REMOVED]")
    (HERE / f"{tag}_raw.json").write_text(raw, encoding="utf-8")
    if google:
        cand = resp["candidates"][0]
        reply = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []) if not p.get("thought"))
        u = resp.get("usageMetadata", {})
        usage = dict(input=u.get("promptTokenCount"), output_visible=u.get("candidatesTokenCount"),
                     thinking=u.get("thoughtsTokenCount"), total=u.get("totalTokenCount"))
        finish = cand.get("finishReason")
    else:
        ch = resp["choices"][0]
        reply = ch["message"].get("content") or ""
        u = resp.get("usage", {})
        usage = dict(input=u.get("prompt_tokens"), output=u.get("completion_tokens"),
                     thinking=(u.get("completion_tokens_details") or {}).get("reasoning_tokens"), total=u.get("total_tokens"),
                     cost=u.get("cost"))
        finish = f"{ch.get('finish_reason')} (native: {ch.get('native_finish_reason')})"
        log["provider"] = resp.get("provider")
    (HERE / f"{tag}_reply.txt").write_text(reply, encoding="utf-8")
    log.update(ok=True, seconds=round(t, 1), usage=usage, finish=finish, reply_chars=len(reply), resp_model=resp.get("model") or resp.get("modelVersion"))
    with open(HERE / "calls_log.jsonl", "a", encoding="utf-8") as fh: fh.write(json.dumps(log, ensure_ascii=False) + "\n")
    print(json.dumps(log, ensure_ascii=False))


if __name__ == "__main__":
    main()
