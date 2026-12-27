"""glm_32k_test.py (2026-12-27): 5 test calls to GLM 5.4 with a 32,000 output limit. NOT data. Uses run_round2.py (hash-pinned).
  python -I -B -X utf8 glm_32k_test.py --run --i-approve      5 documents, once each, one at a time
  python -I -B -X utf8 glm_32k_test.py --report LOGFILE       read only: any log of this round
Same request as the 4 test calls except max_tokens. Documents: DOC-14, DOC-08 and the first three other documents in GLM's fixed study
order (docs.json). A failed reply = the model answered but the reply is not usable. Stops after 2 failed replies, and at once on any
other problem (HTTP error, timeout, other model). Never re-sends. Spend: test_calls/ + this test + worst case stays within $1.50.
Runaway = 1,000 or more blank characters in a row in the reply. Writes only into glm_32k_test/.
"""
import hashlib, importlib.util, json, re, sys, time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SHA = "923b9a3028a86de157af199e51b6c18a36dd713ef37fa8736efd0d52a92ef0f7"
if hashlib.sha256((HERE / "run_round2.py").read_bytes()).hexdigest() != SHA:
    raise SystemExit("STOP: run_round2.py hash differs; nothing imported")
_s = importlib.util.spec_from_file_location("run_round2_for_glm32k", HERE / "run_round2.py")
N = importlib.util.module_from_spec(_s); _s.loader.exec_module(N)
GLM, LIMIT, TOTAL_CAP, MAX_FAILED = N.GLM, 32000, 1.50, 2
DOCS = json.loads((HERE / "glm_32k_test" / "docs.json").read_text(encoding="utf-8"))
G = N.make(DOCS, 1)
G.T.SETTINGS = {m: {**v, "max_tokens": LIMIT} for m, v in G.T.SETTINGS.items()}
G.__file__ = str(HERE / "glm_32k_test.py")
say = N.say


def valid_json(text):
    try:
        return isinstance(json.loads(text), dict)
    except (TypeError, ValueError):
        return False


def line(r, c):
    text = r.get("reply") or ""
    blank = max((len(x) for x in re.findall(r"\s+", text)), default=0)
    k = (c or {}).get("items") or {}
    return (f"{r['id']}: HTTP {r.get('http_status')} | {r.get('category')} | JSON {'valid' if valid_json(text) else 'NOT valid'} | cut off "
            f"{'YES' if r.get('category') == 'cut_off' else 'no'} ({r.get('finish_reason')}) | blank-line runaway {'YES' if blank >= 1000 else 'no'} (longest {blank}) | "
            f"tokens in/thinking/out {r.get('prompt_tokens')}/{r.get('reasoning_tokens')}/{r.get('completion_tokens')} | {r.get('seconds')} s | "
            f"${r.get('cost_usd', 0):.6f} | usable {'yes' if N.usable(r, c) else 'NO'} | copied {k.get('copied_found_n')}/{k.get('copied_total')}")


def pairs(path):
    out = {}
    for x in N.M.read_log(path):
        if x.get("event") == "result":
            out[(x["id"], x["attempt"])] = [x, None]
        elif x.get("event") == "checks":
            out[(x["id"], x["attempt"])][1] = x
    return list(out.values())


def run(d, td, env_file, opener, sleeper=time.sleep):
    if (d / "logs").exists():
        say("[glm32k] REFUSED: this test was already started; nothing sent"); return 2
    cap = json.loads((d / N.CONFIG).read_text(encoding="utf-8"))["round_cap_usd"]
    before = N.Q.round_spent(td)
    if before + cap > TOTAL_CAP:
        say(f"[glm32k] REFUSED: ${before:.4f} already spent + this cap ${cap} is over ${TOTAL_CAP}; nothing sent"); return 2
    failed = 0
    for n in range(1, len(DOCS) + 1):
        code = G.run_model(GLM, d, env_file, opener, sleeper, None, 1, False)
        got = pairs(G.log_path(d, GLM))
        if len(got) != n:
            say("[glm32k] STOP: no new reply was recorded (see above)"); return 1
        r, c = got[-1]
        say("[glm32k] " + line(r, c))
        if r["category"] not in ("answered", "cut_off", "empty", "unreadable_json"):
            say(f"[glm32k] STOP: other problem ({r['category']}); nothing more is sent"); return 1
        failed += not N.usable(r, c)
        if failed >= MAX_FAILED:
            say(f"[glm32k] STOP: {failed} failed replies"); break
    say(f"[glm32k] sent {n} of {len(DOCS)} | failed {failed} | this test ${G.round_spent(d):.6f} | all test calls ${before + G.round_spent(d):.6f} of ${TOTAL_CAP}")
    return 1 if failed else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--run", "--i-approve"]:
        sys.exit(run(HERE / "glm_32k_test", HERE / "test_calls", N.ENV_FILE, N.OPENER))
    if len(a) == 2 and a[0] == "--report":
        for r, c in pairs(a[1]):
            say(line(r, c))
        sys.exit(0)
    sys.exit("REFUSED: use --run --i-approve or --report LOGFILE")
