"""trial_parse.py (2026-12-30, TRIAL): reads the 16 saved replies again and makes blind judge inputs. Offline: no network, no key.

  python -I -B -X utf8 trial_parse.py --parse --i-approve [--allow-unsent]      writes parsed/ and judge_inputs/ (never overwrites)

Every planned call gets one row: usable, unusable (with the reason), no_answer, or not_sent (only with --allow-unsent). Only usable replies go
to the judge. Nothing is repaired. Each reply is read again from its raw file and must equal the log.
Judge message: judge_input_v3.user_message, unchanged = the 4 planted flaws in ENGLISH plus GLM's problem list as written. The judge file
holds no language, model or score. If a check fails (also a model name in a message), nothing is written. Shows counts only, no scores.
"""
import csv, hashlib, importlib.util, io, json, random, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("trial_run_p", HERE / "trial_run.py")
RUN = importlib.util.module_from_spec(_s); _s.loader.exec_module(RUN)
C, G, R, T, MODEL = RUN.C, RUN.G, RUN.R, RUN.T, RUN.MODEL
J, sha = R.J, C.sha
SEED = 20261230
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
LEAK = re.compile(r"(?<![A-Za-z0-9])(?:qwen4?|mistral|nano|gemini|flash|lite|alibaba|glm|zai|z-ai|zhipu|(?:TE|DE|AR|ES)-D0\d(?:\|r1)?|DOC-\d\d)(?![A-Za-z0-9])", re.I)
SCORES = T.P.SCORE_KEYS


def collect(d, allow_unsent):
    """-> (one row for each of the 16 calls, problems found)"""
    bad, rows = [], []
    for f in (R.LOCK, R.ALARM):
        if (d / f).exists():
            bad.append(f"{f} exists")
    recs = G.M.read_log(R.log_path(d, MODEL)); st = R.full_states(d, MODEL, G.ORDERS)
    if not recs:
        return [], ["there is no run log"]
    if {r["id"] for r in recs if r.get("id")} - set(G.IDS):
        bad.append("the log holds an unknown call id")
    for i in sorted(G.IDS):
        code, s = i[:6], st[i]["state"]
        row = dict(iid=i, code6=code, language=C.LANGS[C.lang(code)], doc=C.en_doc(code), status=None, reason="", rep=None)
        rows.append(row)
        if s == "new":
            row.update(status="not_sent", reason="never sent")
            if not allow_unsent:
                bad.append(f"{i}: never sent")
            continue
        res = [r for r in recs if r.get("event") == "result" and r["id"] == i]
        if s in ("rejected", "unclear"):
            row.update(status="no_answer", reason=f"{s}, HTTP {res[-1].get('http_status') if res else None}"); continue
        ans = [r for r in res if r["outcome"] == "ok"]
        if len(ans) != 1:
            bad.append(f"{i}: {len(ans)} answers in the log, expected 1"); continue
        r = ans[0]; raw = (d / r["raw_file"]).read_bytes() if (d / r["raw_file"]).is_file() else b""
        if sha(raw) != r["raw_sha256"]:
            bad.append(f"{i}: the raw file is missing or differs from the log"); continue
        ch = json.loads(raw)["choices"][0]; text = T.read_parts((ch.get("message") or {}).get("content"))[0]
        chk = [c["parse"] for c in recs if c.get("event") == "checks" and c["id"] == i]
        rep = T.P.parse(text, finish_reason=ch.get("finish_reason")) if text is not None else None
        if text != r["reply"] or (json.loads(json.dumps(rep)) if rep else None) != (chk[0] if chk else None):
            bad.append(f"{i}: a fresh reading differs from the log"); continue
        row["result"] = r
        if not (rep and G.usable(r, rep)):
            row.update(status="unusable", reason=f"{r['category']}: " + "; ".join(dict.fromkeys(r.get("rule_A_why", []) + (rep or {}).get("issues", [])))); continue
        doc = C.doc_text(code)
        row.update(status="usable", rep=rep, cc=C.copied_check(rep["problems"], doc), lc=C.language_check(rep["problems"], doc))
    return rows, bad


def make_codes(ids):
    rng, out = random.Random(f"{SEED}|codes"), {}
    for i in rng.sample(sorted(ids), len(ids)):
        while (c := "L-" + "".join(rng.choice(ALPHABET) for _ in range(4))) in out.values():
            pass
        out[i] = c
    return out


def build(rows):
    codes, ji, table, lang, parsed, leaks = make_codes([r["iid"] for r in rows]), [], [], [], [], []
    for r in rows:
        c, rep, res = codes[r["iid"]], r["rep"], r.get("result", {})
        t = dict(code=c, call_id=r["iid"], language=r["language"], doc=r["doc"], status=r["status"], reason=r["reason"], tokens_in=res.get("prompt_tokens"),
                 tokens_out=res.get("completion_tokens"), cost_usd=res.get("cost_usd"), seconds=res.get("seconds"))
        t.update({k: rep["scores"][k] if rep else None for k in SCORES}, total=rep["total"] if rep else None, n_problems=rep["n_problems"] if rep else None,
                 copied_found=sum(x["found"] for x in r["cc"]) if rep else None, copied_exact=sum(x["exact"] for x in r["cc"]) if rep else None,
                 reply_language=r["lc"]["verdict"] if rep else None, warnings=" | ".join(rep["warnings"]) if rep else None)
        table.append(t)
        if not rep:
            continue
        parsed.append(dict(call_id=r["iid"], language=r["language"], doc=r["doc"], scores=rep["scores"], total=rep["total"], n_problems=rep["n_problems"], problems=rep["problems"]))
        lang += [dict(call_id=r["iid"], language=r["language"], doc=r["doc"], problem=x["n"], verdict=x["verdict"], why=x["why"], text=rep["problems"][x["n"] - 1])
                 for x in r["lc"]["items"] if x["verdict"] != "English"]
        user = J.user_message(T.flaws_for(r["code6"]), rep)
        leaks += [(c, m.group(0)) for m in LEAK.finditer(user)]
        ji.append(dict(code=c, doc=r["doc"], n_problems=rep["n_problems"], problems=rep["problems"], user_sha256=sha(user.encode("utf-8"))))
    ji.sort(key=lambda x: x["code"]); random.Random(f"{SEED}|judge_order").shuffle(ji)
    ji = [dict(judge_order=k, **x) for k, x in enumerate(ji, 1)]
    jsonl = lambda xs: "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in xs).encode("utf-8")

    def table_csv(xs, cols):
        s = io.StringIO(); w = csv.DictWriter(s, cols, lineterminator="\n"); w.writeheader(); w.writerows(xs)
        return s.getvalue().encode("utf-8")
    b = jsonl(ji)
    files = {"parsed/reply_table.csv": table_csv(table, list(table[0])), "parsed/parsed_trial.jsonl": jsonl(parsed),
             "parsed/not_english.csv": table_csv(lang, ["call_id", "language", "doc", "problem", "verdict", "why", "text"]),
             "judge_inputs/judge_inputs_round.jsonl": b, "judge_inputs/meta.json": (json.dumps(dict(n_replies=len(ji), sha256=sha(b))) + "\n").encode()}
    return files, leaks


def main(argv=None, d=HERE):
    argv, d = (sys.argv[1:] if argv is None else argv), Path(d)
    if argv not in (["--parse", "--i-approve"], ["--parse", "--i-approve", "--allow-unsent"]):
        print("REFUSED: needs --parse --i-approve (nothing written)"); return 2
    if (d / "parsed").exists() or (d / "judge_inputs").exists():
        print("REFUSED: parsed/ or judge_inputs/ already exists; never overwritten"); return 2
    rows, bad = collect(d, "--allow-unsent" in argv)
    if bad:
        print(f"STOP: {len(bad)} check(s) failed; nothing written:\n  - " + "\n  - ".join(bad)); return 2
    files, leaks = build(rows)
    if leaks:
        print(f"STOP: a model name or id is in {len(leaks)} place(s) of the judge messages; nothing written: {leaks[:10]}"); return 2
    log = R.log_path(d, MODEL)
    files["parsed/hashes.csv"] = ("file,sha256\n" + "".join(f"{f},{sha(b)}\n" for f, b in sorted(files.items())) + f"{log.relative_to(d).as_posix()},{sha(log.read_bytes())}\n").encode()
    (d / "parsed").mkdir(); (d / "judge_inputs").mkdir()
    for f, b in files.items():
        with open(d / f, "xb") as fh:
            fh.write(b)
    for name in C.LANGS.values():
        rs = [r for r in rows if r["language"] == name]
        print(f"{name}: planned {len(rs)} | " + " | ".join(f"{k} {sum(r['status'] == k for r in rs)}" for k in ("usable", "unusable", "no_answer", "not_sent")))
        for r in rs:
            if r["status"] != "usable":
                print(f"  {r['doc']}: {r['status']} ({r['reason']})")
            elif r["lc"]["verdict"] not in ("English", "no problems listed"):
                print(f"  {r['doc']}: reply language {r['lc']['verdict']}; see parsed/not_english.csv")
    print(f"[saved] parsed/ and judge_inputs/ | {files['judge_inputs/judge_inputs_round.jsonl'].count(chr(10).encode())} replies for the judge | no scores shown")
    return 0


if __name__ == "__main__":
    sys.exit(main())
