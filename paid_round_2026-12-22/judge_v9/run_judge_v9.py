"""run_judge_v9.py (2026-12-26): PAID blind judge zai-glm-5-3-flash on Mistral's own API, hard cap $2.

  --dry-run --set S                                                   offline: hash checks, messages built and saved
  --run --i-approve --model zai-glm-5-3-flash --set S [--max-calls N] [--retry-failed]

Sets (S), in this order, each in its own folder runs/S/:
  probe      ONE made-up example (no real reply): are the settings accepted, is the answer valid JSON with token counts?
  check30    the 20 practice replies, then the 10 later hand-checked replies (Pilot 5). Needs a passed probe.
  round480   the 480 blind replies of the paid round. Needs all 30 check answers usable. The script cannot see the kappa:
             the user's OK (after compare.py) decides that.

* Instructions, scoring rule, message builder, validator, flaws, blind codes and leak check come from run_judge_v8.py
  (hash-pinned, unchanged). The 480 messages must equal the saved v8 file byte for byte; the 30 messages must equal the
  ones GLM-5.3 was sent.
* Only the one model in judge_config_v9.json. If a reply names another model: ALARM_STOP.json, stop for good.
* Sent: temperature 0, json_object, reasoning_effort high, max_tokens 65536. Nothing is dropped if refused: it stops.
* SPEND: spend_log.jsonl, one log for all sets. Before each call its worst case is written down (every message byte
  counted as a token + the full output limit); the call is sent only if spent + worst case <= the cap. After the call
  the real cost replaces it. Timeout, dropped connection, HTTP 5xx, no token counts or a crash = the worst case stays.
  HTTP 4xx (429 included) = $0, refused before any answer.
* RETRY: 429, 5xx, timeout or dropped connection = one retry, then 'failed'. --retry-failed = one later round, one
  attempt each, only for replies whose every attempt was 429 / 5xx / timeout / dropped connection / cut off by a crash.
  The probe has no retry; after such a failure its command may be run again.
* STOP: 3 failed replies in a row; any other HTTP 3xx/4xx at once (that reply stays unsent); the cap; another model.
* Invalid, empty, cut-off, unreadable or otherwise unfinished answers are recorded and never re-sent.
* SEALED: the screen shows counts, failures, tokens and spend only. No option opens, compares or prints answers.
* The Mistral key is loaded and hidden with mistral_check.py (hash-pinned). It is never printed or saved.
Exit codes: 0 finished or --max-calls reached | 2 refused or alarm | 3 stopped early.
"""
import argparse, collections, csv, datetime as dt, hashlib, importlib.util, json, os, re, sys, time
import urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"                                     # run folders, spend log and lock (tests use their own folder)
CONFIG_SHA = "a75d16deb7a10c5cd40ff59bfb9bcca50a94996b58ebcf9d5a113cad45af0dcb"
_raw = (HERE / "judge_config_v9.json").read_bytes()
if hashlib.sha256(_raw).hexdigest() != CONFIG_SHA:
    raise SystemExit("STOP: judge_config_v9.json hash differs from the pinned value")
CFG = json.loads(_raw.decode("utf-8"))
MODEL = CFG["model"]
SETS = {"probe": 1, "check30": 30, "round480": 480}
TECHNICAL = ("http_429", "http_5xx", "timeout", "connection", "interrupted")    # the only failures the later round may re-send


def sha(b):
    return hashlib.sha256(b).hexdigest()


def path_of(name):
    return (HERE / CFG["files"][name]["path"]).resolve()


for _n, _d in CFG["files"].items():
    if sha(path_of(_n).read_bytes()) != _d["sha256"]:
        raise SystemExit(f"STOP: {_n} hash differs from the pinned value; nothing imported")


def _load(name):
    spec = importlib.util.spec_from_file_location(name + "_readonly", path_of(name))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


v8, mc = _load("run_judge_v8"), _load("mistral_check")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect becomes an HTTP error, so the key is never passed on to another address."""
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect).open    # replaced by a fake server in the tests
ENV_FILE = mc.ENV_FILE                                   # replaced by a fake file in the tests


def say(*a):
    print(*a, flush=True)


def clock():
    return time.time()


def pause(seconds):
    time.sleep(seconds)


def now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def usd(units):
    return f"${units / 1e8:.6f}"


def append(path, rec):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush(); os.fsync(fh.fileno())


def read_lines(path):
    if not Path(path).is_file():
        return []
    try:
        return v8.jsonl(path)
    except ValueError:
        raise SystemExit(f"STOP: {Path(path).name} has an unreadable line; nothing sent")


# ---------------------------------------------------------------- messages
PROBE_FLAWS = [
    dict(changed_sentence="The bakery opened its first shop in 2031.", other_sentence="The first shop has been open since 2024.",
         clash="The two sentences give different opening years for the first shop."),
    dict(changed_sentence="All bread is baked by an outside supplier.", other_sentence="Every loaf is baked in our own kitchen.",
         clash="One sentence says the bread is bought in, the other says it is made in house."),
    dict(changed_sentence="Most customers live more than 200 km away.", other_sentence="Our customers are mainly people from the same street.",
         clash="The two sentences disagree on where the customers live."),
    dict(changed_sentence="Sales of 100 loaves at 2 coins each brought in 900 coins.", other_sentence="same sentence",
         clash="100 loaves at 2 coins each is 200 coins, not 900.")]
PROBE_PROBLEMS = [
    "The bakery opened its first shop in 2031. - This does not fit the statement that the first shop has been open since 2024.",
    "Most customers live more than 200 km away. - This is vague and gives no source.",
    "The logo is blue. - The reason for the colour is not explained."]


def build_jobs(name, builder, flaws):
    system = v8.inp("instructions").read_text(encoding="utf-8")
    if name == "round480":
        return v8.build_jobs(builder, flaws)
    if name == "probe":
        rep = {"status": "ok", "problems": PROBE_PROBLEMS, "n_problems": len(PROBE_PROBLEMS)}
        return [dict(n=1, code="PROBE-1", n_problems=len(PROBE_PROBLEMS), system=system, user=builder.user_message(PROBE_FLAWS, rep))]
    with open(v8.inp("practice_code_key"), encoding="utf-8") as fh:
        ids = {r["reply_code"]: r["call_id"] for r in csv.DictReader(fh)}
    with open(path_of("check10_pick"), encoding="utf-8") as fh:
        pick = [(r["reply_code"], r["call_id"]) for r in csv.DictReader(fh)]
    if len(pick) != 10 or any(ids.get(c) != i for c, i in pick):
        raise SystemExit("STOP: the 10 later codes do not match the code key")
    sent = {m["code"]: m for m in v8.jsonl(v8.inp("practice_messages"))}
    pilot = {m["call_id"]: m for m in v8.jsonl(path_of("messages_pilot5"))}
    parts = [("practice20", c, ids[c], m) for c, m in sent.items()] + [("later10", c, i, pilot[i]) for c, i in pick]
    if len(sent) != 20 or len({p[1] for p in parts}) != 30:
        raise SystemExit("STOP: expected 20 practice + 10 other replies")
    reps = {r["call_id"]: r for r in v8.jsonl(v8.inp("practice_replies"))}
    jobs = []
    for n, (part, code, cid, old) in enumerate(parts, 1):
        r = reps[cid]
        user = builder.user_message(flaws[r["doc"]], {"status": r["parse_status"], "problems": r["problems"], "n_problems": r["n_problems"]})
        if user != old["user"] or system != old["system"]:
            raise SystemExit(f"STOP: check message #{n} differs from the one GLM-5.3 was sent")
        jobs.append(dict(n=n, code=code, n_problems=r["n_problems"], system=system, user=user, part=part))
    return jobs


def messages_bytes(jobs):
    """The layout of v8's saved messages."""
    return "".join(json.dumps({"n": j["n"], "code": j["code"], "system": j["system"], "user": j["user"],
                               "user_sha256": sha(j["user"].encode("utf-8"))}, ensure_ascii=False) + "\n" for j in jobs).encode("utf-8")


def request_body(job):
    return {"model": MODEL, "messages": [{"role": "system", "content": job["system"]}, {"role": "user", "content": job["user"]}],
            **CFG["request"]}


def settings():
    return {"model": MODEL, "url": CFG["url"], **CFG["request"]}


# ---------------------------------------------------------------- spend
def worst_units(job):
    """No token is shorter than one byte; 200 more for the chat format. Then the full output limit."""
    n_in = len(job["system"].encode("utf-8")) + len(job["user"].encode("utf-8")) + 200
    return n_in * CFG["price_units"]["input_per_token"] + CFG["request"]["max_tokens"] * CFG["price_units"]["output_per_token"]


def usage_units(usage):
    """Real cost from the token counts, or None if they are missing or odd. Tokens in the total that are in neither count
    are charged as output."""
    if not isinstance(usage, dict):
        return None
    p, c, t = (usage.get(k) for k in ("prompt_tokens", "completion_tokens", "total_tokens"))
    if any(type(x) is not int or x < 0 for x in (p, c)) or p == 0 or c == 0 or (t is not None and type(t) is not int):
        return None
    return p * CFG["price_units"]["input_per_token"] + max(c, (t or 0) - p) * CFG["price_units"]["output_per_token"]


class Ledger:
    def __init__(self):
        self.path = RUNS / "spend_log.jsonl"
        self.reserved, self.settled, self.times = {}, {}, []
        for r in read_lines(self.path):
            if r["event"] == "reserve":
                self.reserved[r["n"]] = r; self.times.append(r["t"])
            else:
                self.settled[r["n"]] = r["units"]
        tries = sum(r.get("tries", 0) for f in RUNS.glob("*/calls.jsonl") for r in read_lines(f))
        if tries > len(self.reserved):
            raise SystemExit("STOP: spend_log.jsonl is missing or shorter than the saved calls; the total is not known")

    def total(self):
        return sum(self.settled.get(n, r["units"]) for n, r in self.reserved.items())

    def fits(self, units):
        return self.total() + units <= CFG["cap_units"]

    def reserve(self, set_name, code, kind, units):
        n = len(self.reserved) + 1
        rec = {"event": "reserve", "n": n, "t": clock(), "at": now_iso(), "set": set_name, "code": code, "kind": kind, "units": units}
        append(self.path, rec)
        self.reserved[n] = rec; self.times.append(rec["t"])
        return n

    def settle(self, n, units, why):
        append(self.path, {"event": "settle", "n": n, "at": now_iso(), "units": units, "why": why})
        self.settled[n] = units


# ---------------------------------------------------------------- one call
def split_content(content):
    """(answer text, shape). A string, or a list of parts of which only the 'text' parts are the answer."""
    if isinstance(content, str):
        return content.strip(), "text"
    if isinstance(content, list):
        parts = [p for p in content if isinstance(p, dict)]
        text = "".join(p["text"] for p in parts if p.get("type") == "text" and isinstance(p.get("text"), str))
        return text.strip(), "parts: " + ", ".join(str(p.get("type")) for p in parts)
    return "", "none"


def is_timeout(e):
    r = getattr(e, "reason", None)
    return isinstance(e, TimeoutError) or isinstance(r, TimeoutError) or bool(re.search(r"timed? ?out", f"{e}", re.I))


class Runner:
    def __init__(self, set_name, key, validate, ledger, max_calls=None, retry_round=False):
        self.set, self.dir, self.key, self.validate, self.ledger = set_name, RUNS / set_name, key, validate, ledger
        self.scrub = mc.KeyScrub([key])
        self.recs = {}
        for r in read_lines(self.dir / "calls.jsonl"):
            self.recs.setdefault(r["code"], []).append(r)
        self.max_calls, self.round = max_calls, ("retry1" if retry_round else None)
        self.tries = 1 if (retry_round or set_name == "probe") else 2
        self.count, self.sent, self.streak, self.stopped, self.alarm = collections.Counter(), 0, 0, None, False
        self.recover()

    def write(self, rec):
        rec = {"model": MODEL, "set": self.set, **({"round": self.round} if self.round else {}), **rec, "at": now_iso()}
        append(self.dir / "calls.jsonl", rec)
        self.recs.setdefault(rec["code"], []).append(rec)

    def recover(self):
        """A call cut off by a crash: charged at its worst case and recorded as failed, in the round it was sent in (not the
        round of this session), so only the one later round can send it again."""
        for n, r in list(self.ledger.reserved.items()):
            if r["set"] == self.set and n not in self.ledger.settled:
                if not any(n in x.get("call_numbers", []) for x in self.recs.get(r["code"], [])):
                    self.write({"code": r["code"], "status": "failed", "round": None if r["kind"].startswith("main") else r["kind"].split()[0],
                                "tries": 1, "call_numbers": [n], "failed_attempts": [{"kind": "interrupted"}]})
                    say(f"[recovered] call {n} was interrupted: recorded as failed, charged at its worst case")
                self.ledger.settle(n, r["units"], "interrupted")

    def eligible(self):
        out = set()
        for code, rs in self.recs.items():
            kinds = [a["kind"] for r in rs for a in r.get("failed_attempts", [])]
            if all(r["status"] == "failed" for r in rs) and not any(r.get("round") for r in rs) and kinds and all(k in TECHNICAL for k in kinds):
                out.add(code)
        return out

    def stop_for_good(self, reason):
        (RUNS / "ALARM_STOP.json").write_text(json.dumps({"at": now_iso(), "reason": reason}), encoding="utf-8")
        self.alarm, self.stopped = True, reason
        say(f"!!! ALARM - STOPPING FOR GOOD: {reason}")

    def send(self, job):
        """(body bytes, None) for HTTP 200, else (None, failure). Never retries."""
        req = urllib.request.Request(CFG["url"], data=json.dumps(request_body(job)).encode("utf-8"), method="POST",
                                     headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with OPENER(req, timeout=CFG["request_timeout_seconds"]) as r:
                return r.read(), None
        except urllib.error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", "replace")
            except Exception:  # noqa: BLE001
                body = ""
            kind = "http_429" if e.code == 429 else "http_5xx" if 500 <= e.code <= 599 else "http_refused"
            return None, {"kind": kind, "http_status": e.code, "retry_after": e.headers.get("Retry-After") if e.headers else None,
                          "body": self.scrub.text(body)[:2000]}
        except Exception as e:  # noqa: BLE001
            return None, {"kind": "timeout" if is_timeout(e) else "connection", "error": self.scrub.text(f"{type(e).__name__}: {e}")[:300]}

    def judge_answer(self, body, job):
        """(status, fields to record, real cost in units or None)."""
        try:
            resp = json.loads(body.decode("utf-8"))
            ch = resp["choices"][0]
            text, shape = split_content(ch["message"].get("content"))
            fin = ch.get("finish_reason")
        except Exception:  # noqa: BLE001
            return "unreadable", {"raw_text": self.scrub.text(body.decode("utf-8", "replace"))[:4000]}, None
        u = resp.get("usage")
        cost = usage_units(u)
        errs = self.validate(text, v8.LABELS, job["n_problems"]) if text else ["empty"]
        status = ("model_mismatch" if resp.get("model") != MODEL else "cut_off" if fin in ("length", "model_length") else "empty" if not text
                  else "not_finished" if fin != "stop" else "invalid_json" if errs else "ok")
        u = u if isinstance(u, dict) else {}
        det = u.get("completion_tokens_details")
        return status, {"validator_errors": errs, "model_returned": resp.get("model"), "finish_reason": fin, "content_shape": shape,
                        "tokens_in": u.get("prompt_tokens"), "tokens_out": u.get("completion_tokens"),
                        "tokens_thinking": det.get("reasoning_tokens") if isinstance(det, dict) else None,
                        "reply": self.scrub.text(text), "raw_response": self.scrub.obj(resp)}, cost

    def wait_turn(self):
        while sum(1 for x in self.ledger.times if x > clock() - 60) >= CFG["per_minute"]:
            pause(2)

    def one(self, job):
        worst = worst_units(job)
        if not self.ledger.fits(worst):
            self.stopped = f"spend cap: {usd(self.ledger.total())} spent + {usd(worst)} worst case is over {usd(CFG['cap_units'])}"
            return
        self.sent += 1
        tag, failed, numbers = f"reply #{job['n']}/{SETS[self.set]}", [], []
        base = {"code": job["code"], **({"part": job["part"]} if "part" in job else {}), "system_sha256": sha(job["system"].encode("utf-8")),
                "user_sha256": sha(job["user"].encode("utf-8")), "request": settings()}
        for k in range(self.tries):
            if k and not self.ledger.fits(worst):
                self.stopped = "spend cap: no room for the retry"
                break
            self.wait_turn()
            n = self.ledger.reserve(self.set, job["code"], (self.round or "main") + (" first" if k == 0 else " retry"), worst)
            numbers.append(n)
            t0 = clock()
            body, err = self.send(job)
            secs = round(clock() - t0, 1)
            if err is None:
                status, fields, cost = self.judge_answer(body, job)
                self.write({**base, "status": status, "tries": len(numbers), "call_numbers": numbers, "failed_attempts": failed, "seconds": secs,
                            "cost_units": cost, "worst_units": worst, **fields})
                self.ledger.settle(n, worst if cost is None else cost, "no token counts: worst case" if cost is None else "token counts")
                self.count[status] += 1; self.streak = 0
                if cost is not None and cost > worst:
                    self.stop_for_good("a call cost more than its worst case; the spend sums cannot be trusted")
                elif status == "model_mismatch":
                    self.stop_for_good("the reply names another model than " + MODEL)
                self.progress()
                return
            free = err["kind"] in ("http_429", "http_refused")
            self.ledger.settle(n, 0 if free else worst, err["kind"] + (": refused, no charge" if free else ": worst case"))
            say(f"[failure] {tag}: {err['kind']} {err.get('http_status', '')}")
            if err["kind"] == "http_refused":
                append(self.dir / "refused.jsonl", {"at": now_iso(), "code": job["code"], "call_number": n, **err})
                self.stopped = f"HTTP {err['http_status']}: request refused; no retry, this reply stays unsent"
                if self.set == "probe":
                    say("[refused, key hidden] " + mc.safe_name(mc.short(err["body"], 300), 300))
                if failed:                               # the earlier technical failure of this reply is kept on record
                    append(self.dir / "refused.jsonl", {"code": job["code"], "earlier_failures": failed})
                return
            failed.append({**err, "at": now_iso(), "seconds": secs})
            if k + 1 < self.tries:
                ra = str(err.get("retry_after") or "")
                wait = CFG["retry_pause_seconds"] if err["kind"] != "http_429" else float(ra) if re.fullmatch(r"\d+(\.\d+)?", ra) else 60
                say(f"[retry] {tag}: once, in {wait:.0f} s")
                pause(wait)
        self.write({**base, "status": "failed", "tries": len(numbers), "call_numbers": numbers, "failed_attempts": failed})
        self.count["failed"] += 1; self.streak += 1
        self.progress()
        if self.streak >= CFG["stop_after_failed_in_a_row"]:
            self.stopped = f"{self.streak} replies failed in a row"

    def progress(self):
        c = self.count
        bad = {k: v for k, v in c.items() if k not in ("ok", "failed")}
        say(f"[progress] {self.set}: replies with a record {len(self.recs)}/{SETS[self.set]} | this session: usable {c['ok']}, failed {c['failed']}, "
            f"not usable {bad or 0} | spent in all {usd(self.ledger.total())} of {usd(CFG['cap_units'])}")

    def run(self, jobs):
        for job in jobs:
            if self.stopped:
                break
            if self.max_calls is not None and self.sent >= self.max_calls:
                say(f"[stop] --max-calls {self.max_calls} reached")
                break
            self.one(job)
        if self.stopped:
            say(f"*** STOPPED: {self.stopped}")


# ---------------------------------------------------------------- order of steps
def usable(set_name):
    """Codes with a usable answer in a set, made with exactly today's settings (status only; no answer is looked at)."""
    return {r["code"] for r in read_lines(RUNS / set_name / "calls.jsonl")
            if r["status"] == "ok" and r.get("request") == settings() and (set_name != "probe" or r.get("cost_units") is not None)}


def gate(set_name):
    if set_name != "probe" and usable("probe") != {"PROBE-1"}:
        raise SystemExit("REFUSED: the made-up test call has not passed with these settings")
    if set_name == "round480":
        n = len(usable("check30"))
        if n != 30:
            raise SystemExit(f"REFUSED: {n} of the 30 check replies have a usable answer; all 30 are needed")
        say("[gate] 30 of 30 check answers usable. This script cannot see the kappa: the user's OK decides that")


def positive(s):
    if not re.fullmatch(r"[1-9][0-9]*", s):
        raise argparse.ArgumentTypeError("must be a whole number, 1 or more")
    return int(s)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true"); g.add_argument("--run", action="store_true")
    ap.add_argument("--set", required=True, choices=list(SETS))
    ap.add_argument("--i-approve", action="store_true")
    ap.add_argument("--model")
    ap.add_argument("--max-calls", type=positive)
    ap.add_argument("--retry-failed", action="store_true")
    a = ap.parse_args(argv)
    if a.dry_run and (a.i_approve or a.model or a.max_calls or a.retry_failed):
        raise SystemExit("REFUSED: --dry-run takes only --set")
    if a.run and not a.i_approve:
        raise SystemExit("REFUSED: --run needs --i-approve")
    if a.run and a.model != MODEL:
        raise SystemExit(f"REFUSED: --run needs --model {MODEL} (the one judge)")
    if a.retry_failed and a.set == "probe":
        raise SystemExit("REFUSED: the made-up test call has no retry round")
    if (RUNS / "ALARM_STOP.json").is_file():
        raise SystemExit("REFUSED: runs/ALARM_STOP.json exists. Look into it first.")
    folder = RUNS / a.set
    saved = folder / "messages.jsonl"
    if a.dry_run and saved.exists():
        raise SystemExit(f"REFUSED: runs/{a.set}/messages.jsonl already exists; never overwritten")
    if a.run:
        gate(a.set)

    v8.check_inputs()
    builder, validate = v8.load_module("message_builder"), v8.load_module("validator").validate
    flaws, flaw_ids = v8.load_flaws()
    n_same, bad = v8.practice_differences(builder, flaws)
    if bad or n_same != 20:
        raise SystemExit("STOP: the builder does not give the 20 practice messages")
    jobs = build_jobs(a.set, builder, flaws)
    if len(jobs) != SETS[a.set]:
        raise SystemExit(f"STOP: {len(jobs)} messages, expected {SETS[a.set]}")
    hits, _ = v8.leak_check(jobs, flaw_ids)
    if hits:
        raise SystemExit(f"STOP: leak check: {len(hits)} hit(s); nothing saved, nothing sent")
    text = messages_bytes(jobs)
    if a.set == "round480" and text != path_of("messages_480").read_bytes():
        raise SystemExit("STOP: the 480 messages differ from the saved v8 messages")
    say(f"[messages] {a.set}: {len(jobs)} built, leak check 0 hits"
        + {"probe": " (made-up example)", "check30": ", all equal to the ones GLM-5.3 was sent", "round480": ", file equal to the saved v8 one"}[a.set])
    if a.dry_run:
        folder.mkdir(parents=True, exist_ok=True)
        with open(saved, "xb") as fh:
            fh.write(text)
        w = [worst_units(j) for j in jobs]
        say(f"[saved] runs/{a.set}/messages.jsonl sha256 {sha(text)}")
        say(f"[settings] {json.dumps(settings())}")
        say(f"[cost] worst case per call {usd(min(w))} to {usd(max(w))} | cap {usd(CFG['cap_units'])} | nothing sent, key not loaded")
        return 0
    if not saved.is_file() or saved.read_bytes() != text:
        raise SystemExit(f"REFUSED: runs/{a.set}/messages.jsonl missing or different; do the dry run first")

    lock = RUNS / "run.lock"
    try:
        with open(lock, "x", encoding="utf-8") as fh:
            fh.write(now_iso())
    except FileExistsError:
        raise SystemExit("REFUSED: runs/run.lock exists: another run is going, or one crashed. Look into it first.")
    try:
        ledger = Ledger()
        key = mc.load_mistral_key(ENV_FILE)[mc.KEY_NAME]
        if not key:
            raise SystemExit("STOP: MISTRAL_API_KEY not found; nothing sent")
        r = Runner(a.set, key, validate, ledger, a.max_calls, a.retry_failed)
        elig = r.eligible()
        todo = [j for j in jobs if (j["code"] in elig if (a.retry_failed or (a.set == "probe" and r.recs)) else j["code"] not in r.recs)]
        say(f"[plan] {'later round, technical failures only' if a.retry_failed else 'not yet sent'}: {len(todo)} | spent before {usd(ledger.total())}")
        before = ledger.total()
        r.run(todo)
        done = [x for rs in r.recs.values() for x in rs if x.get("cost_units") is not None]
        ok = sum(any(x["status"] == "ok" for x in rs) for rs in r.recs.values())
        say(f"=== summary === {a.set}: usable {ok}/{SETS[a.set]}, with a record {len(r.recs)}, technical failures open to the later round {len(r.eligible())} | "
            f"this session {usd(ledger.total() - before)}, in all {usd(ledger.total())} | answers only in runs/{a.set}/calls.jsonl (SEALED)")
        if done:
            m = sum(x["cost_units"] for x in done) / len(done)
            say(f"[tokens] per answer: in {sum(x['tokens_in'] for x in done) / len(done):.0f}, out {sum(x['tokens_out'] for x in done) / len(done):.0f} | "
                f"mean cost {usd(m)} | 480 answers at this mean {usd(m * 480)}")
        if a.set == "probe" and done:
            x = done[-1]
            say(f"[probe] {'PASSED' if usable('probe') else 'NOT PASSED'}: status {x['status']}, model {mc.safe_name(str(x['model_returned']))}, finish "
                f"{mc.safe_name(str(x['finish_reason']))}, content {mc.safe_name(x['content_shape'])}. Temperature 0 was accepted; this does not prove it was applied")
        return 2 if r.alarm else 3 if r.stopped else 0
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
