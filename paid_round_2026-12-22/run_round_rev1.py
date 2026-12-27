"""run_round_rev1.py (paid_round_2026-12-22, rev1 2026-12-22): the paid English round with prompt_v3, 24 documents x
5 replies per model. rev1 of run_round.py (kept unchanged); reads round_config_rev1.json and the SAME logs, raw files,
run_order.json and round_baseline.json, so everything already sent carries over.

rev1 changes: (1) the models may run in ANY order; each still runs alone: a round.lock file is created at the start of
every --run and removed at its end (also after Ctrl-C); a second --run (or --close) is refused while it exists; a lock
left behind by a hard kill is shown by --status and must be removed by hand. (2) HTTP 429 (and an HTTP 200 error body
with code 429) is counted apart: it still counts in the "3 no-answer errors in a row" stop, but NOT in the 10-in-total
limit; its own total is stop.rate_limited_total (20). (3) --retry-rejected: an id refused ONLY with 429 may be re-sent
up to re_sends.after_429 (3) times; an id with any other refusal keeps re_sends.after_other_refusal (1). Every 429
re-send counts toward the 429 total.

THIS ROUND IS A PILOT (round_config.json "phase": "pilot"). It is NOT main-study data: the main English replies are run
fresh in January 2027 with this same runner (unchanged, pinned by hash) and a new folder + config.

  python -I run_round_rev1.py --make-order                          write run_order.json from the config seed (never overwrites)
  python -I run_round_rev1.py --status                              read only: done / rejected / unclear / new per model, spend
  python -I run_round_rev1.py --balance                             read only: ONE GET to OpenRouter /key, 4 lines, no model call
  python -I run_round_rev1.py --dry-run --model <id>                no key, no network, writes nothing
  python -I run_round_rev1.py --run --model <id> --i-approve [--max-calls K]
  python -I run_round_rev1.py --run --model <id> --i-approve --retry-rejected
  python -I run_round_rev1.py --close --model <id> --i-approve      mark a model closed (shown in --status); log record only

Models (any order since rev1; each needs the user's separate OK; one run at a time, enforced by round.lock):
qwen/qwen4-35b-a3b, mistral-5-nano, google/gemini-3.8-flash, google/gemini-3.5-flash-lite (role "baseline").

Requests: exactly as paid_test_rev1.py (imported, hash-pinned, unchanged): one user message = the built prompt_v3 prompt
(all 24 built-prompt hashes pinned), max_tokens from settings_v3.json, strict json_schema, OpenRouter provider pin with
no fallbacks; no temperature / reasoning / seed / top_p. Timeout 1,800 s, ONE attempt per send, no retry. Sequential.

Never twice: every id = (document, reply 1-5). A "started" record is written and synced to disk BEFORE the send. An id
with a "started" record is never sent again automatically. Sent but no recorded answer (killed, timeout, unreadable
HTTP 200 body) = "unclear": never re-sent, counted at its worst case in the caps; if its raw file exists the result is
rebuilt from it (no network). An id whose every attempt was rejected before the model answered (HTTP 400 or above, no
tokens, no reply) may be re-sent, only with --retry-rejected (the check C rule): up to 3 times if every refusal was a
429, else once.

Spend: before each call, model spent + worst case <= model cap, round spent + worst case <= round cap, and (OpenRouter)
limit remaining minus costs not yet shown in usage >= worst case; else nothing is sent. Spent = real costs + worst case
of unclear calls. OpenRouter balance read before, every N calls and at the end, compared ROUND-WIDE against a baseline
(round_baseline.json) so a usage lag never adds up: bigger rise -> wait, re-read, still bigger -> ALARM_STOP.json (every
later run refused); smaller rise (lag) -> a note; at the end a smaller rise is re-read after 60 s and 120 s.

Stops: schema refused, provider/model mismatch, HTTP 401/402/403 -> at once; no-answer errors 3 in a row (429 included)
or 10 in total (429 NOT included); 429 refusals 20 in total; cut-off replies 2 in total; empty replies 3 in a row;
unreadable JSON 5 in a row (limits in round_config_rev1.json).
Recorded only: copied sentences not found, problem lines without " - ", parse "needs a look".

Files written (this folder only): logs/<model>.jsonl (append only), raw/<model>/<DOC>_r<k>_try<n>.json (never
overwritten), round_baseline.json (once), ALARM_STOP.json, run_order.json (--make-order), round.lock (during a run).
Nothing else.
"""
import argparse, hashlib, importlib.util, json, os, re, sys, time, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ENV_FILE = ROOT / ".env"
TEST_REL = "paid_test_2026-12-21/paid_test_rev1.py"
TEST_SHA = "1eb21bd7e1c76ba10cf4017da689b168256181ea0c8ec65b944bb5d72af68a6d"


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


if _sha(ROOT / TEST_REL) != TEST_SHA:
    raise SystemExit(f"STOP: {TEST_REL} hash differs from the pinned value; nothing imported")
_spec = importlib.util.spec_from_file_location("paid_test_rev1_readonly", ROOT / TEST_REL)
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)
M, P, J = T.M, T.P, T.J

DOCS = tuple(f"DOC-{i:02d}" for i in range(1, 25))
REPLIES = 5
ORDER = T.ORDER
PROMPT_SHA = {   # build_report_2026-12-21_rev1.txt
    "DOC-01": "f190332ec9230574c2cf4c3c4807d858fc3b9bd08d276c67f223872d2abfeb48",
    "DOC-02": "3bac93f9b495f9b9d65872d15014205d2f2e62226eeb67616db5b4e467208669",
    "DOC-03": "8f0b737809d42c056366230762c2e4adc9d3615461e8e51e0f4c1e0a409448c4",
    "DOC-04": "b1ce76c79a6d719d8848299d6f889401701d460cf9cf51ee76acbad77a3302bb",
    "DOC-05": "514edb8f390cf6d98335ff9df5d29a8b4b8558dc00ad0e33786bc6df90003cef",
    "DOC-06": "1fe2884965113bba386ba1546e143a574f05ccc75222ba34ba5fe5b5bd8828da",
    "DOC-07": "3762ae617b16a8eda5b8f8fb618cb3cdff1a85f7750c305c3a59872758083a62",
    "DOC-08": "4bf803e31af2196e1393179c79ee575d5ed60f5c2b4872ecd796f4e7d3188b33",
    "DOC-09": "7d92c9863ba9d943e343f7afbf15c3f33282cf37f99a6d3da069abdd04d49ce3",
    "DOC-10": "440fe1aedd878af252aeaf8eae58c4fb9a94c2d04f8acb8d4543f9f1f4edf376",
    "DOC-11": "8ca0aacce2b8b69376839adc50c0cdd4283468fba4a3e0b3c259a2dab0a99d0b",
    "DOC-12": "6e9fcdc51c8c95d102a4d5ea35030cbbfd0d0a663df8ae1a9fdf9be6f5f5af82",
    "DOC-13": "0d6459eb4b40452af4520383c377f8610555539bdda93d388406b543aeec3b7f",
    "DOC-14": "651b6eff008cb1adff59894cb02198c4246e357b84d09d16d9004ab48d5cea25",
    "DOC-15": "fe4c5cb224831fbcdad0718c02b775afb92e4f4e2457ccc623cfbfed873d88ad",
    "DOC-16": "e95e6ac0c3103718ba5cdcde2af17db49b4cc5e7076167f0d88a6e426bca44af",
    "DOC-17": "535456b67ec7e8adbe2efe1b8cfe72b6f8d7eb9e19beef2b2c8c6bf806f094d0",
    "DOC-18": "325088b31ee71038f16c3df98920bda7be1731c1026da44ab60d0209614af165",
    "DOC-19": "4933f1f47b9e875c34bffbc6373539e8d9d9c45a38be3a68df39d7111fb387e0",
    "DOC-20": "ad0138fb32cb12fe75f0960750cf24e7ef02349737444644cadbdca4a16741c6",
    "DOC-21": "7849ee3821a1bb48511b235e6d3e17d0c0e9ad052c9f0e2e062639ee3a1fd656",
    "DOC-22": "15c935347908698aa2b6cd95506863c888b12b74c969783bc5be44c90e62208d",
    "DOC-23": "ed578570ba2d848b8e7f260f5797e00be330c0e26124c99cfb7420dd1ee5de44",
    "DOC-24": "1fbc93de3645303fac6f2c0c2789e510c349f8c493398b12385521a5b648e9fb",
}
CONFIG, ORDER_FILE, ALARM, BASELINE = "round_config_rev1.json", "run_order.json", "ALARM_STOP.json", "round_baseline.json"
LOCK = "round.lock"
STOP_KEYS = ("no_answer_errors_in_a_row", "no_answer_errors_total", "cut_off_total", "empty_in_a_row", "unreadable_json_in_a_row",
             "rate_limited_total")
RESEND_KEYS = ("after_429", "after_other_refusal")
UNKNOWN_COST = {"no_response", "bad_body"}           # the model may have answered: cost unknown -> worst case
HARD = {"schema_refused": "schema_refused", "auth": "auth", "pin_mismatch": "pin_mismatch"}
CALL_EVENTS = {"started", "result", "rerun_allowed"}
RERUN_NOTE = ("re-send allowed once (--retry-rejected): every earlier attempt was rejected before the model answered "
              "(HTTP 400 or above, no token counts, no reply)")


# ---------------------------------------------------------------- config and run order
def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def load_config(out_dir):
    """(config, sha256, None) or (None, None, error text)."""
    p = Path(out_dir) / CONFIG
    if not p.is_file():
        return None, None, f"{CONFIG} missing"
    try:
        c = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        return None, None, f"{CONFIG} unreadable ({type(e).__name__})"
    bad = []
    if c.get("phase") not in ("pilot", "main"):
        bad.append("phase must be pilot or main")
    if not isinstance(c.get("label"), str) or not c["label"].strip():
        bad.append("label missing")
    if not isinstance(c.get("seed"), int):
        bad.append("seed must be a whole number")
    for k in ("caps_usd", "roles"):
        if not isinstance(c.get(k), dict) or set(c[k]) != set(ORDER):
            bad.append(f"{k} must name exactly the 4 models")
    if isinstance(c.get("caps_usd"), dict) and not all(_num(v) and v > 0 for v in c["caps_usd"].values()):
        bad.append("every cap must be a number above 0")
    for k in ("round_cap_usd", "spend_tolerance_usd", "recheck_wait_s", "end_second_wait_s"):
        if not _num(c.get(k)) or c[k] < 0:
            bad.append(f"{k} must be a number >= 0")
    if not isinstance(c.get("balance_every_n_calls"), int) or c["balance_every_n_calls"] < 1:
        bad.append("balance_every_n_calls must be a whole number >= 1")
    st = c.get("stop")
    if not isinstance(st, dict) or set(st) != set(STOP_KEYS) or not all(isinstance(st[k], int) and st[k] >= 1 for k in STOP_KEYS):
        bad.append("stop must hold the 6 limits as whole numbers >= 1")
    rs = c.get("re_sends")
    if not isinstance(rs, dict) or set(rs) != set(RESEND_KEYS) or not all(isinstance(rs[k], int) and not isinstance(rs[k], bool)
                                                                        and rs[k] >= 0 for k in RESEND_KEYS):
        bad.append("re_sends must hold after_429 and after_other_refusal as whole numbers >= 0")
    if bad:
        return None, None, f"{CONFIG}: " + "; ".join(bad)
    return c, _sha(p), None


def ids_for():
    return [f"{d}|r{k}" for d in DOCS for k in range(1, REPLIES + 1)]


def make_order(seed):
    """Fixed-seed order per model: ids sorted by sha256('<seed>|<model>|<id>'). Same seed -> same order, any Python."""
    key = lambda m: (lambda i: hashlib.sha256(f"{seed}|{m}|{i}".encode("utf-8")).hexdigest())
    return dict(seed=seed, method="ids sorted by sha256('<seed>|<model>|<DOC-xx|rN>')",
                orders={m: sorted(ids_for(), key=key(m)) for m in ORDER})


def load_order(out_dir, cfg):
    p = Path(out_dir) / ORDER_FILE
    if not p.is_file():
        return None, f"{ORDER_FILE} missing (make it with --make-order)"
    try:
        o = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        return None, f"{ORDER_FILE} unreadable ({type(e).__name__})"
    if o != make_order(cfg["seed"]):
        return None, f"{ORDER_FILE} differs from the order made from seed {cfg['seed']}"
    return o["orders"], None


# ---------------------------------------------------------------- logs and per-id state
def log_path(out_dir, model):
    return Path(out_dir) / "logs" / f"{T.safe(model)}.jsonl"


def raw_rel(model, iid, attempt):
    doc, r = iid.split("|")
    return f"raw/{T.safe(model)}/{doc}_{r}_try{attempt}.json"


def append_synced(path, rec, scrub):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:                      # append only
        fh.write(json.dumps(scrub.obj(rec), ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def is_429(res):
    """A result refused with HTTP 429, or an HTTP 200 error body with code 429 (old records: from http_status/error)."""
    if res.get("rate_limited") is True or res.get("http_status") == 429:
        return True
    return res.get("outcome") == "api_error" and re.search(r'"code":\s*429\b', str(res.get("error", ""))) is not None


def id_states(recs):
    """id -> dict(state new/done/rejected/unclear, attempts, open_attempts, spend, all_429). Records without an id are
    ignored. all_429 = every result of the id was a 429."""
    by = {}
    for r in recs:
        if r.get("id") and r.get("event") in CALL_EVENTS:
            by.setdefault(r["id"], []).append(r)
    out = {}
    for iid, rs in by.items():
        starts = {r.get("attempt"): r for r in rs if r["event"] == "started"}
        results = {r.get("attempt"): r for r in rs if r["event"] == "result"}
        spend, unclear, open_att = 0.0, False, []
        for a, s in starts.items():
            res = results.get(a)
            if res is None:
                unclear = True
                open_att.append(a)
                spend += s.get("worst_case_usd") or 0.0
            elif res.get("outcome") in UNKNOWN_COST:
                unclear = True
                spend += s.get("worst_case_usd") or 0.0
        for a, res in results.items():
            if res.get("outcome") not in UNKNOWN_COST and _num(res.get("cost_usd")):
                spend += res["cost_usd"]
        if not starts:
            state = "new"
        elif unclear:
            state = "unclear"
        elif M.c_rerun_allowed([r for r in rs if r["event"] in CALL_EVENTS]):
            state = "rejected"
        else:
            state = "done"
        out[iid] = dict(state=state, attempts=len(starts), open_attempts=sorted(open_att, key=str), spend=spend,
                        all_429=bool(results) and all(is_429(x) for x in results.values()))
    return out


def full_states(out_dir, model, orders):
    st = id_states(M.read_log(log_path(out_dir, model)))
    return {i: st.get(i, dict(state="new", attempts=0, open_attempts=[], spend=0.0, all_429=False)) for i in orders[model]}


def resend_allowed(s, cfg):
    """A rejected id may be sent again while attempts < 1 + re-sends (3 if every refusal was a 429, else 1)."""
    n = cfg["re_sends"]["after_429"] if s["all_429"] else cfg["re_sends"]["after_other_refusal"]
    return s["state"] == "rejected" and s["attempts"] < 1 + n


def model_spent(out_dir, model):
    return sum(s["spend"] for s in id_states(M.read_log(log_path(out_dir, model))).values())


def round_spent(out_dir):
    return sum(model_spent(out_dir, m) for m in ORDER)


def or_costs(out_dir):
    """(known OpenRouter cost, worst case of unclear OpenRouter calls), round-wide."""
    known = unc = 0.0
    for m in ORDER:
        if T.MODELS[m]["route"] != "openrouter":
            continue
        recs = M.read_log(log_path(out_dir, m))
        starts = {(r["id"], r.get("attempt")): r for r in recs if r.get("event") == "started" and r.get("id")}
        results = {(r["id"], r.get("attempt")): r for r in recs if r.get("event") == "result" and r.get("id")}
        for k, s in starts.items():
            res = results.get(k)
            if res is None or res.get("outcome") in UNKNOWN_COST:
                unc += s.get("worst_case_usd") or 0.0
        for k, res in results.items():
            if res.get("outcome") not in UNKNOWN_COST and _num(res.get("cost_usd")):
                known += res["cost_usd"]
    return known, unc


def counts(out_dir, model):
    recs = [r for r in M.read_log(log_path(out_dir, model)) if r.get("event") == "result"]
    return dict(no_answer_errors=sum(r.get("category") == "no_answer_error" and not is_429(r) for r in recs),
                cut_offs=sum(r.get("category") == "cut_off" for r in recs),
                rate_limited=sum(r.get("category") == "no_answer_error" and is_429(r) for r in recs))


def lock_info(out_dir):
    p = Path(out_dir) / LOCK
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {"unreadable": True}


def money(v):
    return T._money(v)


def none_set(cfg):
    return f"limit: none set (our ${cfg['round_cap_usd']:g} round cap is the guard)"


def balance_text(bal, cfg):
    lim = bal.get("limit")
    if lim is None or lim == "":
        return f"usage {money(bal.get('usage'))} | {none_set(cfg)} | limit remaining: none"
    return f"usage {money(bal.get('usage'))} | limit {money(lim)} | limit remaining {money(bal.get('limit_remaining'))}"


# ---------------------------------------------------------------- one reply -> result record, category, checks record
def build_result(model, iid, attempt, status, raw, err, secs, w, scrub, recovered=False):
    doc, r = iid.split("|")
    cfg = T.MODELS[model]
    is_or = cfg["route"] == "openrouter"
    res = dict(event="result", id=iid, doc=doc, reply_no=int(r[1:]), attempt=attempt, http_status=status, seconds=secs)
    if recovered:
        res["recovered"] = True
    checks = None
    if status is None and not recovered:
        res.update(outcome="no_response", category="no_answer_error", error=T.one_line(scrub.text(err)), cost_usd=0.0)
        return res, checks
    if status is not None and status != 200:
        etxt = T.one_line(scrub.text((raw or b"").decode("utf-8", "replace")), 600)
        schema_no = status in (400, 404, 422) and re.search(
            r"response_format|json_schema|schema|structured|no endpoints found that can handle", etxt, re.I) is not None
        cat = "schema_refused" if schema_no else "auth" if status in (401, 402, 403) else "no_answer_error"
        res.update(outcome="http_error", category=cat, error=etxt, schema_rejected=schema_no, cost_usd=0.0,
                   rate_limited=status == 429)
        return res, checks
    try:
        resp = json.loads(raw.decode("utf-8"))
        if not isinstance(resp, dict):
            raise ValueError("not an object")
    except Exception:
        res.update(outcome="bad_body", category="no_answer_error", error="HTTP 200 but the body is not a JSON object", cost_usd=0.0)
        return res, checks
    if resp.get("error") and not resp.get("choices"):
        code429 = isinstance(resp["error"], dict) and resp["error"].get("code") in (429, "429")
        res.update(outcome="api_error", category="no_answer_error",
                   error=T.one_line(scrub.text(json.dumps(resp["error"], ensure_ascii=False)), 600), cost_usd=0.0,
                   rate_limited=code429)
        return res, checks
    try:
        ch = resp["choices"][0]
        msg = ch.get("message") or {}
    except (KeyError, IndexError, TypeError, AttributeError):
        res.update(outcome="bad_body", category="no_answer_error", error="no choices in the response", cost_usd=0.0)
        return res, checks
    u = resp.get("usage") if isinstance(resp.get("usage"), dict) else {}
    ptok, ctok = u.get("prompt_tokens"), u.get("completion_tokens")
    rtok = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
    if is_or and _num(u.get("cost")):
        cost, src = float(u["cost"]), "usage.cost"
    elif isinstance(ptok, int) and isinstance(ctok, int):
        cost, src = ptok * cfg["price_in"] + ctok * cfg["price_out"], "computed"
    else:
        cost, src = w, "worst case (no token counts)"
    text, r_issues, r_notes = T.read_parts(msg.get("content"))
    pin = T.served_ok(model, resp)
    fr = ch.get("finish_reason")
    if not pin:
        cat = "pin_mismatch"
    elif str(fr).lower() not in ("stop", "end_turn") or (isinstance(ctok, int) and ctok >= T.max_tokens(model)):
        cat = "cut_off"
    elif text is None:
        cat = "empty"
    else:
        try:
            ok_json = isinstance(json.loads(text.strip()), dict)
        except ValueError:
            ok_json = False
        cat = "answered" if ok_json else "unreadable_json"
    res.update(outcome="ok" if pin else "pin_mismatch", category=cat, model_returned=resp.get("model"),
               provider_returned=resp.get("provider"), finish_reason=fr, usage=u, prompt_tokens=ptok, completion_tokens=ctok,
               reasoning_tokens=rtok, cost_usd=cost, cost_source=src, generation_id=resp.get("id"), schema_accepted=True,
               reply=text, reply_issues=r_issues, reply_notes=r_notes)
    if pin and text is not None:
        rep = P.parse(text, finish_reason=fr)
        cc = T.copied_check(rep["problems"], T.doc_text(doc))
        built = same = False
        if rep["status"] == "ok":
            try:
                J.user_message(T.flaws_for(doc), rep); built = True
            except ValueError:
                built = False
            same = T.v2_path_identical(rep, T.flaws_for(doc))
        items = {"parse_ok": rep["status"] == "ok",
                 "scores_ok": all(type(v) is int and 0 <= v <= 4 for v in rep["scores"].values()),
                 "flaw_text_ok": rep["no_problems"] or rep["n_problems"] > 0,
                 "finish_ok": str(fr).lower() in ("stop", "end_turn"),
                 "under_max_tokens": isinstance(ctok, int) and ctok < T.max_tokens(model),
                 "copied": cc, "copied_total": len(cc), "copied_found_n": sum(c["found"] for c in cc),
                 "copied_loose_n": sum(c["loose"] for c in cc), "no_separator_n": sum(c["split_points"] == 0 for c in cc),
                 "copied_all_found": all(c["found"] for c in cc), "judge_input_built": built, "v2_path_identical": same}
        checks = dict(event="checks", id=iid, doc=doc, reply_no=int(r[1:]), attempt=attempt, parse=rep, items=items,
                      recorded_only=True)
    return res, checks


# ---------------------------------------------------------------- pre-checks shared by --run and --dry-run
def prechecks(model, out_dir, pins, say0, allowlist=None):
    """(cfg, cfg_sha, orders, prompts) or exit code 2 after printing the refusal."""
    cfg, cfg_sha, err = load_config(out_dir)
    if err:
        say0(f"[round] REFUSED: {err}; nothing sent"); return 2
    if model not in ORDER:
        say0(f"[round] REFUSED: {model} is not in this round ({', '.join(ORDER)}); nothing sent"); return 2
    orders, err = load_order(out_dir, cfg)
    if err:
        say0(f"[round] REFUSED: {err}; nothing sent"); return 2
    with_two = T.prechecks(model, out_dir, allowlist, pins, say0)     # pins, DOC-14/DOC-08 prompts, provider pin, Nano allowlist
    if with_two[0] is None:
        return 2
    prompts = {d: T.build_prompt(d) for d in DOCS}
    bad = [d for d in DOCS if hashlib.sha256(prompts[d].encode("utf-8")).hexdigest() != PROMPT_SHA[d]]
    if bad:
        say0(f"[round] REFUSED: built prompt hash differs for {', '.join(bad)}; nothing sent"); return 2
    return cfg, cfg_sha, orders, prompts


# ---------------------------------------------------------------- the real run for one model
def run_model(model, out_dir, env_file, opener, sleeper, pins, max_calls, retry_rejected, allowlist=None):
    """Pre-checks, then the session inside round.lock (created with 'x', removed at the end even after Ctrl-C)."""
    out_dir = Path(out_dir)
    say0 = M.sayer(M.KeyScrub([]))
    pre = prechecks(model, out_dir, pins, say0, allowlist)
    if pre == 2:
        return 2
    cfg = pre[0]
    if (out_dir / ALARM).exists():
        say0("[round] REFUSED: ALARM_STOP.json exists (an earlier spend check failed); nothing sent"); return 2
    token = os.urandom(8).hex()
    try:
        with open(out_dir / LOCK, "x", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(pid=os.getpid(), model=model, t=M.now(), phase=cfg["phase"], token=token)) + "\n")
    except FileExistsError:
        li = lock_info(out_dir) or {}
        say0(f"[round] REFUSED: round.lock exists (model {li.get('model')}, since {li.get('t')}, pid {li.get('pid')}): "
             f"another run is going, or one was killed hard; if no run is going, remove round.lock by hand; nothing sent")
        return 2
    try:
        return _session(model, out_dir, env_file, opener, sleeper, max_calls, retry_rejected, pre)
    finally:
        li = lock_info(out_dir)
        if li and li.get("token") == token:
            (out_dir / LOCK).unlink()


def _session(model, out_dir, env_file, opener, sleeper, max_calls, retry_rejected, pre):
    say0 = M.sayer(M.KeyScrub([]))
    cfg, cfg_sha, orders, prompts = pre
    phase, tag = cfg["phase"], f"[{model}]"
    lim, cnt = cfg["stop"], counts(out_dir, model)
    if cnt["no_answer_errors"] >= lim["no_answer_errors_total"]:
        say0(f"[round] REFUSED: {model} already has {cnt['no_answer_errors']} no-answer errors (limit "
             f"{lim['no_answer_errors_total']} in total); your decision needed; nothing sent"); return 2
    if cnt["cut_offs"] >= lim["cut_off_total"]:
        say0(f"[round] REFUSED: {model} already has {cnt['cut_offs']} cut-off replies (limit {lim['cut_off_total']} in "
             f"total); your decision needed; nothing sent"); return 2
    if cnt["rate_limited"] >= lim["rate_limited_total"]:
        say0(f"[round] REFUSED: {model} already has {cnt['rate_limited']} HTTP 429 refusals (limit {lim['rate_limited_total']} "
             f"in total); your decision needed; nothing sent"); return 2
    mcfg = T.MODELS[model]
    is_or = mcfg["route"] == "openrouter"
    key = T.load_key(mcfg["key_name"], env_file)
    scrub = M.KeyScrub([key] if key else [])
    say = M.sayer(scrub)
    if not key:
        say(f"{tag} STOP: {mcfg['key_name']} not found; nothing sent"); return 1
    log = log_path(out_dir, model)

    def L(rec):
        append_synced(log, dict(t=M.now(), model=model, phase=phase, **rec), scrub)

    cap_m, cap_r = cfg["caps_usd"][model], cfg["round_cap_usd"]
    say(f"{tag} {cfg['label']}")
    L(dict(event="run_start", label=cfg["label"], role=cfg["roles"][model], config_sha256=cfg_sha,
           runner_sha256=_sha(Path(__file__)), max_calls=max_calls, retry_rejected=retry_rejected, cap_model_usd=cap_m,
           cap_round_usd=cap_r, spent_model_before_usd=model_spent(out_dir, model), spent_round_before_usd=round_spent(out_dir)))

    # recovery: started, no result, raw file present -> rebuild the result from the raw file (no network)
    for iid, s in full_states(out_dir, model, orders).items():
        for a in s["open_attempts"]:
            rp = out_dir / raw_rel(model, iid, a)
            if not rp.is_file():
                continue
            raw = rp.read_bytes()
            try:
                body = json.loads(raw.decode("utf-8"))
            except Exception:
                body = None
            if not (isinstance(body, dict) and body.get("choices")):
                say(f"{tag} {iid}: raw file holds no answer; stays unclear")
                continue
            w = T.worst_case(model, prompts[iid.split("|")[0]])
            res, checks = build_result(model, iid, a, None, raw, None, None, w, scrub, recovered=True)
            res.update(raw_file=raw_rel(model, iid, a), raw_sha256=hashlib.sha256(raw).hexdigest())
            L(res)
            if checks:
                L(checks)
            say(f"{tag} {iid}: result recovered from the raw file (no call sent)")

    st = full_states(out_dir, model, orders)
    if retry_rejected:
        todo = [i for i in orders[model] if resend_allowed(st[i], cfg)]
    else:
        todo = [i for i in orders[model] if st[i]["state"] == "new"]
    sent, run_cost, stop_rule, alarm = 0, 0.0, None, False

    def end(code):
        c = sum(1 for s in full_states(out_dir, model, orders).values() if s["state"] == "new")
        L(dict(event="run_end", calls_sent=sent, run_cost_usd=run_cost, stop_rule=stop_rule, alarm=alarm, new_left=c))
        say(f"{tag} session finished: {sent} calls sent | session cost ${run_cost:.6f} | model spent "
            f"${model_spent(out_dir, model):.6f} of ${cap_m:g} | round spent ${round_spent(out_dir):.6f} of ${cap_r:g} | "
            f"{c} of {len(orders[model])} ids not sent yet")
        return code

    if not todo:
        say(f"{tag} nothing to send ({'no rejected id is eligible for one re-send' if retry_rejected else 'every id already has a call'})")
        return end(0)

    # ---------------------------------------------------------------- OpenRouter balance and round-wide spend check
    bstate = dict(lr=None, shown=0.0)
    tol = cfg["spend_tolerance_usd"]

    def read_judge(when, label):
        bal, err = T.read_balance(opener, key, scrub)
        L(dict(event="balance", when=when, data=bal, error=err))
        if err:
            say(f"{tag} OpenRouter balance {label}: read failed ({err})")
            L(dict(event="spend_check", when=when, verdict="read_failed", error=err))
            return "read_failed"
        say(f"{tag} OpenRouter balance {label}: {balance_text(bal, cfg)}")
        known, unc = or_costs(out_dir)
        bp = out_dir / BASELINE
        if not bp.is_file():
            with open(bp, "x", encoding="utf-8") as fh:
                fh.write(json.dumps(dict(t=M.now(), model=model, phase=phase, usage=bal["usage"] - known,
                                         usage_read=bal["usage"], known_cost_at_creation=known)) + "\n")
        base = json.loads(bp.read_text(encoding="utf-8"))["usage"]
        shown = bal["usage"] - base
        v = "bigger" if shown > known + unc + tol else "smaller" if shown < known - tol else "match"
        bstate["lr"] = bal.get("limit_remaining") if _num(bal.get("limit_remaining")) else None
        bstate["shown"] = shown
        rec = dict(event="spend_check", when=when, verdict=v, usage_rise_since_baseline=shown, known_cost=known,
                   unclear_worst_case=unc)
        if v == "smaller":
            rec["note"] = "usage rose less than the known cost (usage lag); no stop"
        L(rec)
        return v

    def checkpoint(when, label, final=False):
        """True = go on; False = ALARM written (stop the round). 'before' with a failed first read -> None (STOP)."""
        nonlocal alarm
        v = read_judge(when, label)
        if v == "match" or (v == "smaller" and not final):
            if v == "smaller":
                say(f"{tag} spend NOTE: usage rose less than the known cost (lag); no stop")
            return True
        if v == "read_failed" and when == "before":
            return None
        say(f"{tag} spend check {label}: {v}; waiting {cfg['recheck_wait_s']:g} s, then one re-read")
        sleeper(cfg["recheck_wait_s"])
        v = read_judge(when + "_recheck", f"{label} (re-read)")
        if v == "smaller" and final:
            say(f"{tag} spend check: still smaller; waiting {cfg['end_second_wait_s']:g} s, then a last read")
            sleeper(cfg["end_second_wait_s"])
            v = read_judge(when + "_recheck2", f"{label} (last read)")
        if v in ("bigger", "read_failed"):
            alarm = True
            reason = ("usage rose MORE than the known cost + the worst case of unclear calls, after the re-read"
                      if v == "bigger" else "balance read failed twice; the spend cannot be checked")
            (out_dir / ALARM).write_text(json.dumps(scrub.obj(dict(t=M.now(), model=model, phase=phase, when=when,
                                                                    reason=reason)), ensure_ascii=False) + "\n", encoding="utf-8")
            L(dict(event="stop", rule="spend_alarm", reason=reason))
            say(f"{tag} ALARM: {reason}; ALARM_STOP.json written; every later run is refused")
            return False
        if v == "smaller":
            say(f"{tag} spend NOTE: usage still lower than the known cost after the re-reads (lag); no stop")
        return True

    if is_or:
        ok = checkpoint("before", "before")
        if ok is None:
            say(f"{tag} STOP: OpenRouter balance read before the run failed; nothing sent"); return end(1)
        if ok is False:
            return end(1)

    rows = dict(no_answer_error=0, empty=0, unreadable_json=0)
    every = cfg["balance_every_n_calls"]
    for iid in todo:
        if max_calls is not None and sent >= max_calls:
            say(f"{tag} --max-calls {max_calls} reached; stopping here (resume later with the same command)")
            break
        doc, r = iid.split("|")
        prompt = prompts[doc]
        w = T.worst_case(model, prompt)
        ms, rsp = model_spent(out_dir, model), round_spent(out_dir)
        scope = None
        if ms + w > cap_m:
            scope, why = "model", f"model spent ${ms:.4f} + worst case ${w:.4f} would pass the model cap ${cap_m:g}"
        elif rsp + w > cap_r:
            scope, why = "round", f"round spent ${rsp:.4f} + worst case ${w:.4f} would pass the round cap ${cap_r:g}"
        elif is_or and bstate["lr"] is not None:
            known, _unc = or_costs(out_dir)
            eff = bstate["lr"] - max(0.0, known - bstate["shown"])
            if eff < w:
                scope, why = "openrouter_limit", (f"OpenRouter limit remaining ${bstate['lr']:.4f} minus costs not yet shown "
                                                  f"= ${eff:.4f} is below the worst case ${w:.4f}")
        if scope:
            L(dict(event="cap_stop", id=iid, scope=scope, worst_case_usd=w, spent_model_usd=ms, spent_round_usd=rsp,
                   reason=why))
            say(f"{tag} STOP: {iid}: {why}; nothing sent")
            stop_rule = "cap_" + scope
            break
        attempt = full_states(out_dir, model, orders)[iid]["attempts"] + 1
        if retry_rejected:
            L(dict(event="rerun_allowed", id=iid, note=RERUN_NOTE))
        body = T.build_body(model, prompt)
        url = T.OR_CHAT if is_or else T.MI_CHAT
        req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), method="POST",
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        L(dict(event="started", id=iid, doc=doc, reply_no=int(r[1:]), attempt=attempt, order_pos=orders[model].index(iid) + 1,
               url=url, max_tokens=T.max_tokens(model), worst_case_usd=w, prompt_sha256=PROMPT_SHA[doc], timeout_s=T.TIMEOUT))
        t0 = time.monotonic()
        status, raw, err = T.send(opener, req, T.TIMEOUT)
        secs = round(time.monotonic() - t0, 2)
        sent += 1
        extra = {}
        if raw is not None:
            rp = out_dir / raw_rel(model, iid, attempt)
            rp.parent.mkdir(parents=True, exist_ok=True)
            txt = raw.decode("utf-8", "replace")
            clean = scrub.text(txt)
            data = raw if clean == txt else clean.encode("utf-8")
            with open(rp, "xb") as fh:                                   # never overwrite
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            extra = dict(raw_file=raw_rel(model, iid, attempt), raw_sha256=hashlib.sha256(data).hexdigest(),
                         raw_scrubbed=clean != txt)
        res, checks = build_result(model, iid, attempt, status, raw, err, secs, w, scrub)
        res.update(extra)
        L(res)
        if checks:
            L(checks)
        cost = res["cost_usd"] if res.get("outcome") not in UNKNOWN_COST else 0.0
        run_cost += cost
        cat = res["category"]
        line = f"{tag} {sent}. {iid}: HTTP {status if status is not None else '-'} | {res['outcome']} | {cat}"
        if checks:
            it = checks["items"]
            line += (f" | parse {checks['parse']['status']} | problems {checks['parse']['n_problems']} | copied "
                     f"{it['copied_found_n']}/{it['copied_total']}")
        say(line + f" | {secs} s | ${cost:.6f}")
        for k in rows:
            rows[k] = rows[k] + 1 if cat == k else 0
        cnt = counts(out_dir, model)
        if cat in HARD:
            stop_rule = HARD[cat]
        elif rows["no_answer_error"] >= lim["no_answer_errors_in_a_row"]:
            stop_rule = "no_answer_errors_in_a_row"
        elif cnt["no_answer_errors"] >= lim["no_answer_errors_total"]:
            stop_rule = "no_answer_errors_total"
        elif cnt["rate_limited"] >= lim["rate_limited_total"]:
            stop_rule = "rate_limited_total"
        elif cnt["cut_offs"] >= lim["cut_off_total"]:
            stop_rule = "cut_off_total"
        elif rows["empty"] >= lim["empty_in_a_row"]:
            stop_rule = "empty_in_a_row"
        elif rows["unreadable_json"] >= lim["unreadable_json_in_a_row"]:
            stop_rule = "unreadable_json_in_a_row"
        if stop_rule:
            L(dict(event="stop", rule=stop_rule, id=iid, counts=cnt, rows=dict(rows)))
            say(f"{tag} STOP: rule {stop_rule} ({iid}); no further call sent")
            break
        if is_or and sent % every == 0:
            if checkpoint(f"every_{every}", f"at call {sent}") is False:
                break
    if is_or and not alarm:
        checkpoint("end", "at the end", final=True)
    return end(1 if (stop_rule or alarm) else 0)


# ---------------------------------------------------------------- read-only modes
def dry_run(model, out_dir, pins):
    say = M.sayer(M.KeyScrub([]))
    pre = prechecks(model, out_dir, pins, say)
    if pre == 2:
        return 2
    cfg, cfg_sha, orders, prompts = pre
    tag = f"[{model}]"
    st = full_states(out_dir, model, orders)
    left = [i for i in orders[model] if st[i]["state"] == "new"]
    url = T.OR_CHAT if T.MODELS[model]["route"] == "openrouter" else T.MI_CHAT
    say(f"{tag} {cfg['label']}")
    say(f"{tag} dry run: POST {url}, timeout {T.TIMEOUT} s, one attempt, no retry, one call at a time; key "
        f"{T.MODELS[model]['key_name']} in the Authorization header only")
    shape = T.build_body(model, "PROMPT")
    shape["messages"] = [{"role": "user", "content": "the built prompt (24 hashes pinned)"}]
    shape["response_format"]["json_schema"]["schema"] = "schema_v3.json (pinned)"
    say(f"{tag} dry run request body: {json.dumps(shape, ensure_ascii=False)}")
    wc = [T.worst_case(model, prompts[i.split('|')[0]]) for i in orders[model]]
    say(f"{tag} dry run: role {cfg['roles'][model]} | max_tokens {T.max_tokens(model)} | worst case per call "
        f"${min(wc):.4f}-${max(wc):.4f} | worst case of all {len(wc)} calls ${sum(wc):.4f}")
    say(f"{tag} dry run: model cap ${cfg['caps_usd'][model]:g} (spent ${model_spent(out_dir, model):.6f}) | round cap "
        f"${cfg['round_cap_usd']:g} (spent ${round_spent(out_dir):.6f})")
    li = lock_info(out_dir)
    resend = sum(resend_allowed(st[i], cfg) for i in orders[model])
    say(f"{tag} dry run: ids not sent yet {len(left)} of {len(orders[model])} | re-send allowed (--retry-rejected) {resend} | "
        f"any order (rev1)"
        f"{' | ALARM_STOP.json exists: a real run would be refused' if (Path(out_dir) / ALARM).exists() else ''}"
        f"{' | round.lock exists (model ' + str(li.get('model')) + '): a real run would be refused' if li else ''}")
    return 0


def status(out_dir):
    say = M.sayer(M.KeyScrub([]))
    cfg, cfg_sha, err = load_config(out_dir)
    if err:
        say(f"[status] REFUSED: {err}"); return 2
    orders, err = load_order(out_dir, cfg)
    if err:
        say(f"[status] REFUSED: {err}"); return 2
    say(f"[status] {cfg['label']}")
    li = lock_info(out_dir)
    say(f"[status] round spent ${round_spent(out_dir):.6f} of ${cfg['round_cap_usd']:g} | ALARM: "
        f"{'EXISTS (every run refused)' if (Path(out_dir) / ALARM).exists() else 'none'} | LOCK: "
        f"{'round.lock EXISTS (model ' + str(li.get('model')) + ', since ' + str(li.get('t')) + ', pid ' + str(li.get('pid')) + '); if no run is going, remove it by hand' if li else 'none'}")
    for m in ORDER:
        st = full_states(out_dir, m, orders)
        n = {k: sum(s["state"] == k for s in st.values()) for k in ("new", "done", "rejected", "unclear")}
        elig = sum(resend_allowed(s, cfg) for s in st.values())
        c = counts(out_dir, m)
        closed = any(r.get("event") == "model_closed" for r in M.read_log(log_path(out_dir, m)))
        say(f"[status] {m} ({cfg['roles'][m]}): new {n['new']} | done {n['done']} | rejected {n['rejected']} "
            f"(re-send allowed {elig}) | unclear {n['unclear']} | spent ${model_spent(out_dir, m):.6f} of "
            f"${cfg['caps_usd'][m]:g} | no-answer errors {c['no_answer_errors']}/{cfg['stop']['no_answer_errors_total']} | "
            f"429s {c['rate_limited']}/{cfg['stop']['rate_limited_total']} | "
            f"cut-offs {c['cut_offs']}/{cfg['stop']['cut_off_total']} | finished {'closed' if closed else 'yes' if n['new'] == 0 else 'no'}")
        unc = [i for i in orders[m] if st[i]["state"] == "unclear"]
        if unc:
            with_raw = [i for i in unc if any((Path(out_dir) / raw_rel(m, i, a)).is_file() for a in st[i]["open_attempts"])]
            say(f"[status] {m} unclear ids: {', '.join(unc)}")
            if with_raw:
                say(f"[status] {m} unclear with a raw file (looked at again at the next run): {', '.join(with_raw)}")
    return 0


def balance_mode(out_dir, env_file, opener):
    say0 = M.sayer(M.KeyScrub([]))
    cfg, cfg_sha, err = load_config(out_dir)
    if err:
        say0(f"[balance] REFUSED: {err}"); return 2
    key = T.load_key("OPENROUTER_API_KEY", env_file)
    say = M.sayer(M.KeyScrub([key] if key else []))
    if not key:
        say("[balance] STOP: OPENROUTER_API_KEY not found; nothing sent"); return 1
    d, err = T.get_json(opener, T.OR_KEY, key, M.KeyScrub([key]))
    data = (d or {}).get("data") if isinstance(d, dict) else None
    if err or not isinstance(data, dict):
        say(f"[balance] STOP: key info read failed ({err or 'no data in the /key reply'}); no retry"); return 1
    kept = {k: data.get(k) for k in ("usage", "limit", "limit_remaining", "is_free_tier")}
    no_limit = kept["limit"] is None or kept["limit"] == ""
    ft = kept["is_free_tier"]
    say(f"[balance] usage: {money(kept['usage'])}")
    say("[balance] " + (none_set(cfg) if no_limit else f"limit: {money(kept['limit'])}"))
    say("[balance] limit remaining: " + ("none (no limit set)" if no_limit else money(kept["limit_remaining"])))
    say("[balance] free-tier key: " + ("yes" if ft is True else "no" if ft is False else "unknown"))
    return 0


def make_order_mode(out_dir):
    say = M.sayer(M.KeyScrub([]))
    cfg, cfg_sha, err = load_config(out_dir)
    if err:
        say(f"[round] REFUSED: {err}"); return 2
    p = Path(out_dir) / ORDER_FILE
    if p.exists():
        say(f"[round] REFUSED: {ORDER_FILE} already exists; never overwritten"); return 2
    with open(p, "x", encoding="utf-8") as fh:
        fh.write(json.dumps(make_order(cfg["seed"]), indent=1) + "\n")
    say(f"[round] {ORDER_FILE} written from seed {cfg['seed']} (sha256 {_sha(p)})")
    return 0


def close_mode(model, out_dir):
    say = M.sayer(M.KeyScrub([]))
    cfg, cfg_sha, err = load_config(out_dir)
    if err:
        say(f"[round] REFUSED: {err}"); return 2
    if model not in ORDER:
        say(f"[round] REFUSED: {model} is not in this round"); return 2
    orders, err = load_order(out_dir, cfg)
    if err:
        say(f"[round] REFUSED: {err}"); return 2
    if lock_info(out_dir):
        say("[round] REFUSED: round.lock exists (a run may be going); nothing written"); return 2
    st = full_states(out_dir, model, orders)
    n = {k: sum(s["state"] == k for s in st.values()) for k in ("new", "done", "rejected", "unclear")}
    append_synced(log_path(out_dir, model), dict(t=M.now(), model=model, phase=cfg["phase"], event="model_closed", counts=n),
                  M.KeyScrub([]))
    say(f"[round] {model} closed by the user: {n} (shown in --status)")
    return 0


def main(argv=None, out_dir=HERE, env_file=ENV_FILE, opener=None, sleeper=time.sleep, pins=None, allowlist=None):
    ap = argparse.ArgumentParser(description="paid English round with prompt_v3, rev1 (PILOT, see round_config_rev1.json)")
    g = ap.add_mutually_exclusive_group(required=True)
    for f in ("--run", "--dry-run", "--status", "--balance", "--make-order", "--close"):
        g.add_argument(f, action="store_true")
    ap.add_argument("--model")
    ap.add_argument("--i-approve", action="store_true")
    ap.add_argument("--max-calls", type=int)
    ap.add_argument("--retry-rejected", action="store_true")
    a = ap.parse_args(argv)
    say0 = M.sayer(M.KeyScrub([]))
    opener = opener or urllib.request.urlopen
    if not a.run and (a.max_calls is not None or a.retry_rejected):
        say0("[round] REFUSED: --max-calls and --retry-rejected go only with --run; nothing sent"); return 2
    if a.status or a.balance or a.make_order:
        if a.model is not None or a.i_approve:
            say0("[round] REFUSED: --status, --balance and --make-order take no --model and no --i-approve; nothing sent"); return 2
        if a.status:
            return status(out_dir)
        if a.balance:
            return balance_mode(out_dir, env_file, opener)
        return make_order_mode(out_dir)
    if a.model is None:
        say0("[round] REFUSED: --run, --dry-run and --close need --model; nothing sent"); return 2
    if a.dry_run:
        if a.i_approve:
            say0("[round] REFUSED: --dry-run takes no --i-approve"); return 2
        return dry_run(a.model, out_dir, pins)
    if not a.i_approve:
        say0("[round] REFUSED: needs --i-approve (the user's OK for this one step); nothing sent"); return 2
    if a.close:
        return close_mode(a.model, out_dir)
    if a.max_calls is not None and a.max_calls < 1:
        say0("[round] REFUSED: --max-calls must be 1 or more; nothing sent"); return 2
    return run_model(a.model, out_dir, env_file, opener, sleeper, pins, a.max_calls, a.retry_rejected, allowlist)


if __name__ == "__main__":
    sys.exit(main())
