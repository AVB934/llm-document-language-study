"""run_round2.py (paid_round2_2026-12-27, PILOT): two more study models on Mistral's own API, 24 documents x 5 replies.
Models: mistral-5-flash and zai-glm-5-4. Run every command from this folder as  python -I -B -X utf8 run_round2.py ...

  --make-order                                  write both run_order.json files from the seed (never overwrites)
  --status                                      read only: replies done, spend, cost projection for 120 replies
  --test-dry-run | --dry-run --model M          no key, no network, writes nothing
  --test-calls --i-approve                      the 4 test calls: DOC-14 and DOC-08 once per model, Flash first. NOT data
  --test-calls --i-approve --retry-rejected     only test calls refused before an answer (HTTP 400 or above), under the rev1 limits
  --test-report                                 read only: the test calls (tokens, finish, cost, format checks)
  --run --model M --i-approve [--max-calls K] [--retry-rejected]
  --close --model M --i-approve                 log record only

HOW IT WORKS: this file holds no sending code. It loads ../paid_round_2026-12-22/run_round_rev1.py (hash-pinned, unchanged),
which loads paid_test_rev1.py, and changes these things IN MEMORY only: the two models with their prices and output limits
(settings_round2.json, hash-pinned), the 3,600 s timeout, the config file name, and the "nano only" name check (now: these two
models only). The request is therefore the same as for Mistral 5 Nano: one user message = the built prompt_v3 prompt (24
hashes pinned), max_tokens, strict json_schema. No thinking setting, temperature, top_p or seed.

Kept from rev1: a "started" record is written before every send; an id is never sent twice unless refused before an answer
(--retry-rejected); an unclear call counts at its worst case; spent + worst case must fit the model cap and the round cap; stop
rules; round.lock; raw files never overwritten; the key is never printed or saved.
New here:
  * A redirect is refused, so the key is never passed on to another address.
  * --run is refused until both test calls of that model gave a usable reply.
  * Until a model has 10 replies sent, --run needs --max-calls that ends at 10 at most (then: look at the cost projection).
  * Mistral has no balance reading here: spend is computed from the token counts at the full input price.
Writes only: logs/, raw/, round.lock, run_order.json here, and the same names inside test_calls/.
"""
import argparse, hashlib, importlib.util, json, sys, time, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ENV_FILE = ROOT / ".env"
FLASH, GLM = "mistral-5-flash", "zai-glm-5-4"
ORDER = (FLASH, GLM)
CONFIG, ORDER_FILE = "round2_config.json", "run_order.json"
RUNNER = ROOT / "paid_round_2026-12-22" / "run_round_rev1.py"
RUNNER_SHA = "5761c5a945ca36b2c574a7d34a54990cbe75eca2746a4f7694c64ef2ed961cc8"
SETTINGS_SHA = "524d37e304a6a7c3bbeef2d49b13ad50ab9815784f0ae997aeebb846a6d3bd23"
TEST_DOCS = ("DOC-14", "DOC-08")
FIRST_SESSION = 10


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


for _p, _h in ((RUNNER, RUNNER_SHA), (HERE / "settings_round2.json", SETTINGS_SHA)):
    if sha(_p) != _h:
        raise SystemExit(f"STOP: {_p.name} hash differs from the pinned value; nothing imported")
SET = json.loads((HERE / "settings_round2.json").read_text(encoding="utf-8"))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect).open


def make(docs=None, replies=5):
    """A fresh copy of the rev1 runner with the two new models. docs=None = all 24 documents."""
    spec = importlib.util.spec_from_file_location("run_round_rev1_for_round2", RUNNER)
    r = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r)
    t = r.T
    t.SETTINGS = {m["id"]: m for m in SET["models"]}
    t.MODELS = {m["id"]: dict(route=m["route"], key_name="MISTRAL_API_KEY", price_in=m["price_in_per_million"] / 1e6,
                              price_out=m["price_out_per_million"] / 1e6) for m in SET["models"]}
    if tuple(t.MODELS) != ORDER or any(m["route"] != "mistral" for m in t.MODELS.values()):
        raise SystemExit("STOP: settings_round2.json does not hold exactly the two models")
    t.ORDER, t.TIMEOUT = ORDER, SET["timeout_s"]

    def prechecks(model, out_dir, allowlist, pins, say0):
        """Replaces paid_test_rev1.prechecks (its Mistral part allows only names with 'nano')."""
        if model not in ORDER:
            say0(f"[round2] REFUSED: {model} is not one of {', '.join(ORDER)}; nothing sent"); return None, 2
        bad = t.check_pins(pins)
        if bad:
            say0(f"[round2] REFUSED: pinned input hash differs or file missing: {', '.join(bad)}; nothing sent"); return None, 2
        return {}, None

    t.prechecks = prechecks
    r.ORDER, r.CONFIG = ORDER, CONFIG
    r.__file__ = str(HERE / "run_round2.py")                  # the logs record the hash of THIS script
    r.REPLIES = replies
    if docs:
        r.DOCS = tuple(docs)
    old = r.load_config

    def load_config(out_dir):
        c, h, err = old(out_dir)
        return c, h, err.replace("exactly the 4 models", "exactly the 2 models") if err else err

    r.load_config = load_config
    return r


R = make()                                                    # the study replies: this folder
Q = make(TEST_DOCS, 1)                                        # the test calls: test_calls/
T, M = R.T, R.M


def say(line):
    print(M.KeyScrub([]).text(line), flush=True)


def results(r, d, model):
    """{id: (result, checks or None)} of the last attempt of every id in a log."""
    out = {}
    for x in M.read_log(r.log_path(d, model)):
        if x.get("event") == "result":
            out[x["id"]] = (x, None)
        elif x.get("event") == "checks":
            out[x["id"]] = (out[x["id"]][0], x)
    return out


def usable(res, checks):
    i = (checks or {}).get("items") or {}
    return res.get("category") == "answered" and all(i.get(k) for k in ("parse_ok", "finish_ok", "under_max_tokens", "judge_input_built"))


def tests_passed(td, model):
    got = results(Q, td, model)
    return all(i in got and usable(*got[i]) for i in Q.ids_for())


def test_report(td):
    n = 0
    for m in ORDER:
        got = results(Q, td, m)
        for i in Q.ids_for():
            if i not in got:
                say(f"[test] {m} {i.split('|')[0]}: no result"); continue
            r, c = got[i]
            if r.get("http_status") != 200 or c is None:
                say(f"[test] {m} {i.split('|')[0]}: HTTP {r.get('http_status')} | {r.get('category')} | {T.one_line(r.get('error') or '', 300)} | "
                    f"finish {r.get('finish_reason')} | tokens in/out/thinking {r.get('prompt_tokens')}/{r.get('completion_tokens')}/{r.get('reasoning_tokens')} | ${r.get('cost_usd', 0):.6f}")
                continue
            k, ok = c["items"], usable(r, c)
            n += ok
            say(f"[test] {m} {i.split('|')[0]}: {'USABLE' if ok else 'NOT USABLE'} | served {r.get('model_returned')} | finish {r.get('finish_reason')} | tokens in/out/thinking "
                f"{r.get('prompt_tokens')}/{r.get('completion_tokens')}/{r.get('reasoning_tokens')} | {r.get('seconds')} s | ${r['cost_usd']:.6f} | "
                f"parse {c['parse']['status']} | problems {c['parse']['n_problems']} | copied {k['copied_found_n']}/{k['copied_total']} (recorded only)")
    say(f"[test] usable {n} of {2 * len(TEST_DOCS)} | spent ${Q.round_spent(td):.6f} of the test cap")
    return n


def projection(d):
    cfg = json.loads((Path(d) / CONFIG).read_text(encoding="utf-8"))
    for m in ORDER:
        rs = [r for r, _ in results(R, d, m).values() if r.get("completion_tokens") is not None]
        if not rs:
            continue
        mean = sum(r["cost_usd"] for r in rs) / len(rs)
        total, cap = mean * len(R.ids_for()), cfg["caps_usd"][m]
        worst = max(T.worst_case(m, T.build_prompt(x)) for x in R.DOCS)
        fits = total - mean + worst <= cap
        think = [r["reasoning_tokens"] for r in rs if r.get("reasoning_tokens") is not None]
        say(f"[projection] {m}: {len(rs)} replies | mean ${mean:.6f} | mean thinking {sum(think) / len(think) if think else 0:.0f} tokens"
            f"{'' if len(think) == len(rs) else ' (not reported for ' + str(len(rs) - len(think)) + ')'} | 120 replies at this mean ${total:.2f} | "
            f"{'fits' if fits else 'DOES NOT FIT'} the cap ${cap:g} (the last call needs ${worst:.2f} of room)")


def test_calls(td, env_file, opener, sleeper, retry):
    if any(Q.log_path(td, m).is_file() and any(s["state"] != "rejected" for s in Q.id_states(M.read_log(Q.log_path(td, m))).values()) for m in ORDER):
        say("[test] note: some test calls were already sent; only the ones never sent are sent now")
    for m in ORDER:
        n_sent = lambda: sum(x.get("event") == "started" for x in M.read_log(Q.log_path(td, m)))
        before = n_sent()
        code = Q.run_model(m, td, env_file, opener, sleeper, None, None, retry)
        got = results(Q, td, m)
        if code == 2 or (code and n_sent() == before) or any(r.get("category") == "auth" for r, _ in got.values()):
            say("[test] STOP: refused, no key, or the key was not accepted; nothing more is sent"); break
    return 0 if test_report(td) == 2 * len(TEST_DOCS) else 1


def main(argv=None, out_dir=HERE, env_file=ENV_FILE, opener=None, sleeper=time.sleep):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    g = ap.add_mutually_exclusive_group(required=True)
    for f in ("--make-order", "--status", "--test-dry-run", "--test-calls", "--test-report", "--dry-run", "--run", "--close"):
        g.add_argument(f, action="store_true")
    ap.add_argument("--model")
    ap.add_argument("--i-approve", action="store_true")
    ap.add_argument("--max-calls", type=int)
    ap.add_argument("--retry-rejected", action="store_true")
    a = ap.parse_args(argv)
    d, td = Path(out_dir), Path(out_dir) / "test_calls"
    opener = opener or OPENER
    if (a.model is not None) != (a.dry_run or a.run or a.close):
        say("[round2] REFUSED: --model goes with --dry-run, --run and --close, and only with them; nothing sent"); return 2
    if a.i_approve != (a.test_calls or a.run or a.close):
        say("[round2] REFUSED: --i-approve is needed for --test-calls, --run and --close, and only for them; nothing sent"); return 2
    if (a.max_calls is not None and not a.run) or (a.retry_rejected and not (a.run or a.test_calls)):
        say("[round2] REFUSED: --max-calls goes with --run, --retry-rejected with --run or --test-calls; nothing sent"); return 2
    if a.make_order:
        return max(R.make_order_mode(d), Q.make_order_mode(td))
    if a.status:
        code = R.status(d)
        if code == 0:
            for m in ORDER:
                say(f"[status] test calls of {m}: {'both usable' if tests_passed(td, m) else 'not both usable (--run is refused)'}")
            projection(d)
        return code
    if a.test_report:
        test_report(td); return 0
    if a.test_dry_run:
        return max(Q.dry_run(m, td, None) for m in ORDER)
    if a.test_calls:
        return test_calls(td, env_file, opener, sleeper, a.retry_rejected)
    if a.model not in ORDER:
        say(f"[round2] REFUSED: {a.model} is not one of {', '.join(ORDER)}; nothing sent"); return 2
    if a.dry_run:
        return R.dry_run(a.model, d, None)
    if a.close:
        return R.close_mode(a.model, d)
    if a.max_calls is not None and a.max_calls < 1:
        say("[round2] REFUSED: --max-calls must be 1 or more; nothing sent"); return 2
    if not tests_passed(td, a.model):
        say(f"[round2] REFUSED: the two test calls of {a.model} have not both given a usable reply; nothing sent"); return 2
    sent = sum(x.get("event") == "started" for x in M.read_log(R.log_path(d, a.model)))
    if sent < FIRST_SESSION and (a.max_calls is None or a.max_calls > FIRST_SESSION - sent):
        say(f"[round2] REFUSED: {sent} calls sent so far; give --max-calls {FIRST_SESSION - sent} or less, then look at the projection; nothing sent"); return 2
    code = R.run_model(a.model, d, env_file, opener, sleeper, None, a.max_calls, a.retry_rejected)
    projection(d)
    return code


if __name__ == "__main__":
    sys.exit(main())
