"""parse_round2_flash.py (2026-12-27, PILOT): parse step for the 120 Mistral 5 Flash replies only (GLM 5.4 was left out of the round).

  python -I -B -X utf8 parse_round2_flash.py --freeze-logs --i-approve
  python -I -B -X utf8 parse_round2_flash.py --parse --i-approve

This is parse_round2.py itself (hash-pinned, unchanged): same checks, blind codes, leak words and output files. The one change, in
memory: the replies of one model are expected instead of two. The config and the run order still hold both models and are checked as
before. If a GLM 5.4 study log exists, it stops. Offline. Prints counts and hashes only, no scores.
"""
import hashlib, importlib.util, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE_SHA = "31747389c8f3d3e83b906e44eb9a79d3866ad5e10eb77e232f6969ef85d07ba7"
if hashlib.sha256((HERE / "parse_round2.py").read_bytes()).hexdigest() != BASE_SHA:
    raise SystemExit("STOP: parse_round2.py hash differs from the pinned value; nothing imported")
_s = importlib.util.spec_from_file_location("parse_round2_readonly", HERE / "parse_round2.py")
PA = importlib.util.module_from_spec(_s); _s.loader.exec_module(PA)
R, N = PA.R, PA.N
BOTH, FLASH = N.ORDER, N.FLASH
_config, _order = R.load_config, R.load_order


def _with_both(fn, *a):
    R.ORDER = BOTH
    try:
        return fn(*a)
    finally:
        R.ORDER = (FLASH,)


def load_order(d, cfg):
    orders, err = _with_both(_order, d, cfg)
    return ({FLASH: orders[FLASH]} if orders else orders), err


R.load_config = lambda d: _with_both(_config, d)
R.load_order = load_order
R.ORDER = (FLASH,)


def main(argv=None, out_dir=HERE):
    if (Path(out_dir) / "logs" / f"{N.GLM}.jsonl").exists():
        print("STOP: a GLM 5.4 study log exists; this version is for Mistral 5 Flash only (nothing written)"); return 2
    return PA.main(argv, out_dir=out_dir)


if __name__ == "__main__":
    sys.exit(main())
