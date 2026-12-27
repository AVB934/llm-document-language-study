"""prelim_totals.py (2026-12-26, PILOT round): preliminary totals from the 480 judge answers, for a meeting. Prints totals ONLY.

  python -I -X utf8 prelim_totals.py                     sealed: opens nothing, prints how to run it, exit 2
  python -I -X utf8 prelim_totals.py --unseal UNSEAL     only after the user's OK for this one job

Found = the judge set L2 to true (level 2 or 3). Printed: for each study model ONLY the whole-number percentage of flaws found (no
counts and no number of left-out replies by model, so the user's marking stays blind); by flaw type S1-S4 and overall, flaws found out of
flaws judged. The 18 replies with an unusable judge answer are left out. Nothing per reply, document or flaw, no blind code, and no
model-by-type table. Writes NO file. No network, no API key, no .env. Errors are shown without any data in them.
Reads (hash-pinned): the judge answers, the blind-code list with model names (code_key_round.csv: code, model, doc), and the flaw list
(answer_key_study.json: doc, slot). F1-F4 follow the order of the flaws in that file, as in the messages the judge got.
"""
import argparse, collections, csv, hashlib, io, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUND, ROOT = HERE.parent, HERE.parent.parent
JUDGE = "zai-glm-5-3-flash"
MODELS = (("google/gemini-3.8-flash", "Gemini 3.8 Flash"), ("google/gemini-3.5-flash-lite", "Gemini 3.5 Flash-Lite"),
          ("mistral-5-nano", "Mistral 5 Nano"), ("qwen/qwen4-35b-a3b", "Qwen4-35B-A3B"))
SLOTS, LABELS, LEVELS = ("S1", "S2", "S3", "S4"), ("F1", "F2", "F3", "F4"), ("L1", "L2", "L3")
PER_MODEL, N_UNUSABLE = 120, 18
REAL_INPUTS = {
    "answers": (ROUND / "judge_v9" / "runs" / "round480" / "calls.jsonl", "2844402e600d9d7fc55282bb8a237f3e635728f54fdb09118f0dde0a0bfcadb4"),
    "codes": (ROUND / "parsed" / "code_key_round.csv", "b73d27cb6b086a9ba501cd8d291e7ed6d3230f812cedce58afee9525ff6c8ee3"),
    "flaws": (ROOT / "corpus_main" / "flaw_build" / "answer_key_study.json", "f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a")}


class Stop(Exception):
    """Its text never holds data from the files."""


def totals(answers, codes, flaws):
    slots = collections.defaultdict(list)
    for f in flaws:
        slots[f["doc"]].append(f["slot"])
    if len(slots) != 24 or any(sorted(v) != list(SLOTS) for v in slots.values()):
        raise Stop("the flaw list does not hold 24 documents with S1 to S4 each")
    info = {c["code"]: (c["model"], c["doc"]) for c in codes}
    names = [m for m, _ in MODELS]
    if len(info) != len(codes) or collections.Counter(m for m, _ in info.values()) != {m: PER_MODEL for m in names}:
        raise Stop("the code list does not hold 120 different replies for each of the 4 models")
    if len(answers) != len(info) or {a["code"] for a in answers} != set(info):
        raise Stop("the judge file does not hold each reply exactly once")
    found, judged, lost = collections.Counter(), collections.Counter(), collections.Counter()
    for a in answers:
        model, doc = info[a["code"]]
        if a["model_returned"] != JUDGE:
            raise Stop("an answer comes from another judge model")
        if a["status"] != "ok":
            if a["status"] != "invalid_json":
                raise Stop("an answer has an unexpected status")
            lost[model] += 1
            continue
        items = json.loads(a["reply"])["flaws"]
        by = {i["id"]: i for i in items}
        if len(items) != 4 or set(by) != set(LABELS) or any(type(i[l]) is not bool for i in items for l in LEVELS):
            raise Stop("an answer marked usable does not have the right form")
        if any((i["L3"] and not i["L2"]) or (i["L2"] and not i["L1"]) for i in items):
            raise Stop("an answer marked usable has levels that contradict each other")
        for lab, slot in zip(LABELS, slots[doc]):
            for k in (model, slot, "all"):
                judged[k] += 1
                found[k] += by[lab]["L2"]
    if sum(lost.values()) != N_UNUSABLE:
        raise Stop("the number of unusable answers is not 18")
    if not sum(judged[m] for m in names) == sum(judged[s] for s in SLOTS) == judged["all"] == 4 * (len(info) - N_UNUSABLE):
        raise Stop("the totals do not add up")
    if not sum(found[m] for m in names) == sum(found[s] for s in SLOTS) == found["all"]:
        raise Stop("the totals do not add up")
    return found, judged, lost


def show(found, judged, lost):
    def line(name, k):
        return f"{name:<24}{found[k]:>6} of {judged[k]:<6}{100 * found[k] / judged[k]:>6.1f}%"

    def whole(k):                            # whole-number percentage, halves up, worked out in integers
        return (200 * found[k] + judged[k]) // (2 * judged[k])
    out = ["PRELIMINARY TOTALS (PILOT round, judge GLM 5.3 Flash). Found = level 2 or 3.",
           "The 18 replies with an unusable judge answer are left out. The user's hand marking was not finished.", "",
           "By study model          found (rounded; no counts by model)"]
    out += [f"{n:<24}{whole(m):>3}%" for m, n in MODELS]
    out += ["", "By flaw type                   found of judged"] + [line(s, s) for s in SLOTS] + ["", line("All", "all")]
    out += [f"Replies left out: {sum(lost.values())} of {4 * PER_MODEL}"]
    return "\n".join(out)


def run(argv, inputs=REAL_INPUTS):
    ap = argparse.ArgumentParser(description="Preliminary totals only.", allow_abbrev=False)
    ap.add_argument("--unseal")
    a = ap.parse_args(argv)
    if a.unseal != "UNSEAL":
        print("SEALED: nothing opened. Run with --unseal UNSEAL only after the user's OK for this job."); return 2
    try:
        data = {}
        for name, (path, want) in inputs.items():
            data[name] = path.read_bytes()
            if hashlib.sha256(data[name]).hexdigest() != want:
                raise Stop(f"{name}: hash differs from the pinned value")
        text = show(*totals([json.loads(x) for x in data["answers"].decode("utf-8").splitlines()],
                            [{k: r[k] for k in ("code", "model", "doc")} for r in csv.DictReader(io.StringIO(data["codes"].decode("utf-8"), newline=""))],
                            [{k: f[k] for k in ("doc", "slot")} for f in json.loads(data["flaws"].decode("utf-8"))]))
    except Stop as e:
        print(f"STOP: {e} (no totals shown)"); return 2
    except Exception as e:  # noqa: BLE001 - the message could hold data, so only its type is shown
        print(f"STOP: unexpected {type(e).__name__} (no totals shown)"); return 2
    print(text); return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
