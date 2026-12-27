"""parse_round.py (paid_round_2026-12-22, PILOT, written 2026-12-23): the offline parse step after the paid English
round. No network, no model calls, no key, no .env. Never writes into an existing file or folder; writes only
parsed/ and judge_inputs/ inside the round folder, and only when every check passes (else nothing at all).

  python -I parse_round.py --i-approve        (the real round folder; refused without --i-approve)

Inputs (read only): logs/<model>.jsonl (final hashes pinned, as in CHANGES.md), raw/<model>/*.json, run_order.json and
round_config_rev1.json (hash-pinned), run_round_rev1.py (hash-pinned; through it paid_test_rev1.py, parse_reply_v3.py,
judge_input_v3.py, the 24 documents and the judge inputs of 16 Dec, all pinned there).

Which reply is used: for each id (model | DOC | rN) of run_order.json, the ONE "result" record with outcome ok,
category answered, HTTP 200, schema accepted and a reply text. Refused attempts (e.g. the 11 Qwen try1 files = HTTP 429)
are skipped; their raw bodies are hashed only and never copied anywhere (they hold the OpenRouter user id).
STOP (nothing written) when: an id has 0 or 2+ answered attempts; an id is missing or not in run_order.json; a "started"
attempt has no result (or a result has no "started"); a raw file is missing, its sha256 differs from the log, or the
raw folder holds files no result names; the reply text or finish_reason re-read from the raw file differs from the
log; parse_reply_v3.parse of it differs from the logged parse; the copy check differs from the logged one; a total is
not the sum of the five scores; round.lock or ALARM_STOP.json exists; a pinned hash differs; a log line is unreadable;
the count is not 4 x 120 = 480 with each id once; or a judge message contains a leak word (see below).

Blind codes: P-XXXX (alphabet 23456789ABCDEFGHJKMNPQRSTUVWXYZ, so no clash with R-, H2-, SP- codes), drawn with
random.Random("20261223|codes") over the ids in a fixed order. Judge order: random.Random("20261223|judge_order")
shuffle of the codes sent to the judge. Nothing the judge will see (judge_inputs/) holds a model, id, score or total.

Leak check (whole words only, case ignored): over every judge message (judge_input_v3.user_message), the 4 model ids,
qwen, qwen4, mistral, nano, gemini, flash, lite, alibaba, and any "DOC-xx|rN" id. On ANY hit: STOP, the hits are shown
(code, word, a short piece of text around it), nothing is written. No rule is changed by the script.

Outputs:
  parsed/parsed_round.jsonl        480 lines, layout of judge_input_v3.to_parsed_record (as parsed_pilot_2026-12-16)
  parsed/reply_table.csv           one row per reply: code, call_id, model, doc, replica, attempt, parse_status,
                                   judge_input (yes / left_out), total, the five scores, n_problems, no_problems,
                                   copied_total, copied_exact_n, copied_loose_n, no_separator_n, exact_copy_share,
                                   all_quotes_found (TRUE / FALSE; n/a when the reply lists 0 problems)
  parsed/code_key_round.csv        code <-> call_id, model, doc, replica, attempt, raw_file (KEEP AWAY FROM THE JUDGE)
  parsed/left_out.csv              code, reason (replies not sent to the judge: parse status not ok)
  parsed/report.txt                counts only (no scores)
  parsed/hashes.csv                sha256 of every output and every input
  judge_inputs/judge_inputs_round.jsonl   judge_order, code, doc, n_problems, problems, user_sha256 (sha256 of the
                                   judge user message built by judge_input_v3.user_message)
"""
import argparse, csv, hashlib, importlib.util, io, json, random, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNNER = "run_round_rev1.py"
RUNNER_SHA = "5761c5a945ca36b2c574a7d34a54990cbe75eca2746a4f7694c64ef2ed961cc8"
INPUT_PINS = {"round_config_rev1.json": "b9674c7a15bc42e710200b49b3d8b63b3800c3e02a7583569e3ae6129cba67d7",
              "run_order.json": "0fc5605aecbde80612c3ac8bc0d3c130af3e755753efcb64a85b0553d9aec903"}
REAL_LOG_PINS = {"logs/qwen_qwen4-35b-a3b.jsonl": "ed9f93b196c208284e2997d8e23af48656472496456583fce0df3a8114b25f7e",
                 "logs/mistral-5-nano.jsonl": "9cf1f38b9657d327582e73f3b68807f4c54020136a4c22fffaef505124caf9e9",
                 "logs/google_gemini-3.8-flash.jsonl": "3bdfeb4f47636584f63ac269045af7c45fd5a192bf8bd9b1c6abcbc8dfa7e541",
                 "logs/google_gemini-3.5-flash-lite.jsonl": "c0e034360b8b93a1898ca0cf1b449ebbb329b316e3c7c63082cbc18305bebc49"}
CODE_SEED = 20261223
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
LEAK_WORDS = ("qwen", "qwen4", "mistral", "nano", "gemini", "flash", "lite", "alibaba")
ID_RE = re.compile(r"DOC-\d\d\|r\d")


def _sha_b(b):
    return hashlib.sha256(b).hexdigest()


def _sha(p):
    return _sha_b(Path(p).read_bytes())


if _sha(HERE / RUNNER) != RUNNER_SHA:
    raise SystemExit(f"STOP: {RUNNER} hash differs from the pinned value; nothing imported")
_spec = importlib.util.spec_from_file_location("run_round_rev1_readonly", HERE / RUNNER)
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)
T, P, J = R.T, R.P, R.J
TABLE_COLS = (["code", "call_id", "model", "doc", "replica", "attempt", "parse_status", "judge_input", "total"]
              + list(P.SCORE_KEYS)
              + ["n_problems", "no_problems", "copied_total", "copied_exact_n", "copied_loose_n", "no_separator_n",
                 "exact_copy_share", "all_quotes_found"])


def _norm(x):
    return json.loads(json.dumps(x, ensure_ascii=False))


def _word_re(w):
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(w) + r"(?![A-Za-z0-9])", re.IGNORECASE)


LEAK_RES = [(w, _word_re(w)) for w in tuple(R.ORDER) + LEAK_WORDS]


def leak_hits(text):
    """[(word, start, end)] of whole-word hits (case ignored) and DOC-xx|rN ids."""
    hits = [(w, m.start(), m.end()) for w, rx in LEAK_RES for m in rx.finditer(text)]
    hits += [(m.group(0), m.start(), m.end()) for m in ID_RE.finditer(text)]
    return hits


def _b(v):
    return "" if v is None else ("TRUE" if v is True else "FALSE" if v is False else str(v))


def _read_log(path, issues):
    recs = []
    for n, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            issues.append(f"{path.name}: unreadable line {n}"); continue
        if not isinstance(r, dict):
            issues.append(f"{path.name}: unreadable line {n} (not an object)"); continue
        recs.append(r)
    return recs


def make_codes(ids):
    rng = random.Random(f"{CODE_SEED}|codes")
    perm = list(ids)
    rng.shuffle(perm)
    used, out = set(), {}
    for i in perm:
        while True:
            c = "P-" + "".join(rng.choice(ALPHABET) for _ in range(4))
            if c not in used:
                used.add(c); out[i] = c; break
    return out


def collect(d, log_pins):
    """Returns (rows, issues). rows: one dict per id with model, iid, doc, reply_no, attempt, raw_file, rep, cc, n_refused."""
    issues = []
    for rel, h in INPUT_PINS.items():
        if not (d / rel).is_file() or _sha(d / rel) != h:
            issues.append(f"{rel}: hash differs from the pinned value (or missing)")
    for rel, h in (log_pins or {}).items():
        if not (d / rel).is_file() or _sha(d / rel) != h:
            issues.append(f"{rel}: log hash differs from the pinned value (or missing)")
    for f in ("round.lock", "ALARM_STOP.json"):
        if (d / f).exists():
            issues.append(f"{f} exists in the round folder")
    cfg, _, err = R.load_config(d)
    if err:
        issues.append(f"round_config_rev1.json: {err}")
        return [], issues
    orders, err = R.load_order(d, cfg)
    if err:
        issues.append(f"run_order.json: {err}")
        return [], issues
    per_model = len(R.DOCS) * R.REPLIES
    if list(orders) != list(R.ORDER) or any(len(set(orders[m])) != per_model or len(orders[m]) != per_model for m in R.ORDER):
        issues.append(f"run_order.json: not {len(R.ORDER)} models x {per_model} distinct ids")
        return [], issues

    rows = []
    raw_root = d / "raw"
    allowed_dirs = {T.safe(m) for m in R.ORDER}
    if raw_root.is_dir():
        for p in raw_root.iterdir():
            if not (p.is_dir() and p.name in allowed_dirs):
                issues.append(f"raw files: unexpected entry raw/{p.name}")
    for model in R.ORDER:
        lp = R.log_path(d, model)
        if not lp.is_file():
            issues.append(f"{model}: log missing ({lp.name})"); continue
        recs = _read_log(lp, issues)
        order = set(orders[model])
        for r in recs:
            if r.get("model") not in (None, model):
                issues.append(f"{model}: a record names another model ({r.get('model')})")
            if "id" in r and r["id"] not in order:
                issues.append(f"{model}: id {r['id']} not in run_order.json")
        started = {}
        results = {}
        checks = {}
        for r in recs:
            ev, iid = r.get("event"), r.get("id")
            if iid not in order:
                continue
            key = (iid, r.get("attempt"))
            if ev == "started":
                started[key] = started.get(key, 0) + 1
            elif ev == "result":
                results.setdefault(key, []).append(r)
            elif ev == "checks":
                checks.setdefault(key, []).append(r)
        for key, n in started.items():
            if n > 1:
                issues.append(f"{model} {key[0]} attempt {key[1]}: started {n} times")
            if key not in results:
                issues.append(f"{model} {key[0]} attempt {key[1]}: started but no result (unclear)")
        for key, rs in results.items():
            if key not in started:
                issues.append(f"{model} {key[0]} attempt {key[1]}: result without a started record")
            if len(rs) > 1:
                issues.append(f"{model} {key[0]} attempt {key[1]}: {len(rs)} result records")
        named = set()
        for key, rs in results.items():
            for r in rs:
                if r.get("raw_file"):
                    named.add(r["raw_file"])
                    p = d / r["raw_file"]
                    if not p.is_file():
                        issues.append(f"{model} {key[0]} attempt {key[1]}: raw file missing")
                    elif _sha(p) != r.get("raw_sha256"):
                        issues.append(f"{model} {key[0]} attempt {key[1]}: raw sha256 differs from the log")
        mdir = raw_root / T.safe(model)
        on_disk = {p.relative_to(d).as_posix() for p in mdir.rglob("*") if p.is_file()} if mdir.is_dir() else set()
        if on_disk - named:
            issues.append(f"{model}: raw files not named by any result: {sorted(on_disk - named)[:5]}")

        def answered(r):
            return (r.get("outcome") == "ok" and r.get("category") == "answered" and r.get("http_status") == 200
                    and r.get("schema_accepted") is True and isinstance(r.get("reply"), str))

        for iid in orders[model]:
            mine = [r for (i, a), rs in results.items() if i == iid for r in rs]
            if not mine:
                issues.append(f"{model} {iid}: missing (no result in the log)"); continue
            ans = [r for r in mine if answered(r)]
            if len(ans) != 1:
                issues.append(f"{model} {iid}: {len(ans)} answered attempts (exactly 1 needed)"); continue
            res = ans[0]
            a = res.get("attempt")
            doc, rr = iid.split("|")
            if res.get("raw_file") != R.raw_rel(model, iid, a):
                issues.append(f"{model} {iid}: raw file name differs from the runner's ({res.get('raw_file')})"); continue
            p = d / res["raw_file"]
            if not p.is_file() or _sha(p) != res.get("raw_sha256"):
                continue                                           # already listed above
            try:
                body = json.loads(p.read_bytes().decode("utf-8"))
                ch = body["choices"][0]
                text = T.read_parts((ch.get("message") or {}).get("content"))[0]
                fr = ch.get("finish_reason")
            except Exception as e:  # noqa: BLE001
                issues.append(f"{model} {iid}: raw file unreadable ({type(e).__name__})"); continue
            if text != res["reply"]:
                issues.append(f"{model} {iid}: reply text differs between raw file and log"); continue
            if fr != res.get("finish_reason"):
                issues.append(f"{model} {iid}: finish_reason differs between raw file and log"); continue
            rep = P.parse(text, finish_reason=fr)
            ck = checks.get((iid, a), [])
            if len(ck) != 1:
                issues.append(f"{model} {iid}: {len(ck)} checks records for the answered attempt"); continue
            if _norm(rep) != ck[0].get("parse"):
                issues.append(f"{model} {iid}: parse differs from the logged parse"); continue
            cc = T.copied_check(rep["problems"], T.doc_text(doc))
            if _norm(cc) != (ck[0].get("items") or {}).get("copied"):
                issues.append(f"{model} {iid}: copy check differs from the logged one"); continue
            sc = list(rep["scores"].values())
            if rep["status"] == "ok" and (not all(type(v) is int for v in sc) or rep["total"] != sum(sc)):
                issues.append(f"{model} {iid}: total is not the sum of the five scores"); continue
            rows.append(dict(model=model, iid=iid, doc=doc, reply_no=int(rr[1:]), attempt=a, raw_file=res["raw_file"],
                             rep=rep, cc=cc, n_refused=sum(1 for r in mine if not answered(r))))
    # count: 4 x 120, each id once
    keys = [(r["model"], r["iid"]) for r in rows]
    if not issues:
        if len(keys) != len(R.ORDER) * per_model or len(set(keys)) != len(keys) or any(
                sum(1 for r in rows if r["model"] == m) != per_model for m in R.ORDER):
            issues.append(f"count: {len(keys)} replies ({len(set(keys))} distinct), expected {len(R.ORDER)} x {per_model}")
    return rows, issues


def build(rows):
    """Returns (files {relpath: bytes}, leaks, summary lines)."""
    mi = {m: i for i, m in enumerate(R.ORDER)}
    rows = sorted(rows, key=lambda r: (mi[r["model"]], r["doc"], r["reply_no"]))
    for r in rows:
        r["call_id"] = f"{r['model']}|{r['iid']}"
    codes = make_codes([r["call_id"] for r in rows])
    parsed, table, keyrows, left, ji, leaks = [], [], [], [], [], []
    for r in rows:
        rep, cc, code = r["rep"], r["cc"], codes[r["call_id"]]
        parsed.append(J.to_parsed_record(r["call_id"], r["doc"], r["model"], r["reply_no"], rep))
        ok = rep["status"] == "ok"
        n = rep["n_problems"]
        exact = sum(c["found"] for c in cc)
        table.append([code, r["call_id"], r["model"], r["doc"], r["reply_no"], r["attempt"], rep["status"],
                      "yes" if ok else "left_out", _b(rep["total"])] + [_b(rep["scores"][k]) for k in P.SCORE_KEYS]
                     + [n, _b(rep["no_problems"]), len(cc), exact, sum(c["loose"] for c in cc),
                        sum(c["split_points"] == 0 for c in cc),
                        f"{exact / len(cc):.3f}" if cc else "n/a",
                        "n/a" if n == 0 else _b(all(c["found"] for c in cc))])
        keyrows.append([code, r["call_id"], r["model"], r["doc"], r["reply_no"], r["attempt"], r["raw_file"]])
        if not ok:
            left.append([code, "parse needs a look: " + "; ".join(rep["issues"])])
            continue
        user = J.user_message(T.flaws_for(r["doc"]), rep)
        for w, s, e in leak_hits(user):
            leaks.append((code, w, user[max(0, s - 30):e + 30].replace("\n", " ")))
        ji.append(dict(code=code, doc=r["doc"], n_problems=n, problems=rep["problems"],
                       user_sha256=_sha_b(user.encode("utf-8"))))
    rng = random.Random(f"{CODE_SEED}|judge_order")
    ji.sort(key=lambda x: x["code"])
    rng.shuffle(ji)
    ji = [dict(judge_order=i, **x) for i, x in enumerate(ji, 1)]

    def jsonl(objs):
        return "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in objs).encode("utf-8")

    def csvb(header, rws):
        s = io.StringIO()
        w = csv.writer(s, lineterminator="\n")
        w.writerow(header); w.writerows(rws)
        return s.getvalue().encode("utf-8")

    lines = []
    named = [dict(zip(TABLE_COLS, t, strict=True)) for t in table]      # read the table by column name, never by position
    for m in R.ORDER:
        mr = [r for r in rows if r["model"] == m]
        tr = [t for t in named if t["model"] == m]
        aq = [t["all_quotes_found"] for t in tr]
        att = {a: sum(1 for r in mr if r["attempt"] == a) for a in sorted({r["attempt"] for r in mr})}
        lines.append(f"{m}: {len(mr)} replies (answered attempt used: " + ", ".join(f"try{a} {n}" for a, n in att.items())
                     + f") | refused attempts skipped {sum(r['n_refused'] for r in mr)} | parse ok "
                     f"{sum(1 for r in mr if r['rep']['status'] == 'ok')} | left out {sum(1 for t in tr if t['judge_input'] == 'left_out')} | "
                     f"copied exact {sum(t['copied_exact_n'] for t in tr)}/{sum(t['copied_total'] for t in tr)} | all quotes found TRUE "
                     f"{aq.count('TRUE')} FALSE {aq.count('FALSE')} n/a {aq.count('n/a')}")
    lines.append(f"total: {len(rows)} replies = {len(R.ORDER)} x {len(R.DOCS) * R.REPLIES}, each id once: YES | judge inputs "
                 f"{len(ji)} | left out {len(left)}")
    files = {
        "parsed/parsed_round.jsonl": jsonl(parsed),
        "parsed/reply_table.csv": csvb(TABLE_COLS, table),
        "parsed/code_key_round.csv": csvb(["code", "call_id", "model", "doc", "replica", "attempt", "raw_file"], keyrows),
        "parsed/left_out.csv": csvb(["code", "reason"], left),
        "judge_inputs/judge_inputs_round.jsonl": jsonl(ji),
    }
    return files, leaks, lines


def input_hashes(d):
    out = [(RUNNER, _sha(d / RUNNER) if (d / RUNNER).is_file() else _sha(HERE / RUNNER))]
    out += [(rel, _sha(d / rel)) for rel in INPUT_PINS]
    out += [(R.log_path(d, m).relative_to(d).as_posix(), _sha(R.log_path(d, m))) for m in R.ORDER]
    man = "".join(f"{p.relative_to(d).as_posix()} {_sha(p)}\n" for p in sorted((d / "raw").rglob("*")) if p.is_file())
    out.append(("raw/ (manifest: sorted 'path sha256' lines)", _sha_b(man.encode("utf-8"))))
    return out


def run(argv, round_dir=HERE, log_pins=REAL_LOG_PINS, real_dir=HERE):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--i-approve", action="store_true")
    a = ap.parse_args(argv)
    d = Path(round_dir).resolve()
    if d == Path(real_dir).resolve() and not a.i_approve:
        print("REFUSED: the real round folder needs --i-approve (nothing read, nothing written)"); return 2
    for sub in ("parsed", "judge_inputs"):
        if (d / sub).exists():
            print(f"REFUSED: {sub}/ already exists; never overwritten (nothing written)"); return 2
    print("[parse_round] PILOT round 2026-12-22 (paid English, prompt_v3). Offline: no network, no model calls, no key.")
    rows, issues = collect(d, log_pins)
    if issues:
        print(f"STOP: {len(issues)} check(s) failed; nothing written:")
        for x in issues[:30]:
            print("  - " + x)
        if len(issues) > 30:
            print(f"  ... and {len(issues) - 30} more")
        return 2
    files, leaks, lines = build(rows)
    if leaks:
        print(f"STOP: LEAK check: {len(leaks)} whole-word hit(s) in the judge messages; nothing written. Hits:")
        for code, w, ctx in leaks[:50]:
            print(f"  - {code}: '{w}' in: ...{ctx}...")
        return 2
    ih = input_hashes(d)
    report = ("parse_round.py report (PILOT round 2026-12-22). Counts only; no scores.\n\n" + "\n".join(lines)
              + "\n\nleak check: 0 hits (whole words: model ids, " + ", ".join(LEAK_WORDS) + ", DOC-xx|rN ids)\n"
              + f"blind codes: P-XXXX, seed {CODE_SEED} ('|codes'); judge order seed {CODE_SEED} ('|judge_order')\n\ninputs:\n"
              + "".join(f"  {n}  {h}\n" for n, h in ih))
    files["parsed/report.txt"] = report.encode("utf-8")
    hs = io.StringIO()
    w = csv.writer(hs, lineterminator="\n")
    w.writerow(["file", "what", "sha256"])
    for rel in sorted(files):
        w.writerow([rel, "output", _sha_b(files[rel])])
    for n, h in ih:
        w.writerow([n, "input", h])
    files["parsed/hashes.csv"] = hs.getvalue().encode("utf-8")
    (d / "parsed").mkdir()
    (d / "judge_inputs").mkdir()
    for rel, b in files.items():
        with open(d / rel, "xb") as fh:
            fh.write(b)
    for ln in lines:
        print("[parse_round] " + ln)
    print("[parse_round] leak check: 0 hits")
    for rel in sorted(files):
        print(f"[saved] {rel}  sha256 {_sha_b(files[rel])}")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
