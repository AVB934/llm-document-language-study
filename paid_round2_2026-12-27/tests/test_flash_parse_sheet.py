"""Offline tests of parse_round2_flash.py and handcheck_flash10/build_handcheck_flash10.py, on 120 made-up replies. Fake key and server,
network blocked, files only in tests/_tmp_flash/ (removed at the end). The real key file and the real logs are never opened."""
import builtins, contextlib, csv, importlib.util, io, json, os, re, shutil, socket, sys, zipfile
from pathlib import Path
sys.dont_write_bytecode = True
os.environ.pop("MISTRAL_API_KEY", None)
H = Path(__file__).resolve().parent.parent; TMP = H / "tests" / "_tmp_flash"
bad_open = []
def guard(real):
    def f(file, mode="r", *a, **k):
        if isinstance(file, (str, os.PathLike)):
            p = Path(os.path.abspath(file))
            if p == H.parent / ".env" or H / "logs" in p.parents or H / "raw" in p.parents or (any(c in mode for c in "wax+") and TMP not in p.parents):
                bad_open.append(str(p)); raise RuntimeError("forbidden file " + str(p))
        return real(file, mode, *a, **k)
    return f
def no_net(*a, **k): raise OSError("network blocked")
TMP.mkdir(); builtins.open = guard(builtins.open); io.open = guard(io.open)
socket.socket.connect = no_net; socket.create_connection = no_net; socket.getaddrinfo = no_net
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
F = load("flash", H / "parse_round2_flash.py"); B = load("sheet", H / "handcheck_flash10" / "build_handcheck_flash10.py")
N2 = load("runner", H / "run_round2.py"); T = N2.T; FL = N2.FLASH
RES, OUT = [], []
def ok(n, c, d=""): RES.append(bool(c)); print("PASS" if c else "FAIL", n, "" if c else "<-- " + str(d)[-700:])
class Resp:
    status = 200
    def __init__(s, b): s.b = b
    def __enter__(s): return s
    def __exit__(s, *a): return False
    def read(s): return s.b
DOC = {T.build_prompt(d): d for d in N2.R.DOCS}; count = {}
def srv(req, timeout=None):
    b = json.loads(req.data); d = DOC[b["messages"][0]["content"]]; count[d] = k = count.get(d, 0) + 1
    s = next(x for x in re.findall(r"[A-Z][^.\n]{40,160}\.", T.doc_text(d)) if " - " not in x)
    flaw = "None" if k == 2 else f"1. {s} - Made-up reason {k} & <b>."
    t = json.dumps({"company_and_products": 3, "target_market_and_customers": 3, "competition": 2, "strategy_and_growth_plans": 3, "financial_summary": 2, "flaw_description": flaw})
    return Resp(json.dumps({"id": "x", "model": b["model"], "choices": [{"finish_reason": "stop", "message": {"content": [{"type": "text", "text": t}]}}],
                            "usage": {"prompt_tokens": 2000, "completion_tokens": 900, "completion_tokens_details": {"reasoning_tokens": 700}}}).encode())
def quiet(fn, *a, **k):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): c = fn(*a, **k)
    OUT.append(o.getvalue()); return c, o.getvalue()
d = TMP / "r"; d.mkdir()
for f in ("round2_config.json", "run_order.json"): (d / f).write_bytes((H / f).read_bytes())
(d / "env.txt").write_text("MISTRAL_API_KEY=FAKEabcd1234EFGH5678ijkl9012MNOP\n")
go = lambda n: quiet(N2.R.run_model, FL, d, d / "env.txt", srv, lambda x: None, None, n, False)
go(119)
ok("119 replies: the logs cannot be frozen", quiet(F.main, ["--freeze-logs", "--i-approve"], d)[0] == 2 and not (d / "final_hashes.json").exists())
go(None)
ok("refused without --i-approve", quiet(F.main, ["--freeze-logs"], d)[0] == 2)
ok("120 replies: logs frozen", quiet(F.main, ["--freeze-logs", "--i-approve"], d)[0] == 0 and list(json.loads((d / "final_hashes.json").read_text())) == [f"logs/{FL}.jsonl"])
e = TMP / "e"; shutil.copytree(d, e); (e / "logs" / f"{FL}.jsonl").open("a").write("\n")
ok("log changed after freezing: STOP, nothing written", quiet(F.main, ["--parse", "--i-approve"], e)[0] == 2 and not (e / "parsed").exists())
e = TMP / "g"; shutil.copytree(d, e); (e / "logs" / f"{N2.GLM}.jsonl").write_text("{}\n")
ok("a GLM study log: STOP", quiet(F.main, ["--parse", "--i-approve"], e)[0] == 2 and not (e / "parsed").exists())
e = TMP / "w"; shutil.copytree(d, e); next((e / "raw" / FL).iterdir()).write_text("{}")
ok("a changed raw file: STOP", quiet(F.main, ["--parse", "--i-approve"], e)[0] == 2 and not (e / "parsed").exists())
ok("sheet refused before the parse step", quiet(B.run, ["--pick", "--i-approve"], d / "judge_inputs", d)[0] == 2)
c, o = quiet(F.main, ["--parse", "--i-approve"], d)
ji = [json.loads(x) for x in (d / "judge_inputs/judge_inputs_round.jsonl").read_text(encoding="utf-8").splitlines()]
ok("parse: 120 blind replies, 5 per document, Q- codes", c == 0 and len(ji) == 120 and len({x["code"] for x in ji}) == 120 and all(x["code"].startswith("Q-") for x in ji) and json.loads((d / "judge_inputs/meta.json").read_text())["n_replies"] == 120, o)
ok("the screen shows 120 = 1 x 120 and no score", "120 replies = 1 x 120" in o and "score" not in o.lower(), o)
ok("the blind file has no model, id or score", all(set(x) == {"judge_order", "code", "doc", "n_problems", "problems", "user_sha256"} for x in ji))
ok("a second parse is refused", quiet(F.main, ["--parse", "--i-approve"], d)[0] == 2)
o1, o2 = TMP / "s1", TMP / "s2"; o1.mkdir(); o2.mkdir()
ok("sheet refused without --i-approve", quiet(B.run, ["--pick"], d / "judge_inputs", o1)[0] == 2 and not list(o1.iterdir()))
c, o = quiet(B.run, ["--pick", "--i-approve"], d / "judge_inputs", o1); quiet(B.run, ["--pick", "--i-approve"], d / "judge_inputs", o2)
P = list(csv.DictReader((o1 / B.PICK).open(encoding="utf-8"))); by = {x["code"]: x for x in ji}
ok("10 replies, 10 documents, all with problems", c == 0 and len(P) == 10 and len({p["doc"] for p in P}) == 10 and all(by[p["code"]]["problems"] and by[p["code"]]["doc"] == p["doc"] for p in P), o)
ok("same seed, same files", all((o1 / f).read_bytes() == (o2 / f).read_bytes() for f in (B.SHEET, B.PICK, B.HASHES)))
z, tz = zipfile.ZipFile(o1 / B.SHEET), zipfile.ZipFile(B.L.B.TEMPLATE); x = z.read("xl/worksheets/sheet1.xml").decode(); t = z.read("xl/sharedStrings.xml").decode()
ok("same layout as before (styles, column widths, heading text)", z.testzip() is None and z.read("xl/styles.xml") == tz.read("xl/styles.xml") and 'width="107.28515625"' in x and "HOW TO MARK" in t and "REPLY 10 of 10" in t)
ok("40 empty mark boxes that take 0 to 3", x.count(' s="8"/>') == 40 and "<formula1>0</formula1><formula2>3</formula2>" in x)
ok("no model name, reply id or score on the sheet", not re.search(r"(?i)\bmistral\b|\bflash\b|\bglm\b|DOC-\d\d\|r\d|company_and_products", t + x + z.read("docProps/core.xml").decode().replace("build_handcheck_flash10", "")))
ok("the screen names no picked reply", not any(p["code"] in o or p["doc"] in o for p in P))
ok("a second sheet is refused", quiet(B.run, ["--pick", "--i-approve"], d / "judge_inputs", o1)[0] == 2)
j = d / "judge_inputs/judge_inputs_round.jsonl"; j.write_bytes(j.read_bytes() + b"\n"); o3 = TMP / "s3"; o3.mkdir()
ok("changed blind file: STOP, nothing written", quiet(B.run, ["--pick", "--i-approve"], d / "judge_inputs", o3)[0] == 2 and not list(o3.iterdir()))
ok("no key piece on screen", not any("FAKEabcd1234EFGH5678ijkl9012MNOP"[i:i + 6] in "".join(OUT) for i in range(27)))
z.close(); shutil.rmtree(TMP); ok("key file, real logs and outside folders never touched", not bad_open, bad_open)
print(f"{sum(RES)}/{len(RES)} passed"); sys.exit(0 if all(RES) else 1)
