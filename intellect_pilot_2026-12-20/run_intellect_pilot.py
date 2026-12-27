"""run_intellect_pilot.py (built 2026-12-20): English pilot for prime-intellect/intellect-4:free.
24 documents (DOC-01..DOC-24) x 5 replies = 120 calls, the frozen prompt_v2 + marking scheme v2, pinned to
PrimeIntellect, allow_fallbacks false, max_tokens 131072, no temperature / response_format / reasoning settings.

Modes (exactly one):
  --check                 no model calls: pinned file hashes, the 24 prompts against the frozen prompt hashes,
                          the public endpoints list (GET), spend + OpenRouter's free-model daily count (GET /key),
                          the local 24 h attempt count.
  --run --i-approve       the pilot (resumes: calls already "ok" are never sent again).
      [--retry-failed]    also send again calls logged "failed" or "empty" (never cut-off replies: those are "ok"
                          in the log and are counted as failed only by parse_intellect_pilot.py).
  --status                offline: done / failed / left in calls.jsonl.

Reuses pilot5_english_free/run_pilot.py read only (imported; its file is never written): request sender (pin,
no temperature), Scrubber, Limiter, Spend, Stops, Log, Runner (429 + error handling), extract, serving_matches,
answer-key check before every call, build_prompt. The runner's model list is replaced IN MEMORY by the intellect
entry (after the runner's own 3-model guard ran on its unchanged settings) and put back at the end.

Changes against the 15 Dec pilot (user's choices 2026-12-20):
  * 429: wait = max(Retry-After, runner back-off 30, 60, 120, 240, 480, 900, 900, 900 s); after 8 waits on one
    call the queue stops (runner rule). A Retry-After above 900 s: no wait, the run stops, logged as
    retry_after_too_long in stop_events.jsonl; the call stays "left".
  * Daily limit 1,000: counted over ALL OpenRouter ":free" attempts in the last 24 h in this folder's
    attempts.jsonl and in the pilot, intellect-check and judge attempt files (read only). Refuses to start if
    that count + 120 > 1,000. At 1,000 the run STOPS (it never waits for a slot).
  * Spend file also keeps OpenRouter's free_model_daily_requests (numbers only; the label is never kept).
  * Run order: random.Random(20261220).shuffle over doc x replica, written once to run_order.json.
  * Keys: reads ONLY OPENROUTER_API_KEY (environment, else that one line of ../.env). No Gemini key is read.

Writes only into its own folder: calls.jsonl, attempts.jsonl, spend_checks.jsonl, run_order.json,
stop_events.jsonl, run_stdout_<n>.txt, ALARM_STOP.json (alarm only). Refuses to start while ALARM_STOP.json exists.
Exit code: 0 all 120 done, 1 stopped / failed / left, 2 alarm or refused.
"""
import argparse
import csv
import hashlib
import json
import os
import random
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PILOT = ROOT / "pilot5_english_free"
CHECK = ROOT / "intellect_check_2026-12-20"
sys.dont_write_bytecode = True                  # no __pycache__ in pilot5_english_free/, study_config/ or here
sys.path.insert(0, str(CHECK))
import intellect_call as IC  # noqa: E402  (read only: MODEL, ENTRY, SENT_SETTINGS, endpoint_ok; imports run_pilot)
rp = IC.rp

MODEL = IC.MODEL                                 # prime-intellect/intellect-4:free
ENTRY = IC.ENTRY                                 # api openrouter, provider_slug primeintellect, max_output_tokens 131072
DOCS = [f"DOC-{i:02d}" for i in range(1, 25)]
REPLICAS = 5
N_CALLS = len(DOCS) * REPLICAS                   # 120
SEED = 20261220
DAILY_LIMIT = 1000
MAX_RETRY_AFTER = 900.0
FREEZE_CSV = ROOT / "freeze_record_2026-12-15" / "freeze_hashes.csv"
PARSER = ROOT / "parser_fix_2026-12-16" / "parse_reply_2026-12-16.py"
PINNED = {
    PILOT / "run_pilot.py": "f4722ac72a1e764167fe136141a17b50cc2f928e74ccef3a662b217f4ef44d43",
    PILOT / "run_config.json": "07f9e17c83b0b7786748b4a30ec47279e1995d0e353e1f5c006366ca8e7b5534",
    ROOT / "corpus_main" / "study_config" / "prompt_v2.txt": "c1c9d8cca6365190c794bb91d85a74701698d6ecddccd750fba99b9308238110",
    ROOT / "corpus_main" / "study_config" / "marking_scheme_v2.txt": "70eed6ed253edf0b4068fdbbbaaff0264183de6d76c891338f295343d75a6ca8",
    ROOT / "corpus_main" / "study_config" / "build_prompt.py": "59eb6dc319bbefa68232c06d99edc8dd3695df9a547689782973b8d585313b80",
    ROOT / "corpus_main" / "flaw_build" / "answer_key_study.json": "f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a",
    CHECK / "intellect_call.py": "1e64d737a8b1c9f1299dc9e2de57aaa32450b6e7cd1713f841f2ee013e1923f2",
    PARSER: "0f6a2a87313ca4d710584ea61d09a7a5841e1107e6fef97360b60fe8c60ecb74",
}
# OpenRouter attempt files of the last days (read only); every ":free" attempt in the last 24 h counts
OTHER_ATTEMPTS = [PILOT / "attempts.jsonl", PILOT / "test" / "attempts.jsonl",
                  CHECK / "attempts.jsonl", CHECK / "te_retry_attempts.jsonl", CHECK / "te_patient_attempts.jsonl",
                  ROOT / "judge_2026-12-17" / "judge_pilot_run1" / "attempts.jsonl",
                  ROOT / "judge_2026-12-17" / "practice_run" / "attempts.jsonl",
                  ROOT / "judge_2026-12-17" / "practice_run_2" / "attempts.jsonl",
                  ROOT / "judge_2026-12-17" / "practice_run_3" / "attempts.jsonl",
                  ROOT / "judge_2026-12-17" / "practice_run_4" / "attempts.jsonl"]
NUM = (int, float)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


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


def frozen_prompt_hashes():
    out = {}
    for row in csv.reader(FREEZE_CSV.open(encoding="utf-8")):
        m = re.match(r"PROMPT (DOC-\d\d) ", row[0]) if row else None
        if m:
            out[m.group(1)] = row[1]
    return out


def planned_calls():
    calls = [{"doc": d, "model": MODEL, "replica": r} for d in DOCS for r in range(1, REPLICAS + 1)]
    random.Random(SEED).shuffle(calls)
    for i, c in enumerate(calls):
        c["i"] = i
    return calls


def load_or_make_order(folder):
    p = folder / "run_order.json"
    want = planned_calls()
    if p.is_file():
        o = json.loads(p.read_text(encoding="utf-8"))
        if o.get("seed") != SEED or o.get("calls") != want:
            raise SystemExit("REFUSED: run_order.json differs from the seed-20261220 order")
        return want
    p.write_text(json.dumps({"made_at": rp.now_iso(), "seed": SEED, "n": len(want),
                             "how": "random.Random(20261220).shuffle over DOC-01..DOC-24 x replicas 1..5 (doc-major order)",
                             "calls": want}, indent=1), encoding="utf-8")
    rp.say(f"Made run_order.json with seed {SEED} ({len(want)} calls)")
    return want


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


class StopLimiter(rp.Limiter):
    """The runner's Limiter, but at the daily limit it STOPS the run instead of waiting for a slot."""
    def acquire(self, model, key, kind):
        with self.lock:
            t = time.time()
            n_day = sum(1 for x in self.times if x > t - 86400)
        if n_day >= self.per_day:
            self.stops.stop_model(model, f"daily limit {self.per_day} reached ({n_day} free attempts in 24 h); not waiting")
            return False
        return super().acquire(model, key, kind)


class PilotSpend(rp.Spend):
    """The runner's Spend check, plus OpenRouter's free_model_daily_requests (numbers only, never the label)."""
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
                                      "limit_remaining", "is_free_tier", "_fake")}
        keep = {k: v for k, v in keep.items() if v is None or isinstance(v, (bool, int, float))}
        keep["free_model_daily_requests"] = free
        with open(self.file, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": rp.now_iso(), "when": when, **keep}) + "\n")
        u = keep.get("usage")
        rp.say(f"[spend] {when}: usage = {u} (daily {keep.get('usage_daily')}) | free_model_daily_requests {free}")
        if self.baseline is None:
            self.baseline = u
        if u is None or u > 0 or u > self.baseline:
            self.stops.alarm(f"OpenRouter spend is {u} ({when}); must be 0 and not rising")
        return u


class PatientClient:
    """Wraps the runner's client. On a 429: wait = max(Retry-After, runner back-off); Retry-After > 900 s ->
    stop the run (retry_after_too_long) without waiting. Everything else passes through unchanged."""
    def __init__(self, inner, stops, folder, scrub):
        self.inner, self.stops, self.folder, self.scrub = inner, stops, folder, scrub
        self.n429, self.last_prompt = 0, None

    def key_info(self):
        return self.inner.key_info()

    def send(self, model, prompt):
        if prompt != self.last_prompt:
            self.n429, self.last_prompt = 0, prompt
        try:
            resp = self.inner.send(model, prompt)
        except rp.RateLimited as e:
            self.n429 += 1
            ra = e.retry_after
            if ra is not None and ra > MAX_RETRY_AFTER:
                rec = {"at": rp.now_iso(), "stop_reason": "retry_after_too_long", "retry_after_value": ra,
                       "model": model, "prompt_sha256": rp.sha256_bytes(prompt.encode("utf-8")),
                       "error": self.scrub.text(str(e))[:1500],
                       "error_body_full": self.scrub.obj(e.raw) if e.raw is not None else None}
                with open(self.folder / "stop_events.jsonl", "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                self.stops.stop_model(model, f"retry_after_too_long (Retry-After {ra} s > {MAX_RETRY_AFTER:.0f} s)")
                e.retry_after = 1e-9           # runner then sleeps ~0 s, sees the stop and leaves the call "left"
                raise
            backoff = min(30 * 2 ** (self.n429 - 1), 900)
            e.retry_after = max(ra or 0.0, backoff)
            raise
        except Exception:
            self.n429 = 0
            raise
        self.n429 = 0
        return resp


class PilotRunner(rp.Runner):
    """The runner's Runner; run() rewritten only because the original prints a path relative to its own folder.
    One call at a time. Waits go through sleeper (recorded) so tests need not sleep."""
    def __init__(self, *a, sleeper=time.sleep, **k):
        super().__init__(*a, **k)
        self.sleeper, self.waits = sleeper, []

    def sleep(self, s):
        if self.stops.stopped(MODEL):                    # stopped (e.g. retry_after_too_long): no wait at all
            return
        self.waits.append(s)
        self.sleeper(s * self.scale)

    def run(self, calls):
        self.total = len(calls)
        rp.say(f"Log {self.log.path.name}: {len(self.log.ok)} already done, {len(self.log.failed)} failed, "
               f"{self.log.bad_lines} unreadable line(s) ignored | {self.progress()}")
        self.run_queue(MODEL, list(calls))


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st in self.streams:
            st.write(s); st.flush()

    def flush(self):
        for st in self.streams:
            st.flush()


def run(argv, folder=HERE, keys_fn=load_openrouter_key, other_attempts=OTHER_ATTEMPTS, sleeper=time.sleep,
        time_scale=1.0, per_minute=None):
    ap = argparse.ArgumentParser(prog="run_intellect_pilot.py", add_help=False)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true"); g.add_argument("--run", action="store_true")
    g.add_argument("--status", action="store_true")
    ap.add_argument("--i-approve", action="store_true"); ap.add_argument("--retry-failed", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        raise SystemExit("REFUSED: use exactly one of --check | --run --i-approve [--retry-failed] | --status")
    if a.run and not a.i_approve:
        raise SystemExit("REFUSED: --run needs --i-approve")
    if (a.i_approve or a.retry_failed) and not a.run:
        raise SystemExit("REFUSED: --i-approve / --retry-failed go only with --run")
    folder = Path(folder)
    if a.status:
        return status(folder)
    if (folder / "ALARM_STOP.json").exists():
        raise SystemExit("REFUSED: ALARM_STOP.json exists here (an earlier spend or key-hash alarm); look into it first")
    bad = [p.name for p, h in PINNED.items() if sha(p) != h]
    if bad:
        raise SystemExit(f"REFUSED: pinned file hash differs: {bad}")
    rp.say(f"[files] {len(PINNED)} pinned files match")
    rp.guard_free_ids()                                      # runner's own check, on its unchanged 3-model settings
    saved = rp.CFG["models"]
    rp.CFG["models"] = {MODEL: ENTRY}                        # in memory only; put back in finally
    try:
        return _go(a, folder, keys_fn, other_attempts, sleeper, time_scale, per_minute)
    finally:
        rp.CFG["models"] = saved


def _go(a, folder, keys_fn, other_attempts, sleeper, time_scale, per_minute):
    build = rp.load_build_prompt()
    frozen = frozen_prompt_hashes()
    prompts = {d: build(d) for d in DOCS}
    diff = [d for d in DOCS if frozen.get(d) != rp.sha256_bytes(prompts[d].encode("utf-8"))]
    if len(frozen) != 24 or diff:
        raise SystemExit(f"REFUSED: prompt hashes differ from the frozen record for {diff or 'the record (not 24)'}")
    rp.say("[prompts] all 24 prompts equal the frozen prompt hashes")

    ok, why = IC.endpoint_ok(rp.RealClient.endpoints(MODEL))
    rp.say(f"[endpoints] {MODEL}: {why} -> {'OK' if ok else 'NOT AS EXPECTED'}")
    if not ok:
        rp.say("no call made"); return 2

    keys = keys_fn()
    if not keys.get("OPENROUTER_API_KEY") or set(keys) != {"OPENROUTER_API_KEY"}:
        raise SystemExit("REFUSED: need exactly OPENROUTER_API_KEY (and no other key)")
    scrub = rp.Scrubber(keys.values())
    stops = rp.Stops(folder)
    inner = rp.RealClient(keys, scrub)
    inner.timeout = rp.CFG["request_timeout_seconds"]
    client = PatientClient(inner, stops, folder, scrub)
    spend = PilotSpend(client, folder, stops)                # writes spend_checks.jsonl in this folder

    lo = rp.CFG["openrouter_limits"]
    lim = StopLimiter("openrouter", [MODEL], per_minute or lo["per_minute"], DAILY_LIMIT, folder / "attempts.jsonl",
                      sleeper, stops)
    lim.times = free_attempts_24h(list(other_attempts) + [folder / "attempts.jsonl"])
    n_day = len(lim.times)
    rp.say(f"[limits] OpenRouter ':free' attempts in the last 24 h (local files): {n_day}/{DAILY_LIMIT}")
    if a.check:
        spend.check("check (no calls made)")
        rp.say(f"[check] local count + {N_CALLS} = {n_day + N_CALLS} -> {'OK' if n_day + N_CALLS <= DAILY_LIMIT else 'TOO MANY: --run would refuse'}")
        rp.say("[check] no model call made")
        return 2 if stops.all.is_set() else 0
    if n_day + N_CALLS > DAILY_LIMIT:
        rp.say(f"REFUSED: {n_day} + {N_CALLS} > {DAILY_LIMIT}; no call made"); return 2

    calls = load_or_make_order(folder)
    spend.check("before")
    if stops.all.is_set():
        return 2
    r = PilotRunner("run", folder, client, scrub, {MODEL: lim}, spend, stops, lambda d: prompts[d], {"seed": SEED},
                    retry_failed=a.retry_failed, time_scale=time_scale, sleeper=sleeper)
    r.run(calls)
    if not stops.all.is_set():
        spend.check("after")
    keys_all = {f"{c['doc']}|{MODEL}|{c['replica']}" for c in calls}
    d, f = len(r.log.ok & keys_all), len(r.log.failed & keys_all)
    rp.say("\n=== summary ===")
    rp.say(f"done {d} | failed {f} | left {N_CALLS - d - f} | waits (429 and retry pauses) {len(r.waits)} "
           f"(seconds: {[round(w) for w in r.waits]})")
    if stops.models:
        rp.say(f"STOPPED: {stops.models[MODEL]}")
    if stops.all.is_set():
        return 2
    return 0 if d == N_CALLS else 1


def status(folder):
    log = rp.Log(folder / "calls.jsonl")
    keys = {f"{c['doc']}|{MODEL}|{c['replica']}" for c in planned_calls()}
    d, f = len(log.ok & keys), len(log.failed & keys)
    print(f"done {d} | failed {f} | left {N_CALLS - d - f} | unreadable lines {log.bad_lines}")
    return 0


def main():
    argv = sys.argv[1:]
    if argv in (["-h"], ["--help"]):
        print(__doc__); return 0
    if "--check" in argv or "--run" in argv:
        n = 1
        while (HERE / f"run_stdout_{n}.txt").exists():
            n += 1
        with open(HERE / f"run_stdout_{n}.txt", "w", encoding="utf-8") as fh:
            old = sys.stdout
            sys.stdout = Tee(old, fh)
            try:
                print(f"[start] {rp.now_iso()} argv {argv}")
                code = run(argv)
                print(f"[end] {rp.now_iso()} exit {code}")
                return code
            finally:
                sys.stdout = old
    return run(argv)


if __name__ == "__main__":
    sys.exit(main())
