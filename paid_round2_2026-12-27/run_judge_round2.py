"""run_judge_round2.py (paid_round2_2026-12-27, PILOT): the SAME frozen judge as the first paid round, for the 240 new replies.

  python -I -B -X utf8 run_judge_round2.py --dry-run
  python -I -B -X utf8 run_judge_round2.py --run --i-approve --model zai-glm-5-3-flash [--max-calls N] [--retry-failed]

Sending, spend log, retries, stop rules and answer checks are run_judge_v9.py itself (hash-pinned, unchanged): model
zai-glm-5-3-flash on Mistral's API, temperature 0, json_object, reasoning_effort high, max_tokens 65536, 18 a minute, 1,800 s.
Changed in memory only: the replies (judge_inputs/ here), the run folder (judge_runs/ here), its own $1 cap, and the leak words
(the two new models added). The made-up test call and the 30 check replies of v9 are not repeated: same judge, same settings.
SEALED: only counts, failures, tokens and spend are shown. No option opens, compares or prints answers.
Exit codes: 0 finished or --max-calls reached | 2 refused or alarm | 3 stopped early.
"""
import argparse, copy, hashlib, importlib.util, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V9 = HERE.parent / "paid_round_2026-12-22" / "judge_v9" / "run_judge_v9.py"
V9_SHA = "db540868d99ccb6b8c0d6ad29f651c1f15d3acd8b0b9bac504e91cec3749152e"
CAP_UNITS = 100_000_000                                   # $1 (1 unit = 0.00000001 dollar)
SET = "round2"
if hashlib.sha256(V9.read_bytes()).hexdigest() != V9_SHA:
    raise SystemExit("STOP: run_judge_v9.py hash differs from the pinned value; nothing imported")
_spec = importlib.util.spec_from_file_location("run_judge_v9_for_round2", V9)
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
V.CFG = {**V.CFG, "cap_units": CAP_UNITS}
V.v8.STUDY_MODELS = tuple(V.v8.STUDY_MODELS) + ("mistral-5-flash", "zai-glm-5-4")
V.v8.MODEL_WORDS = tuple(V.v8.MODEL_WORDS) + ("glm", "zai", "z-ai", "zhipu")
_V8CFG = copy.deepcopy(V.v8.CFG)
say, usd = V.say, V.usd


def load_jobs(d):
    p, mp = d / "judge_inputs" / "judge_inputs_round.jsonl", d / "judge_inputs" / "meta.json"
    if not p.is_file() or not mp.is_file():
        raise SystemExit("REFUSED: judge_inputs/ missing; do parse_round2.py first")
    meta = json.loads(mp.read_text(encoding="utf-8"))
    if not 1 <= meta["n_replies"] <= 240:
        raise SystemExit(f"STOP: {meta['n_replies']} blind replies, expected 1 to 240")
    cfg = copy.deepcopy(_V8CFG)
    cfg["inputs"]["replies"] = {"path": str(p.resolve()), "sha256": meta["sha256"]}
    cfg["n_replies"] = meta["n_replies"]
    V.v8.CFG, V.SETS = cfg, {SET: meta["n_replies"]}
    V.v8.check_inputs()
    builder, validate = V.v8.load_module("message_builder"), V.v8.load_module("validator").validate
    flaws, flaw_ids = V.v8.load_flaws()
    n_same, bad = V.v8.practice_differences(builder, flaws)
    if bad or n_same != 20:
        raise SystemExit("STOP: the builder does not give the 20 practice messages")
    jobs = V.v8.build_jobs(builder, flaws)
    hits, _ = V.v8.leak_check(jobs, flaw_ids)
    if hits:
        raise SystemExit(f"STOP: leak check: {len(hits)} hit(s); nothing saved, nothing sent")
    say(f"[messages] {len(jobs)} built, leak check 0 hits")
    return jobs, validate


def main(argv=None, out_dir=HERE):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true"); g.add_argument("--run", action="store_true")
    ap.add_argument("--i-approve", action="store_true")
    ap.add_argument("--model")
    ap.add_argument("--max-calls", type=V.positive)
    ap.add_argument("--retry-failed", action="store_true")
    a = ap.parse_args(argv)
    if a.dry_run and (a.i_approve or a.model or a.max_calls or a.retry_failed):
        raise SystemExit("REFUSED: --dry-run takes nothing else")
    if a.run and (not a.i_approve or a.model != V.MODEL):
        raise SystemExit(f"REFUSED: --run needs --i-approve and --model {V.MODEL} (the one judge)")
    d = Path(out_dir)
    V.RUNS = d / "judge_runs"
    if (V.RUNS / "ALARM_STOP.json").is_file():
        raise SystemExit("REFUSED: judge_runs/ALARM_STOP.json exists. Look into it first.")
    saved = V.RUNS / SET / "messages.jsonl"
    if a.dry_run and saved.exists():
        raise SystemExit("REFUSED: messages.jsonl already exists; never overwritten")
    jobs, validate = load_jobs(d)
    text = V.messages_bytes(jobs)
    if a.dry_run:
        saved.parent.mkdir(parents=True, exist_ok=True)
        with open(saved, "xb") as fh:
            fh.write(text)
        w = [V.worst_units(j) for j in jobs]
        say(f"[saved] judge_runs/{SET}/messages.jsonl sha256 {V.sha(text)}")
        say(f"[settings] {json.dumps(V.settings())}")
        say(f"[cost] worst case per call {usd(min(w))} to {usd(max(w))} | cap {usd(CAP_UNITS)} | nothing sent, key not loaded")
        return 0
    if not saved.is_file() or saved.read_bytes() != text:
        raise SystemExit("REFUSED: saved messages missing or different; do the dry run first")
    lock = V.RUNS / "run.lock"
    try:
        with open(lock, "x", encoding="utf-8") as fh:
            fh.write(V.now_iso())
    except FileExistsError:
        raise SystemExit("REFUSED: judge_runs/run.lock exists: another run is going, or one crashed. Look into it first.")
    try:
        ledger = V.Ledger()
        key = V.mc.load_mistral_key(V.ENV_FILE)[V.mc.KEY_NAME]
        if not key:
            raise SystemExit("STOP: MISTRAL_API_KEY not found; nothing sent")
        r = V.Runner(SET, key, validate, ledger, a.max_calls, a.retry_failed)
        elig = r.eligible()
        todo = [j for j in jobs if (j["code"] in elig if a.retry_failed else j["code"] not in r.recs)]
        before = ledger.total()
        say(f"[plan] {'later round, technical failures only' if a.retry_failed else 'not yet sent'}: {len(todo)} | spent before {usd(before)}")
        r.run(todo)
        ok = sum(any(x["status"] == "ok" for x in rs) for rs in r.recs.values())
        say(f"=== summary === usable {ok}/{len(jobs)}, with a record {len(r.recs)}, open to the later round {len(r.eligible())} | this session "
            f"{usd(ledger.total() - before)}, in all {usd(ledger.total())} | answers only in judge_runs/{SET}/calls.jsonl (SEALED)")
        return 2 if r.alarm else 3 if r.stopped else 0
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
