"""common.py (english_analysis_2026-12-19): shared loading for the English analysis scripts.
No network, no model calls, never writes into an existing file.

* Inputs come from the judge config v3 (same files and hashes the judge run used) plus sample_ids.csv; every hash
  is checked before use (real data). Tests pass their own fake Inputs and skip the hash check.
* calls.jsonl: the LATEST record per reply (last line in file order) is the one used. The retry round appends
  records, so a retried reply's newest record wins.
* Only status "ok" counts as answered. failed / invalid_json / provider_mismatch, and any ok record that fails
  the re-check with validate_judge_output.py, are listed (left_out) and left out of every figure.
* Judge answers are read only through Records.answer(), which asks the seal first (see seal.py).
* F1-F4 -> flaw ids: judge_inputs order per document, the same rule as build_pilot_jobs() in v7 (a real-data test
  checks this for all 360 replies).
"""
import csv, hashlib, importlib.util, json, sys
from dataclasses import dataclass
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
JUDGE_DIR = ROOT / "judge_2026-12-17"
V7_PATH = JUDGE_DIR / "run_judge_2026-12-18_v7.py"
V7_SHA = "ce4dfad287649ac14d7bfc418c4ff52e27e6fddcd764bf0ce50d244a9f6f3316"
CFG_PATH = JUDGE_DIR / "judge_config_2026-12-17_v3.json"
SAMPLE_IDS = ROOT / "judge_2026-12-16" / "sample_ids.csv"
SAMPLE_IDS_SHA = "4f3386e465f9714cdfea81dccd29aff5c7c181d7a598ee5739c2328dc61004e2"
PRACTICE_LEVELS = JUDGE_DIR / "handmarks_practice_levels.csv"
JUDGE_MODEL = "z-ai/glm-5.3:free"
LABELS = ["F1", "F2", "F3", "F4"]
LEVELS = ("L1", "L2", "L3")
HAND_HEADER = ["reply_code", "doc", "flaw_id", "slot", "mark", "L1", "L2", "L3"]


class Stop(SystemExit):
    """A check failed: the script stops and writes nothing more."""


def say(*a):
    print(*a, flush=True)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    return sha_bytes(Path(p).read_bytes())


# ---------------------------------------------------------------- inputs
@dataclass
class Inputs:
    judge_inputs: Path
    code_key: Path
    validator: Path
    parsed_replies: Path
    answer_key: Path
    sample_ids: Path


def real_inputs(check=True):
    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))["inputs"]
    p = lambda n: (JUDGE_DIR / cfg[n]["path"]).resolve()
    ins = Inputs(p("judge_inputs"), p("code_key"), p("validator"), p("parsed_replies"), p("answer_key"), SAMPLE_IDS)
    if check:
        want = {n: cfg[n]["sha256"] for n in ("judge_inputs", "code_key", "validator", "parsed_replies", "answer_key")}
        want["sample_ids"] = SAMPLE_IDS_SHA
        bad = [n for n, h in want.items() if sha_file(getattr(ins, n)) != h]
        say(f"[hash] {len(want)} inputs checked: {'all OK' if not bad else 'DIFFERENT: ' + ', '.join(bad)}")
        if bad:
            raise Stop(f"STOP: input hash differs: {bad}")
    return ins


def load_parsed(ins):
    out = {}
    for ln in Path(ins.parsed_replies).read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln); out[r["call_id"]] = r
    return out


def load_key(ins):
    return {f["id"]: f for f in json.loads(Path(ins.answer_key).read_text(encoding="utf-8"))}


def flaws_by_doc(ins):
    """doc -> [flaw ids in judge_inputs order] = the F1..F4 order the judge saw."""
    out = {}
    for ln in Path(ins.judge_inputs).read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln); out.setdefault(r["doc"], []).append(r["flaw_id"])
    return out


def load_code_key(ins):
    """Reads ONLY the reply_code and call_id columns. Returns (R-code -> call_id, call_id -> R-code)."""
    r2c = {}
    with open(ins.code_key, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            r2c[row["reply_code"]] = row["call_id"]
    return r2c, {c: r for r, c in r2c.items()}


def sample_sets(ins):
    """set name -> list of call_ids (sample_ids.csv, seed 20261216)."""
    out = {}
    with open(ins.sample_ids, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            out.setdefault(row["set"], []).append(row["call_id"])
    return out


def load_validator(ins):
    spec = importlib.util.spec_from_file_location("validate_judge_output", ins.validator)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.validate


def load_v7():
    """The frozen v7 run script, imported read-only (its main() is guarded, so nothing runs)."""
    if sha_file(V7_PATH) != V7_SHA:
        raise Stop("STOP: run_judge_2026-12-18_v7.py hash differs from ce4dfad2")
    spec = importlib.util.spec_from_file_location("run_judge_v7_readonly", V7_PATH)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def kappa(pairs):
    """Cohen's kappa for (bool, bool) pairs: the same formula as kappa() in v7 (a test checks they agree)."""
    n = len(pairs); a = sum(1 for x, y in pairs if x == y) / n
    px = sum(x for x, _ in pairs) / n; py = sum(y for _, y in pairs) / n
    pe = px * py + (1 - px) * (1 - py)
    return (a - pe) / (1 - pe) if pe < 1 else float("nan")


def agreement(pairs):
    """pairs of (hand_or_run_A: bool, judge_or_run_B: bool) -> dict of counts and rates (v7 compare maths)."""
    n = len(pairs)
    if not n:
        return dict(n=0, agree=0, pct=float("nan"), both_true=0, first_only=0, second_only=0, true_agree=float("nan"), kappa=float("nan"))
    agree = sum(x == y for x, y in pairs)
    a = sum(x and y for x, y in pairs); b = sum(x and not y for x, y in pairs); c = sum(y and not x for x, y in pairs)
    return dict(n=n, agree=agree, pct=100 * agree / n, both_true=a, first_only=b, second_only=c,
                true_agree=(2 * a / (2 * a + b + c)) if (a + b + c) else float("nan"), kappa=kappa(pairs))


def judge_level(j):
    return 3 if j["L3"] else 2 if j["L2"] else 1 if j["L1"] else 0


# ---------------------------------------------------------------- judge records
class Records:
    """Latest record per reply for one judge model. Status is open; the judge answer only via answer(seal)."""

    def __init__(self, calls_path, r2c, model=JUDGE_MODEL):
        self.path = Path(calls_path)
        if not self.path.is_file():
            raise Stop(f"STOP: {self.path} not found")
        self.n_lines, self._latest = 0, {}
        for ln in self.path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("model") != model:
                continue
            self.n_lines += 1
            code = r["code"]
            cid = r2c.get(code, code) if code.startswith("R-") else code   # practice runs use R-codes
            if code.startswith("R-") and code not in r2c:
                raise Stop(f"STOP: {code} in {self.path.name} is not in the code key")
            self._latest[cid] = r                                          # later line wins
        self.sha = sha_file(self.path)

    def __contains__(self, cid):
        return cid in self._latest

    def status(self, cid):
        r = self._latest.get(cid)
        return r["status"] if r else "no_record"

    def call_ids(self):
        return list(self._latest)

    def answer(self, cid, seal, validate, n_problems):
        """Judge flaws for an allowed reply: (dict F-label -> item, None) or (None, why it is left out)."""
        seal.require([cid])                                                # refuses before the reply is touched
        r = self._latest.get(cid)
        if r is None:
            return None, "no_record"
        if r["status"] != "ok":
            return None, r["status"]
        errs = validate(r["reply"], LABELS, n_problems)
        if errs:
            return None, "invalid_on_recheck"
        return {it["id"]: it for it in json.loads(r["reply"])["flaws"]}, None


def open_answers(recs, seal, validate, parsed, call_ids=None):
    """For join/repeat: judge answers for the OPEN replies only; sealed replies are skipped (never read), counted.
    Returns (answers: call_id -> flaws, left_out: [(call_id, reason)] for every reply whose latest status is not ok
    (statuses are not sealed) plus open replies failing the re-check, n_sealed_skipped)."""
    ids = list(call_ids) if call_ids is not None else sorted(parsed)
    answers, left, n_sealed = {}, [], 0
    for cid in ids:
        st = recs.status(cid)
        if st != "ok":
            left.append((cid, st)); continue
        if not seal.ok(cid):
            n_sealed += 1; continue
        flaws, why = recs.answer(cid, seal, validate, parsed[cid]["n_problems"])
        if why:
            left.append((cid, why))
        else:
            answers[cid] = flaws
    return answers, left, n_sealed


def fmt_pct(k, n):
    return f"{100 * k / n:.1f}" if n else ""


# ---------------------------------------------------------------- output
def new_out_dir(path):
    path = Path(path)
    if path.exists():
        raise Stop(f"STOP: output folder {path} already exists (nothing is overwritten); give a new --out")
    path.mkdir(parents=True)
    return path


def write_csv(path, header, rows):
    with open(path, "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(header); w.writerows(rows)


def write_hashes(out_dir, extra=()):
    rows = [(p.name, sha_file(p), p.stat().st_size) for p in sorted(Path(out_dir).iterdir()) if p.is_file() and p.name != "hashes.csv"]
    write_csv(Path(out_dir) / "hashes.csv", ["file", "sha256", "bytes"], list(rows) + list(extra))
    return rows
