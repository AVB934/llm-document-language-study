"""trial_judge.py (2026-12-30, TRIAL): the SAME judge as for the English GLM 5.4 replies, for the usable replies of the language trial.

  python -I -B -X utf8 trial_judge.py --dry-run
  python -I -B -X utf8 trial_judge.py --run --i-approve --model zai-glm-5-3-flash [--max-calls N] [--retry-failed]     PAID

Everything is paid_round2_2026-12-27/run_judge_round2.py itself (hash-pinned, unchanged): judge, instructions, settings, message, answer checks,
retries, stop rules, the worst case counted in bytes, and the $1 cap. Changed in memory only: the folder (judge_inputs/ and judge_runs/trial/ here).
SEALED: only counts, failures, tokens and spend are shown.
"""
import hashlib, importlib.util, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "paid_round2_2026-12-27" / "run_judge_round2.py"
BASE_SHA = "5c7d74f182a74b7a034b769a1988cd9dafb7de139228f231d7cc1b45de475d0c"
if hashlib.sha256(BASE.read_bytes()).hexdigest() != BASE_SHA:
    raise SystemExit("STOP: run_judge_round2.py hash differs from the pinned value; nothing imported")
_s = importlib.util.spec_from_file_location("run_judge_round2_trial", BASE)
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)
J.SET = "trial"


def main(argv=None, d=HERE):
    return J.main(sys.argv[1:] if argv is None else argv, out_dir=Path(d))


if __name__ == "__main__":
    sys.exit(main())
