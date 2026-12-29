"""run_judge_glm54.py (2026-12-28, PILOT): the SAME judge as for Mistral 5 Flash, for the 120 GLM 5.4 replies.

  python -I -B -X utf8 run_judge_glm54.py --dry-run
  python -I -B -X utf8 run_judge_glm54.py --run --i-approve --model zai-glm-5-3-flash [--max-calls N] [--retry-failed]     PAID

Everything is paid_round2_2026-12-27/run_judge_round2.py itself (hash-pinned, unchanged): judge zai-glm-5-3-flash on Mistral's API,
temperature 0, json_object, reasoning_effort high, max_tokens 65536, the same instructions, flaws, message builder, answer checks, retries,
stop rules and $1 cap. Changed in memory only: the folder (judge_inputs/ and judge_runs/glm54/ here).
--run is refused until the blank hand-check sheet has been made. SEALED: only counts, failures, tokens and spend are shown.
"""
import hashlib, importlib.util, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "paid_round2_2026-12-27" / "run_judge_round2.py"
BASE_SHA = "5c7d74f182a74b7a034b769a1988cd9dafb7de139228f231d7cc1b45de475d0c"
if hashlib.sha256(BASE.read_bytes()).hexdigest() != BASE_SHA:
    raise SystemExit("STOP: run_judge_round2.py hash differs from the pinned value; nothing imported")
_s = importlib.util.spec_from_file_location("run_judge_round2_readonly", BASE)
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)
J.SET = "glm54"


def main(argv=None, d=HERE):
    argv = sys.argv[1:] if argv is None else argv
    if "--run" in argv and not (Path(d) / "handcheck_glm24_pick.csv").is_file():
        raise SystemExit("REFUSED: make the blank hand-check sheet first")
    return J.main(argv, out_dir=Path(d))


if __name__ == "__main__":
    sys.exit(main())
