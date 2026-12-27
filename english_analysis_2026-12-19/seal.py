"""seal.py (english_analysis_2026-12-19): which replies' judge answers a script may read.

Until the user types UNSEAL in the chat (and only then is --unseal UNSEAL added to a command):
  * always open: the 20 practice replies (sample_ids.csv, set = practice);
  * open only once inputs/handmarks_check10_levels.csv exists (the user's own marks): the 10 hand-check replies
    picked on 2026-12-19 with seed 20261216 (pick_handcheck_2026-12-19.py, codes below);
  * every other reply: refused, before its judge answer is read. Only counts are printed, never the codes.
Statuses (ok / failed / ...) are not sealed.
"""
import random
from pathlib import Path

from common import HERE, Stop, load_code_key, sample_sets

UNSEAL_WORD = "UNSEAL"
CHECK10_FILE = HERE / "inputs" / "handmarks_check10_levels.csv"
CHECK10_SEED = 20261216
CHECK10_CODES = ("R-9PVV", "R-9XHW", "R-AKHM", "R-E7WY", "R-J3VJ", "R-JHTH", "R-M4AC", "R-MJ7C", "R-PCJG", "R-VXFA")


class Seal:
    def __init__(self, ins, unseal=None, check10_file=CHECK10_FILE, check10_codes=CHECK10_CODES):
        if unseal is not None and unseal != UNSEAL_WORD:
            raise Stop("STOP: --unseal must be exactly UNSEAL")
        self.open_all = unseal == UNSEAL_WORD
        r2c, _ = load_code_key(ins)
        sets = sample_sets(ins)
        self.practice = set(sets.get("practice", []))
        if len(self.practice) != 20:
            raise Stop(f"STOP: {len(self.practice)} practice replies in the sample list, expected 20")
        self.check10 = {r2c[c] for c in check10_codes} if Path(check10_file).is_file() else set()
        self.allowed = self.practice | self.check10

    def describe(self):
        if self.open_all:
            return "UNSEALED (--unseal UNSEAL): all replies open"
        return (f"sealed: open = 20 practice replies" + (" + 10 hand-check replies (marks file present)" if self.check10
                else " (hand-check replies closed: no marks file yet)"))

    def ok(self, cid):
        return self.open_all or cid in self.allowed

    def require(self, call_ids):
        bad = [c for c in call_ids if not self.ok(c)]
        if bad:
            raise Stop(f"SEALED: {len(bad)} of {len(list(call_ids))} requested replies are sealed (only the practice set"
                       f"{' and the 10 hand-check replies' if self.check10 else ''} is open until UNSEAL). Nothing read, nothing written.")


def recompute_check10(ins, records, seed=CHECK10_SEED):
    """Same procedure as pick_handcheck_2026-12-19.py, without writing anything. Returns the sorted R-codes."""
    r2c, c2r = load_code_key(ins)
    test = sample_sets(ins)["test"]
    answered = [c for c in test if records.status(c) in ("ok", "invalid_json")]
    by_model = {}
    for c in sorted(answered):
        by_model.setdefault(c.split("|")[1], []).append(c)
    models = sorted(by_model)
    rng = random.Random(seed)
    four = rng.choice(models)
    pick = []
    for m in models:
        pick += rng.sample(by_model[m], 4 if m == four else 3)
    return sorted(c2r[c] for c in pick)
