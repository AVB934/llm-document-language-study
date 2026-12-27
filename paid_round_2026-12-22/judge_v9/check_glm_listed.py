"""check_glm_listed.py (2026-12-26): does the Mistral key list the exact model zai-glm-5-3-flash?

  python -I -X utf8 check_glm_listed.py --run      ONE free GET of the model list. No prompt, no generation.

* Key loading and key hiding are reused from ../../mistral_check_2026-12-21/mistral_check.py (hash-pinned, unchanged).
  The key, any part of it and its length are never printed or saved.
* Only an exact id counts as listed (zai-glm-5-3 or zai-glm-5-3-flash-x do not).
* Printed and logged: HTTP status, number of models, listed yes/no, and that one model's facts if the list gives them.
* One attempt, no retry, redirects not followed. Refused once a run has found the model; allowed again otherwise.
* Log (append only): check_glm_listed_log.jsonl in this folder.
Exit codes: 0 listed | 1 check failed | 2 refused | 3 list read, model not in it.
"""
import argparse, hashlib, importlib.util, json, sys, time, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
MODEL = "zai-glm-5-3-flash"
URL = "https://api.mistral.ai/v1/models"
LOG = "check_glm_listed_log.jsonl"
OLD = ROOT / "mistral_check_2026-12-21" / "mistral_check.py"
OLD_SHA = "570339bf293b0a5aa60e9b96984709168f002a3e32437db03c9c4276d7d2972f"
FACTS = ("max_context_length", "default_model_temperature", "deprecation")

if hashlib.sha256(OLD.read_bytes()).hexdigest() != OLD_SHA:
    raise SystemExit("STOP: mistral_check.py hash differs from the pinned value; nothing imported")
_spec = importlib.util.spec_from_file_location("mistral_check_readonly", OLD)
mc = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(mc)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect becomes an HTTP error, so the key is never passed on to another address."""
    def redirect_request(self, *a, **k):
        return None


def model_facts(entry):
    """Only fixed, simple fields of the one model: yes/no capabilities, context length, default temperature, deprecation."""
    facts = {}
    caps = entry.get("capabilities")
    if isinstance(caps, dict):
        for k in sorted(caps):
            if isinstance(caps[k], bool):
                facts[f"capability {k}"] = "yes" if caps[k] else "no"
    for k in FACTS:
        if k in entry and (entry[k] is None or isinstance(entry[k], (str, int, float))):
            facts[k] = "none given" if entry[k] is None else str(entry[k])
    return facts


def run(env_file=mc.ENV_FILE, out_dir=HERE, opener=None):
    opener = opener or urllib.request.build_opener(NoRedirect).open
    log = Path(out_dir) / LOG
    if any(r.get("outcome") == "listed" for r in mc.read_log(log)):
        print(f"REFUSED: an earlier run already found the model (see {LOG}); nothing sent", flush=True)
        return 2
    key = mc.load_mistral_key(env_file)[mc.KEY_NAME]
    scrub = mc.KeyScrub([key]); say = mc.sayer(scrub)

    def done(code, outcome, **kw):
        mc.append_log(log, dict(t=mc.now(), check="glm_listed", url=URL, model=MODEL, outcome=outcome, **kw), scrub)
        say(f"logged to {LOG}")
        return code

    if not key:
        say("STOP: MISTRAL_API_KEY not found; nothing sent")
        return done(1, "no_key")
    say(f"request: GET {URL} (free, no prompt, no generation)")
    req = urllib.request.Request(URL, method="GET", headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
    t0 = time.monotonic()
    status, body, err = mc.send(opener, req)
    secs = round(time.monotonic() - t0, 2)
    say(f"HTTP status: {status if status is not None else 'none (no response)'}")
    if status != 200:
        text = err if status is None else body.decode("utf-8", "replace")
        e = mc.safe_name(mc.short(scrub.text(text), 300), 300)
        say(f"error (key hidden): {e}")
        say("STOP: check failed, no retry")
        return done(1, "no_response" if status is None else "http_error", http_status=status, error=e, seconds=secs)
    try:
        data = json.loads(body.decode("utf-8"))["data"]
        if not isinstance(data, list) or not data or not all(isinstance(d["id"], str) for d in data):
            raise ValueError
    except Exception:
        say("STOP: the reply is not a readable model list, no retry")
        return done(1, "bad_list", http_status=status, seconds=secs)
    hits = [d for d in data if d["id"] == MODEL]
    say(f"models in list: {len(data)}")
    say(f"{MODEL} listed (exact name): {'yes' if hits else 'NO'}")
    if not hits:
        return done(3, "not_listed", http_status=status, n_models=len(data), seconds=secs)
    facts = {mc.safe_name(k): mc.safe_name(v) for k, v in model_facts(hits[0]).items()}
    for k, v in facts.items():
        say(f"  {k}: {v}")
    if not facts:
        say("  no capability fields given")
    return done(0, "listed", http_status=status, n_models=len(data), facts=facts, seconds=secs)


def main(argv=None, **kw):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--run", action="store_true", required=True, help="send the one free GET")
    ap.parse_args(argv)
    return run(**kw)


if __name__ == "__main__":
    sys.exit(main())
