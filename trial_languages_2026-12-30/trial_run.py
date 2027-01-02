"""trial_run.py (2026-12-30, TRIAL, not study results): GLM 5.4 through Mistral on 16 translated documents, one reply each.

Run from this folder with  python -I -B -X utf8 trial_run.py ...
  --dry-run                              no key, no network, writes nothing
  --run --i-approve [--max-calls K]      PAID: sends the calls never sent before (the same command carries on after a stop)
  --run --i-approve --retry-refused      PAID: sends again only calls refused before any answer
  --report                               read only: progress, cost, copied sentences, replies not in English. No scores.

SAME REQUEST and rules as the English run: everything is glm54_mistral_run_2026-12-28/run_glm54_mistral_rev1.py itself (hash-pinned):
prompt v3, model zai-glm-5-4, limit 32,000, strict JSON format off, one user message, never sent twice, same stop rules.
Changed in memory only: the 16 documents (hash-locked), 1 reply each, the $3 cap, the worst case (every byte of the prompt counted as a
token), the copied-sentence check, and the language in every log line. Files go only into this folder.
"""
import argparse, hashlib, importlib.util, json, sys, time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = ROOT / "glm54_mistral_run_2026-12-28" / "run_glm54_mistral_rev1.py"
BASE_SHA = "0a6c7d965fc4d5e45d34c224c852bc6cd9e67bad15e5974585b9379f6a6d7205"
CAP, SEED = 3.0, 20261230
LABEL = "LANGUAGE TRIAL 2026-12-30: GLM 5.4, 16 translated documents x 1 reply. NOT main-study data."


def _load(name, path, want=None):
    b = Path(path).read_bytes()
    if want and hashlib.sha256(b).hexdigest() != want:
        raise SystemExit(f"STOP: {Path(path).name} hash differs from the pinned value; nothing imported")
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


C = _load("trial_common_r", HERE / "trial_common.py")
G = _load("glm54_mistral_base", BASE, BASE_SHA)
R, T, X, MODEL = G.R, G.T, G.X, G.MODEL
TEMPLATE = T.B.read_text(T.B.TEMPLATE)
_flaws, _append = T.flaws_for, R.append_synced

R.DOCS, R.REPLIES = C.CODES, 1
R.PROMPT_SHA = {c: v[2] for c, v in C.LOCKED.items()}
T.build_prompt = lambda code: C.build_prompt(TEMPLATE, code)
T.doc_text = C.doc_text
T.copied_check = C.copied_check
T.flaws_for = lambda code: _flaws(C.en_doc(code) if code in C.LOCKED else code)
T.worst_case = lambda model, prompt: (len(prompt.encode("utf-8")) + 200) * X.PRICE_IN + G.LIMIT * X.PRICE_OUT
G.CAP = CAP
G.ORDERS = R.make_order(SEED)["orders"]
G.IDS = G.ORDERS[MODEL]


def append(path, rec, scrub):
    """Every log line says: trial, language, English document, hash of the translated file."""
    rec = dict(rec, phase="trial")
    if rec.get("event") == "run_start":
        rec.update(label=LABEL, script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   common_sha256=hashlib.sha256((HERE / "trial_common.py").read_bytes()).hexdigest(), base_script_sha256=BASE_SHA)
    code = str(rec.get("id", ""))[:6]
    if code in C.LOCKED:
        rec.update(language=C.LANGS[C.lang(code)], english_doc=C.en_doc(code), document_sha256=C.LOCKED[code][1])
    _append(path, rec, scrub)


def prechecks(model, out_dir, pins, say, allowlist=None):
    bad = T.check_pins(pins)
    if bad:
        say(f"REFUSED: input file changed or missing: {', '.join(bad)}. Nothing sent."); return 2
    try:
        prompts = {c: T.build_prompt(c) for c in C.CODES}
    except (SystemExit, OSError) as e:
        say(f"REFUSED: {e}"); return 2
    if len(G.IDS) != 16 or {i[:6] for i in G.IDS} != set(C.CODES):
        say("REFUSED: the call list is wrong. Nothing sent."); return 2
    return dict(phase="trial"), None, G.ORDERS, prompts


def report(out_dir):
    recs = G.M.read_log(R.log_path(out_dir, MODEL)); st = R.full_states(out_dir, MODEL, G.ORDERS)
    n = {k: sum(s["state"] == k for s in st.values()) for k in ("done", "new", "rejected", "unclear")}
    last = {r["id"]: r for r in recs if r.get("event") == "result"}
    chk = {r["id"]: r for r in recs if r.get("event") == "checks"}
    good = [i for i, s in st.items() if s["state"] == "done" and i in chk and G.usable(last[i], chk[i]["parse"])]
    print(f"\nLANGUAGE TRIAL, GLM 5.4 | answered {n['done']} of 16 | never sent {n['new']} | refused {n['rejected']} | unclear {n['unclear']} | usable {len(good)}")
    for L, name in C.LANGS.items():
        print(f"{name}:")
        for i in sorted(x for x in st if x.startswith(L)):
            s, r = st[i]["state"], last.get(i, {})
            if s != "done":
                print(f"  {C.en_doc(i)}: {dict(new='not sent', rejected='REFUSED', unclear='NO ANSWER')[s]}" + (f" (HTTP {r.get('http_status')})" if r else "")); continue
            head = f"  {C.en_doc(i)}: {r['completion_tokens']} tokens, {r['seconds']} s, ${r['cost_usd']:.4f} | "
            if i not in good:
                why = [r["alarm"]] if r.get("alarm") else list(dict.fromkeys(r.get("rule_A_why", []) + chk.get(i, {}).get("parse", {}).get("issues", [])))
                print(head + f"NOT USABLE ({r['category']}): " + "; ".join(why)); continue
            p, cc = chk[i]["parse"], chk[i]["items"]["copied"]; lc = C.language_check(p["problems"], C.doc_text(i[:6]))
            print(head + f"usable | problems {p['n_problems']} | copied sentences found {sum(c['found'] for c in cc)}/{len(cc)}, "
                  f"exact {sum(c['exact'] for c in cc)}/{len(cc)} | language: {lc['verdict']}")
            for x in lc["items"]:
                if x["verdict"] != "English":
                    print(f"      problem {x['n']}: {x['verdict']} ({x['why']})")
            for w in p.get("warnings", []):
                print(f"      WARNING: {w}")
    print(f"Spent: ${R.model_spent(out_dir, MODEL):.4f} of ${CAP:g}, worked out from tokens (a call without an answer counts at its worst case)")
    stops = [r for r in recs if r.get("event") == "stop"]
    if stops:
        print(f"Last stop: {stops[-1]['reason']}")
    if (Path(out_dir) / R.ALARM).exists():
        print("ALARM_STOP.json exists: every run is refused until you decide")
    return 0


R.append_synced, R.prechecks, G.prechecks, G.report = append, prechecks, prechecks, report


def dry_run(out_dir):
    pre = prechecks(MODEL, out_dir, None, print)
    if pre == 2:
        return 2
    w = {i: T.worst_case(MODEL, pre[3][i[:6]]) for i in G.IDS}
    print("Request:", json.dumps(X.build_body("(the built prompt)")), "to", X.URL)
    for k, i in enumerate(G.IDS, 1):
        print(f"{k:>2}. {i} = {C.LANGS[C.lang(i)]} {C.en_doc(i)} | file and prompt match their locked hashes | worst case ${w[i]:.4f}")
    st = R.full_states(out_dir, MODEL, G.ORDERS)
    print(f"Worst case of all 16: ${sum(w.values()):.2f} | cap ${CAP:g} | already spent ${R.model_spent(out_dir, MODEL):.4f} | "
          f"not sent yet: {sum(s['state'] == 'new' for s in st.values())} of 16. Nothing was sent.")
    return 0


def main(argv=None, out_dir=HERE, env_file=ROOT / ".env", opener=None, sleeper=time.sleep):
    ap = argparse.ArgumentParser(allow_abbrev=False); g = ap.add_mutually_exclusive_group(required=True)
    for x in ("--dry-run", "--run", "--report"):
        g.add_argument(x, action="store_true")
    ap.add_argument("--i-approve", action="store_true"); ap.add_argument("--retry-refused", action="store_true"); ap.add_argument("--max-calls", type=int)
    a = ap.parse_args(argv); out_dir = Path(out_dir)
    if a.i_approve != a.run or (not a.run and (a.retry_refused or a.max_calls is not None)) or (a.max_calls is not None and a.max_calls < 1):
        print("REFUSED: --run needs --i-approve; --max-calls (1 or more) and --retry-refused go only with --run. Nothing sent."); return 2
    try:
        G.M.read_log(R.log_path(out_dir, MODEL))
    except ValueError:
        print("REFUSED: a line in the log is broken. Your decision is needed. Nothing sent."); return 2
    if a.dry_run:
        return dry_run(out_dir)
    if a.report:
        return report(out_dir)
    if (out_dir / "parsed").exists():
        print("REFUSED: parsed/ exists, so the run is closed. Nothing sent."); return 2
    return R.run_model(MODEL, out_dir, env_file, opener or X.G.default_opener(), sleeper, None, a.max_calls, a.retry_refused)


if __name__ == "__main__":
    sys.exit(main())
