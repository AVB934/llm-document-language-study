"""parse_round2.py (paid_round2_2026-12-27, PILOT): offline parse step for the 240 replies. No network, no key.

  python -I -B -X utf8 parse_round2.py --freeze-logs --i-approve    after both models are finished: writes final_hashes.json
  python -I -B -X utf8 parse_round2.py --parse --i-approve          writes parsed/ and judge_inputs/ (never overwrites)

All checks and the building of the files come from ../paid_round_2026-12-22/parse_round.py (hash-pinned, unchanged): exactly one
answered attempt per id, log = raw file, same parse, same copy check, 120 replies per model. If one check fails, nothing is
written. Changed in memory: the runner (run_round2.py), the seed, the blind codes (Q-XXXX, so no clash with P-, R-, H2-, SP-) and
the leak words (glm, zai, z-ai, zhipu added; every word of the first round kept).
Also written: judge_inputs/meta.json (hash and number of the blind replies), so the judge script never has to open parsed/.
"""
import argparse, csv, importlib.util, io, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OLD = ROOT / "paid_round_2026-12-22" / "parse_round.py"
OLD_SHA = "43ddc332c458f02887c6e0d79df843016d71c3fbd1a428819afdc735d8b0a450"
ROUND2_SHA = "923b9a3028a86de157af199e51b6c18a36dd713ef37fa8736efd0d52a92ef0f7"
PINS = {"round2_config.json": "4e51826c62373543acd23fa62dec3018940d95352a0d8dfdb5bf94f83bd77047", "run_order.json": "d0172f053fc4b2322e33be12916a37fba882c6e5a1a1891f5df86402eff96501"}
SEED = 20261227
LEAK_WORDS = ("qwen", "qwen4", "mistral", "nano", "gemini", "flash", "lite", "alibaba", "glm", "zai", "z-ai", "zhipu")
FINAL = "final_hashes.json"


def _load(name, path, want):
    import hashlib
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != want:
        raise SystemExit(f"STOP: {Path(path).name} hash differs from the pinned value; nothing imported")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


N = _load("run_round2_readonly", HERE / "run_round2.py", ROUND2_SHA)
PR = _load("parse_round_readonly", OLD, OLD_SHA)
R = N.R
PR.R, PR.T, PR.P, PR.J = R, R.T, R.P, R.J
PR.HERE, PR.RUNNER, PR.INPUT_PINS, PR.CODE_SEED, PR.LEAK_WORDS = HERE, "run_round2.py", PINS, SEED, LEAK_WORDS
PR.LEAK_RES = [(w, PR._word_re(w)) for w in tuple(R.ORDER) + LEAK_WORDS]
_codes = PR.make_codes
PR.make_codes = lambda ids: {i: "Q-" + c[2:] for i, c in _codes(ids).items()}


def freeze(d):
    if (d / FINAL).exists():
        print(f"REFUSED: {FINAL} already exists; never overwritten"); return 2
    if (d / "round.lock").exists():
        print("REFUSED: round.lock exists (a run may be going)"); return 2
    hashes = {}
    for m in R.ORDER:
        p = R.log_path(d, m)
        done = sum(1 for r, _ in N.results(R, d, m).values() if r.get("category") == "answered")
        if done != len(R.ids_for()):
            print(f"REFUSED: {m} has {done} of {len(R.ids_for())} answered replies; nothing written"); return 2
        hashes[p.relative_to(d).as_posix()] = PR._sha(p)
    with open(d / FINAL, "x", encoding="utf-8") as fh:
        fh.write(json.dumps(hashes, indent=1) + "\n")
    print(f"[saved] {FINAL} sha256 {PR._sha(d / FINAL)}")
    return 0


def parse(d):
    for sub in ("parsed", "judge_inputs"):
        if (d / sub).exists():
            print(f"REFUSED: {sub}/ already exists; never overwritten (nothing written)"); return 2
    if not (d / FINAL).is_file():
        print(f"REFUSED: {FINAL} missing; do --freeze-logs first"); return 2
    rows, issues = PR.collect(d, json.loads((d / FINAL).read_text(encoding="utf-8")))
    if issues:
        print(f"STOP: {len(issues)} check(s) failed; nothing written:")
        for x in issues[:30]:
            print("  - " + x)
        return 2
    files, leaks, lines = PR.build(rows)
    if leaks:
        print(f"STOP: LEAK check: {len(leaks)} whole-word hit(s) in the judge messages; nothing written. Hits:")
        for code, w, ctx in leaks[:50]:
            print(f"  - {code}: '{w}' in: ...{ctx}...")
        return 2
    ih = PR.input_hashes(d)
    files["parsed/report.txt"] = ("parse_round2.py report (PILOT round 2, 2026-12-27). Counts only; no scores.\n\n" + "\n".join(lines)
                                  + "\n\nleak check: 0 hits (whole words: model ids, " + ", ".join(LEAK_WORDS) + ", DOC-xx|rN ids)\n"
                                  + f"blind codes: Q-XXXX, seed {SEED}\n\ninputs:\n" + "".join(f"  {n}  {h}\n" for n, h in ih)).encode("utf-8")
    ji = files["judge_inputs/judge_inputs_round.jsonl"]
    files["judge_inputs/meta.json"] = (json.dumps({"n_replies": ji.count(b"\n"), "sha256": PR._sha_b(ji)}) + "\n").encode("utf-8")
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(["file", "what", "sha256"])
    w.writerows([rel, "output", PR._sha_b(files[rel])] for rel in sorted(files))
    w.writerows([n, "input", h] for n, h in ih)
    files["parsed/hashes.csv"] = s.getvalue().encode("utf-8")
    (d / "parsed").mkdir(); (d / "judge_inputs").mkdir()
    for rel, b in files.items():
        with open(d / rel, "xb") as fh:
            fh.write(b)
    for ln in lines:
        print("[parse] " + ln)
    print("[parse] leak check: 0 hits")
    for rel in sorted(files):
        print(f"[saved] {rel}  sha256 {PR._sha_b(files[rel])}")
    return 0


def main(argv=None, out_dir=HERE):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--freeze-logs", action="store_true"); g.add_argument("--parse", action="store_true")
    ap.add_argument("--i-approve", action="store_true")
    a = ap.parse_args(argv)
    if not a.i_approve:
        print("REFUSED: needs --i-approve (nothing written)"); return 2
    return (freeze if a.freeze_logs else parse)(Path(out_dir))


if __name__ == "__main__":
    sys.exit(main())
