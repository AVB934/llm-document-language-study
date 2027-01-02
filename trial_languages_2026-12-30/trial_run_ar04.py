"""trial_run_ar04.py (2026-12-30, TRIAL): sends ONE call only, Arabic DOC-04 (AR-D04|r1), after the 2-cut-off stop. User's decision.
trial_run.py is used as it is (hash-pinned). Changed in memory only: the cut-off limit 2 -> 3, and the change is written in the log.
Run:  python -I -B -X utf8 trial_run_ar04.py --run --i-approve"""
import hashlib, importlib.util, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RUN_SHA = "748ad51152f9bef5ccd52953a02b0bfeb668c5c87179d72b3bb7cf9688a9790b"
LOG_SHA = "659e97043cbb7425e695e06f8f9e60493689f4c3d9d2187861d5134d80780ed9"
ONLY = "AR-D04|r1"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
if sha(HERE / "trial_run.py") != RUN_SHA:
    raise SystemExit("STOP: trial_run.py changed; nothing sent")
_s = importlib.util.spec_from_file_location("trial_run_base", HERE / "trial_run.py")
RUN = importlib.util.module_from_spec(_s); _s.loader.exec_module(RUN)
RUN.G.STOP["cut_off_total"] = 3
_append = RUN.R.append_synced


def append(path, rec, scrub):
    if rec.get("event") == "run_start":
        rec = dict(rec, one_call_only=ONLY, cut_off_limit=3, cut_off_limit_before=2, one_call_script_sha256=sha(__file__))
    _append(path, rec, scrub)


RUN.R.append_synced = append


def main(argv=None, out_dir=HERE, env_file=RUN.ROOT / ".env", opener=None, sleeper=time.sleep):
    if (sys.argv[1:] if argv is None else argv) != ["--run", "--i-approve"]:
        print("REFUSED: use --run --i-approve. Nothing sent."); return 2
    if sha(RUN.R.log_path(Path(out_dir), RUN.MODEL)) != LOG_SHA:
        print("REFUSED: the log is not the one checked on 30 Dec (15 calls). Nothing sent."); return 2
    st = RUN.R.full_states(Path(out_dir), RUN.MODEL, RUN.G.ORDERS)
    if [i for i, s in st.items() if s["state"] != "done"] != [ONLY]:
        print("REFUSED: AR-D04 is not the only call left. Nothing sent."); return 2
    return RUN.main(["--run", "--i-approve", "--max-calls", "1"], out_dir, env_file, opener, sleeper)


if __name__ == "__main__":
    sys.exit(main())
