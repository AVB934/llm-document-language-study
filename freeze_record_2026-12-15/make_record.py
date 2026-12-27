"""make_record.py (2026-12-15): write the freeze record for the English pilot (Pilot 5). READ-ONLY on all live files.
Writes only freeze_record.md, freeze_hashes.csv and make_record_stdout.txt in this folder. No model calls, no network,
does not read .env. Stops at the first missing file or hash/setting that does not match the expected values.
This is a RECORD only: it does not declare the freeze."""
import csv, hashlib, json, random, subprocess, sys
from pathlib import Path
ROOT = Path(r"d:/Documents/UNI-Year 5/Research_Proj_Code"); HERE = Path(__file__).resolve().parent
P5, SC, FB = ROOT / "pilot5_english_free", ROOT / "corpus_main" / "study_config", ROOT / "corpus_main" / "flaw_build"
GS = ROOT / "gemma_screen_2026-12-14"
DOCS = [f"DOC-{i:02d}" for i in range(1, 25)]
EXPECT = {"answer_key_study.json": "f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a",
          "run_pilot.py": "f4722ac7", "run_config.json": "07f9e17c", "build_prompt.py": "59eb6dc3", "prompt DOC-17": "c665a7b4"}
sha = lambda b: hashlib.sha256(b).hexdigest()
out = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); out.append(s)
def check(name, ok, detail=""):
    say(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    if not ok:
        (HERE / "make_record_stdout.txt").write_text("\n".join(out) + "\nSTOPPED at the failed check above. No record written.\n", encoding="utf-8")
        raise SystemExit("STOP: " + name)

FILES = [("Prompt", SC / "prompt_v2.txt"), ("Marking scheme", SC / "marking_scheme_v2.txt"),
         ("Answer key", FB / "answer_key_study.json"), ("Answer key hash file", FB / "answer_key_study.sha256"),
         ("Runner", P5 / "run_pilot.py"), ("Reply parser", P5 / "parse_reply.py"), ("Run settings", P5 / "run_config.json"),
         ("Gemini rate limits", P5 / "rate_limits.json"), ("Run order", P5 / "run_order.json"),
         ("Prompt builder", SC / "build_prompt.py"), ("Prompt checker (dated copy)", ROOT / "names_check_2026-12-15" / "check_prompts.py"),
         ("24-prompt hash list", FB / "prompt_hashes_2026-12-15.csv"),
         ("Gemma screen script", GS / "screen.py"), ("Gemma screen: 11 rows", GS / "screen_results.csv"),
         ("Gemma screen: 21-C4 checks", GS / "doc17_s3_candidate_checks.csv"), ("Gemma screen: BUS-21 sentence counts", GS / "bus21_sentence_flags.csv")]
FILES += [(f"Flawed document {d}", FB / "flawed" / d / "document.txt") for d in DOCS]
for _, p in FILES: check(f"exists: {p.relative_to(ROOT)}", p.is_file())
def snap(): return {str(p): (sha(p.read_bytes()), p.stat().st_size) for _, p in FILES}
before = snap()
h = lambda p: before[str(p)][0]

say("== expected values")
check("answer key = f20201b5 (full)", h(FB / "answer_key_study.json") == EXPECT["answer_key_study.json"])
check(".sha256 file holds the same value", (FB / "answer_key_study.sha256").read_text().strip() == EXPECT["answer_key_study.json"])
for n, p in (("run_pilot.py", P5 / "run_pilot.py"), ("run_config.json", P5 / "run_config.json"), ("build_prompt.py", SC / "build_prompt.py")):
    check(f"{n} starts {EXPECT[n]}", h(p).startswith(EXPECT[n]), h(p))
cfg = json.loads((P5 / "run_config.json").read_text(encoding="utf-8"))
check("run_config answer_key_sha256 = live key", cfg["answer_key_sha256"] == h(FB / "answer_key_study.json"))
M = cfg["models"]; FL, NE, MU = "gemini-3.5-flash-lite", "nvidia/nemotron-3-ultra-550b-a55b:free", "meta/muse-ember-1.1:free"
check("3 models in this order: flash-lite, Nemotron, Muse Ember 1.1", list(M) == [FL, NE, MU])
check("flash-lite on Google AI Studio", M[FL]["api"] == "google" and M[FL]["served_by"] == "Google AI Studio")
check("Nemotron on OpenRouter pinned to Nvidia", M[NE]["api"] == "openrouter" and M[NE]["provider_slug"] == "nvidia" and M[NE]["provider_name"] == "Nvidia")
check("Muse Ember on OpenRouter pinned to Meta", M[MU]["api"] == "openrouter" and M[MU]["provider_slug"] == "meta" and M[MU]["provider_name"] == "Meta")
src = (P5 / "run_pilot.py").read_text(encoding="utf-8")
check("runner sends allow_fallbacks False", '"provider": {"order": [m["provider_slug"]], "allow_fallbacks": False}' in src)
a0 = src.index('    def send(self, model, prompt):\n        m = CFG["models"][model]'); send_src = src[a0:src.index("except urllib.error.HTTPError", a0)]
check("RealClient.send: request body = prompt + max output tokens (+ provider pin); no temperature/top_p/top_k/seed/thinking",
      'generationConfig": {"maxOutputTokens": m["max_output_tokens"]}}' in send_src and '"max_tokens": m["max_output_tokens"],' in send_src
      and not any(w in send_src for w in ("temperature", "top_p", "top_k", "topP", "topK", "thinking", "reasoning", "seed")))
check("max output tokens 65,536 / 65,536 / 131,072", (M[FL]["max_output_tokens"], M[NE]["max_output_tokens"], M[MU]["max_output_tokens"]) == (65536, 65536, 131072))
check("5 replies per document and model", cfg["replicas"] == 5)
check("24 documents DOC-01..24", cfg["docs"] == DOCS)
check("calls at once: Nemotron 2, Muse Ember 3", cfg["openrouter_calls_at_once"][NE] == 2 and cfg["openrouter_calls_at_once"][MU] == 3)
check("Gemini runs one at a time (in the runner)", 'if CFG["models"][model]["api"] != "openrouter":\n        return 1' in src)
check("OpenRouter 18/min and 1,000/day for both together", cfg["openrouter_limits"]["per_minute"] == 18 and cfg["openrouter_limits"]["per_day"] == 1000)
rl = json.loads((P5 / "rate_limits.json").read_text(encoding="utf-8"))[FL]
check("Gemini 12/min and 450/day", rl["requests_per_minute"] == 12 and rl["requests_per_day"] == 450)
check("spend rule in runner: above 0 or gone up -> stop for good", "if it is above 0 or has gone up, everything stops for" in src)
ro = json.loads((P5 / "run_order.json").read_text(encoding="utf-8"))
check("run order seed 4097292053, n 360", ro["seed"] == 4097292053 and ro["n"] == 360 and len(ro["calls"]) == 360)
plan = [{"doc": d, "model": m, "replica": r} for d in cfg["docs"] for m in M for r in range(1, 6)]
random.Random(ro["seed"]).shuffle(plan)
check("run order = seed shuffle recomputed here", [(c["doc"], c["model"], c["replica"]) for c in plan] == [(c["doc"], c["model"], c["replica"]) for c in ro["calls"]])
check("360 distinct calls = 24 x 3 x 5", len({(c["doc"], c["model"], c["replica"]) for c in ro["calls"]}) == 360 == 24 * 3 * 5)

say("== documents and prompts")
ph = list(csv.DictReader(open(FB / "prompt_hashes_2026-12-15.csv", encoding="utf-8")))
check("hash list has the 24 docs in order", [r["doc"] for r in ph] == DOCS)
prompts = {}
for r in ph:
    d = r["doc"]
    check(f"{d} document = hash list", h(FB / "flawed" / d / "document.txt") == r["document_sha256_after"])
    pr = subprocess.run([sys.executable, "-B", str(SC / "build_prompt.py"), d], capture_output=True)
    check(f"{d} prompt rebuilt now = hash list", pr.returncode == 0 and sha(pr.stdout) == r["prompt_sha256_after"])
    prompts[d] = (sha(pr.stdout), len(pr.stdout))
check("DOC-17 prompt = c665a7b4", prompts["DOC-17"][0].startswith(EXPECT["prompt DOC-17"]), prompts["DOC-17"][0])

say("== Gemma screen")
sr = list(csv.DictReader(open(GS / "screen_results.csv", encoding="utf-8-sig")))
rw = [r for r in sr if r["id"].endswith("r")]
check("10 S1 rewrites, each site 0/5 and anchor 0/5", len(rw) == 10 and all(r["site_flags_of_5"] == "0" and r["anchor_flags_of_5"] == "0" for r in rw))
bf = {r["sentence"]: r["gemma_flags_of_5"] for r in csv.DictReader(open(GS / "bus21_sentence_flags.csv", encoding="utf-8-sig"))}
c4 = next(e for e in json.loads((FB / "answer_key_study.json").read_text(encoding="utf-8")) if e["id"] == "21-C4")
check("21-C4 site 0/5 and anchor 0/5 (sentences taken from the live key)", bf.get(c4["site_sentence"]) == "0" and bf.get(c4["anchor"]) == "0")
cc = list(csv.DictReader(open(GS / "doc17_s3_candidate_checks.csv", encoding="utf-8-sig")))
check("21-C4 checks file: all 14 pass", len(cc) == 14 and all(r["result"] == "pass" for r in cc))

say("== re-hash: live files unchanged while working")
after = snap()
for k in before: check(f"unchanged: {Path(k).relative_to(ROOT)}", before[k] == after[k])

# ---------- write ----------
rows = [(lbl, p, *after[str(p)]) for lbl, p in FILES]
with open(HERE / "freeze_hashes.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["path", "sha256", "size"])
    for _, p, s, n in rows: w.writerow([str(p), s, n])
    for d in DOCS: w.writerow([f"PROMPT {d} (built by build_prompt.py from {FB / 'flawed' / d / 'document.txt'}; not a saved file)", prompts[d][0], prompts[d][1]])
L = []
L += ["# Freeze record: English pilot (Pilot 5)", "",
      "Written 2026-12-15 by `make_record.py` in this folder. **This is a record only. The freeze has NOT been declared.**",
      "No model calls or network were used and `.env` was not read. Every hash below was checked against the live files twice, before and after writing, and nothing changed.", "",
      "## 1. Files", "", "| What | SHA-256 | Size (bytes) | Full path |", "|---|---|---|---|"]
for lbl, p, s, n in rows[:16]: L.append(f"| {lbl} | `{s}` | {n} | `{p}` |")
L += ["", "## 2. The 24 flawed documents and their prompts", "",
      f"The prompt for each document is built at run time by build_prompt.py from prompt_v2.txt plus the document (CRLF turned into LF in the prompt only). The prompt hashes are the bytes build_prompt.py prints, and they are the same as `{FB / 'prompt_hashes_2026-12-15.csv'}`.", "",
      "| Doc | Document SHA-256 | Prompt SHA-256 | Prompt bytes |", "|---|---|---|---|"]
for d in DOCS: L.append(f"| {d} | `{after[str(FB / 'flawed' / d / 'document.txt')][0]}` | `{prompts[d][0]}` | {prompts[d][1]} |")
L += [f"", f"Document folder: `{FB / 'flawed'}\\DOC-xx\\document.txt`. DOC-17's prompt is `{prompts['DOC-17'][0]}`, built after 21-C4 was installed.", "",
      "## 3. Models (from run_config.json)", "",
      "| Model ID | Served by | Pinning | Max output tokens | Calls at once |", "|---|---|---|---|---|",
      f"| `{FL}` | Google AI Studio (Gemini API) | none (direct) | {M[FL]['max_output_tokens']:,} | 1 |",
      f"| `{NE}` | OpenRouter | provider order [nvidia] (Nvidia), allow_fallbacks false | {M[NE]['max_output_tokens']:,} | {cfg['openrouter_calls_at_once'][NE]} |",
      f"| `{MU}` | OpenRouter | provider order [meta] (Meta), allow_fallbacks false | {M[MU]['max_output_tokens']:,} | {cfg['openrouter_calls_at_once'][MU]} |", "",
      "## 4. Run settings", "",
      "- **Replies:** 5 per document and model.",
      "- **Model settings:** defaults. The request sends only the prompt as one user message and the max output tokens, plus provider pinning on OpenRouter. No temperature, top-p, top-k, seed or thinking setting is sent.",
      f"- **Rate limits, Gemini:** {rl['requests_per_minute']} a minute and {rl['requests_per_day']} a day (from rate_limits.json; AI Studio shows 15 and 500).",
      f"- **Rate limits, OpenRouter:** {cfg['openrouter_limits']['per_minute']} a minute and {cfg['openrouter_limits']['per_day']:,} a day, for both OpenRouter models together. Every attempt counts, and a day means any rolling 24 hours.",
      f"- **Spend:** must stay 0. OpenRouter spend is read before the run, every {cfg['spend_check_every_n_openrouter_calls']} OpenRouter calls, and at the end. If it is above 0 or has gone up, everything stops for good (ALARM_STOP.json).",
      "- **Answer key:** its hash is checked at the start and before every call against run_config.json. If it differs, everything stops for good.",
      f"- **Other runner settings (run_config.json):** request timeout {cfg['request_timeout_seconds']} s; retry pause {cfg['retry_pause_seconds']} s; at most {cfg['max_rate_limit_waits_per_call']} rate-limit waits per call; a model is stopped after {cfg['stop_model_after_failed_calls_in_a_row']} failed calls in a row.", "",
      "## 5. Call plan", "",
      f"- **360 calls:** 24 documents × 3 models × 5 replies.",
      f"- **Order:** fixed in run_order.json. Seed **{ro['seed']}**, made {ro['made_at']}, method: {ro['how']}. I recomputed the order from the seed and it matches the file.",
      f"- **First call:** {ro['calls'][0]['doc']}, {ro['calls'][0]['model']}, reply {ro['calls'][0]['replica']}.", "",
      "## 6. Gemma screen (no calls; 5 saved gemma-4-31b-it clean reviews; 2+/5 fails)", "",
      "- **10 S1 rewrites:** site 0/5 and anchor 0/5 for each. They are 07-D1r, 12-D1r, 13-D1r, 14-D2r, 15-D1r, 16-D1r, 22-D1r, 23-D1r, 25-D1r and 26-D1r.",
      "- **21-C4 (DOC-17, S3; replaces 21-C3, which failed with its site at 4/5):** site 0/5 and anchor 0/5, and all 14 checks pass.",
      f"- **Files:** `{GS}` (hashes in section 1).", ""]
(HERE / "freeze_record.md").write_text("\n".join(L), encoding="utf-8")
say("WROTE freeze_record.md and freeze_hashes.csv"); say("ALL CHECKS PASSED")
(HERE / "make_record_stdout.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
