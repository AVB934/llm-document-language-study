"""parse_glm54.py (2026-12-28, PILOT): blind judge inputs for the 120 GLM 5.4 replies of the Mistral run, with the new problem split.

  python -I -B -X utf8 parse_glm54.py --parse --i-approve        writes parsed/ and judge_inputs/ (never overwrites)

Each saved raw reply is read again with count_fix_2026-12-27/parse_reply_v3b.py and must equal the run log. The files, blind codes, judge
message and leak check are made by paid_round_2026-12-22/parse_round.py (hash-pinned, unchanged), as for Mistral 5 Flash. Changed in memory
only: one model, the reader, the seed, the code prefix (V-XXXX) and the leak words (GLM names added, as in round 2).
If one check fails, nothing is written. Offline: no network, no key, no .env, no judge answer. Prints counts and hashes only, no scores.
"""
import csv, hashlib, importlib.util, io, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUN = ROOT / "glm54_mistral_run_2026-12-28"
LOG_SHA = "394831ec68b1cf33527b68a07f7d3d848dd2a9b7cce3f7dac56c6f9887981c2c"
MODEL, SEED = "zai-glm-5-4", 20261228
CODE = {"parse_round": (ROOT / "paid_round_2026-12-22" / "parse_round.py", "43ddc332c458f02887c6e0d79df843016d71c3fbd1a428819afdc735d8b0a450"),
        "v3b": (ROOT / "count_fix_2026-12-27" / "parse_reply_v3b.py", "4f2e1183973c3beded22f0b29253337e828e1fa6aa6f973ed4172b11f954fa6f")}
LEAK_WORDS = ("qwen", "qwen4", "mistral", "nano", "gemini", "flash", "lite", "alibaba", "glm", "zai", "z-ai", "zhipu")
sha = lambda b: hashlib.sha256(b).hexdigest()


def load(name):
    path, want = CODE[name]
    if sha(path.read_bytes()) != want:
        raise SystemExit(f"STOP: {path.name}: hash differs from the pinned value; nothing imported")
    sp = importlib.util.spec_from_file_location(name + "_readonly", path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


PR, V3B = load("parse_round"), load("v3b")
R, T = PR.R, PR.T
ALL_MODELS = tuple(R.ORDER) + ("mistral-5-flash", MODEL, "z-ai/glm-5.4")
R.ORDER = (MODEL,)
PR.CODE_SEED, PR.LEAK_WORDS = SEED, LEAK_WORDS
PR.LEAK_RES = [(w, PR._word_re(w)) for w in ALL_MODELS + LEAK_WORDS]
_codes = PR.make_codes
PR.make_codes = lambda ids: {i: "V-" + c[2:] for i, c in _codes(ids).items()}


def collect(run, log_sha):
    """-> (rows for parse_round.build, problems found). The raw file, the log and a fresh reading must agree for every reply."""
    log = run / "logs" / f"{MODEL}.jsonl"
    b = log.read_bytes()
    if sha(b) != log_sha:
        return [], ["the run log differs from the pinned hash"]
    if (run / "round.lock").exists() or (run / "ALARM_STOP.json").exists():
        return [], ["round.lock or ALARM_STOP.json exists in the run folder"]
    recs = [json.loads(x) for x in b.decode("utf-8").splitlines() if x.strip()]
    want = {f"{d}|r{n}" for d in R.DOCS for n in range(1, R.REPLIES + 1)}
    res, chk, bad = {}, {}, []
    for r in recs:
        if r["event"] in ("result", "checks"):
            to = res if r["event"] == "result" else chk
            if r["id"] in to:
                bad.append(f"{r['id']}: more than one {r['event']} record")
            to[r["id"]] = r
    if set(res) != want or set(chk) != want:
        return [], bad + ["the log does not hold exactly 24 documents x 5 replies"]
    if {p.name for p in (run / "raw" / MODEL).iterdir()} != {Path(r["raw_file"]).name for r in res.values()}:
        bad.append("the raw folder does not hold exactly the files named in the log")
    rows = []
    for i in sorted(want):
        r = res[i]
        doc, n = i.split("|r")
        raw = (run / r["raw_file"]).read_bytes()
        if sha(raw) != r["raw_sha256"]:
            bad.append(f"{i}: raw file differs from the log"); continue
        if r["category"] != "answered" or r["rule_A"] is not True or r["model_returned"] != MODEL:
            bad.append(f"{i}: not a usable reply of this model"); continue
        ch = json.loads(raw)["choices"][0]
        text = T.read_parts(ch["message"]["content"])[0]
        rep = V3B.parse(text, finish_reason=ch["finish_reason"])
        if text != r["reply"] or PR._norm(rep) != chk[i]["parse"]:
            bad.append(f"{i}: a fresh reading differs from the log"); continue
        if rep["status"] != "ok" or rep["n_problems"] != len(rep["problems"]) or rep["total"] != sum(rep["scores"].values()):
            bad.append(f"{i}: parse not ok, or the total is not the sum"); continue
        rows.append(dict(model=MODEL, iid=i, doc=doc, reply_no=int(n), attempt=r["attempt"], raw_file=r["raw_file"], rep=rep,
                         cc=T.copied_check(rep["problems"], T.doc_text(doc)), n_refused=0))
    return rows, bad


def main(argv, run=RUN, log_sha=LOG_SHA, out=HERE):
    if argv != ["--parse", "--i-approve"]:
        print("REFUSED: needs --parse --i-approve (nothing written)"); return 2
    if (out / "parsed").exists() or (out / "judge_inputs").exists():
        print("REFUSED: parsed/ or judge_inputs/ already exists; never overwritten"); return 2
    rows, bad = collect(run, log_sha)
    if bad:
        print(f"STOP: {len(bad)} check(s) failed; nothing written:\n  - " + "\n  - ".join(bad[:20])); return 2
    files, leaks, lines = PR.build(rows)
    if leaks:
        print(f"STOP: leak check: {len(leaks)} hit(s) in the judge messages; nothing written:")
        for c, w, ctx in leaks[:20]:
            print(f"  - {c}: '{w}' in: ...{ctx}...")
        return 2
    ji = files["judge_inputs/judge_inputs_round.jsonl"]
    files["judge_inputs/meta.json"] = (json.dumps({"n_replies": ji.count(b"\n"), "sha256": sha(ji)}) + "\n").encode()
    warned = [(r["iid"], w) for r in rows for w in r["rep"]["warnings"]]
    files["parsed/report.txt"] = ("parse_glm54.py report (PILOT, GLM 5.4, 2026-12-28). Counts only; no scores.\n\n" + "\n".join(lines)
                                  + f"\nproblems, new split: {sum(r['rep']['n_problems'] for r in rows)}\nwarnings: {len(warned)}\n"
                                  + "".join(f"  {i}: {w}\n" for i, w in warned)
                                  + f"leak check: 0 hits (whole words: model names, {', '.join(LEAK_WORDS)}, reply ids)\nblind codes: V-XXXX, seed {SEED}\n").encode()
    s = io.StringIO(); w = csv.writer(s, lineterminator="\n"); w.writerow(["file", "what", "sha256"])
    w.writerows([f, "output", sha(files[f])] for f in sorted(files))
    w.writerows([[f"logs/{MODEL}.jsonl", "input", log_sha], ["parse_glm54.py", "script", sha(Path(__file__).read_bytes())]]
                + [[p.name, "code", h] for p, h in CODE.values()])
    files["parsed/hashes.csv"] = s.getvalue().encode()
    (out / "parsed").mkdir(); (out / "judge_inputs").mkdir()
    for f, b in files.items():
        with open(out / f, "xb") as fh:
            fh.write(b)
    print("\n".join(lines) + f"\nproblems, new split: {sum(r['rep']['n_problems'] for r in rows)} | warnings: {len(warned)} | leak check: 0 hits")
    for f in sorted(files):
        print(f"[saved] {f}  sha256 {sha(files[f])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
