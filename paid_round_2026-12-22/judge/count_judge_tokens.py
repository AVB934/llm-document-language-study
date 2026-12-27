"""count_judge_tokens.py (2026-12-25): input and output tokens per judge reply, from one judge calls.jsonl.

  python -I -X utf8 count_judge_tokens.py <path to calls.jsonl>

Read-only: opens that one file, writes nothing, no key, no .env, no network. Prints numbers and fixed words only.
The log is SEALED: whole lines are loaded, but only status, code, finish_reason, the three token fields and the token
counts of empty failed attempts are used. The code is used in memory only (no reply counted twice), never printed.
On any error it prints only the error type and the line number of the log (0 = not on a log line), exit 1.
"""
import hashlib, json, math, statistics, sys
from pathlib import Path

ANSWERED = ("ok", "invalid_json")
OTHER = ("failed", "provider_mismatch")
FIELDS = ("tokens_in", "tokens_out", "tokens_reasoning")


class UnknownStatus(Exception): pass
class MissingCode(Exception): pass
class DuplicateReply(Exception): pass
class BadTokenNumber(Exception): pass
class ThinkingAboveOutput(Exception): pass
class LogChanged(Exception): pass
class NeedsOnePath(Exception): pass


def token(x):
    """A whole number, 0 or more; None (missing) stays None."""
    if x is None:
        return None
    if isinstance(x, bool) or not isinstance(x, int) or x < 0:
        raise BadTokenNumber
    return x


def count(raw, at):
    """raw = bytes of the log; at[0] = the line being read (for the error message)."""
    rows, answered, seen = [], set(), set()
    c = dict(records=0, ok=0, invalid_json=0, failed=0, provider_mismatch=0, length=0, empty=0, empty_no_usage=0,
             empty_in=0, empty_out=0)
    for n, line in enumerate(raw.split(b"\n"), 1):
        at[0] = n
        if not line.strip():
            continue
        r = json.loads(line.decode("utf-8"))
        status, code = r.get("status"), r.get("code")
        if status not in ANSWERED + OTHER:
            raise UnknownStatus
        if not isinstance(code, str) or not code:
            raise MissingCode
        c["records"] += 1; c[status] += 1; seen.add(code)
        for a in r.get("failed_attempts") or []:
            if a.get("kind") == "empty":                 # came back without an answer, may still have used tokens
                c["empty"] += 1
                u = (a.get("body") or {}).get("usage") or {}
                i, o = token(u.get("prompt_tokens")), token(u.get("completion_tokens"))
                c["empty_no_usage"] += i is None or o is None
                c["empty_in"] += i or 0; c["empty_out"] += o or 0
        if status not in ANSWERED:
            continue
        if code in answered:
            raise DuplicateReply
        answered.add(code)
        i, o, t = (token(r.get(f)) for f in FIELDS)
        if o is not None and t is not None and t > o:
            raise ThinkingAboveOutput                    # thinking would then not be a part of the output
        c["length"] += r.get("finish_reason") == "length"
        rows.append((i, o, t, o - t if o is not None and t is not None else None))
    at[0] = 0
    return rows, c, len(seen), len(seen - answered)


def table_line(name, values):
    v = sorted(x for x in values if x is not None)
    if not v:
        return f"{name:<24}{0:>8}{len(values):>9}" + f"{'-':>11}" * 5
    p90 = v[math.ceil(0.9 * len(v)) - 1]                 # nearest rank
    return (f"{name:<24}{len(v):>8}{len(values) - len(v):>9}{sum(v) / len(v):>11.1f}{statistics.median(v):>11.1f}"
            f"{p90:>11}{v[-1]:>11}{sum(v):>11}")


def report(rows, c, n_replies, n_unanswered, digest):
    out = [f"log sha256 {digest} (same before and after)",
           f"records {c['records']}: ok {c['ok']}, invalid JSON {c['invalid_json']}, failed {c['failed']}, "
           f"wrong provider {c['provider_mismatch']}",
           f"replies {n_replies}: answered {len(rows)}, without a usable answer {n_unanswered}",
           "", f"{'tokens per answer':<24}{'counted':>8}{'missing':>9}{'mean':>11}{'median':>11}{'90th pct':>11}{'max':>11}{'total':>11}"]
    names = ("input", "output (all)", "  of which thinking", "output without thinking")
    out += [table_line(name, [r[k] for r in rows]) for k, name in enumerate(names)]
    out += ["", f"answers stopped at the output limit: {c['length']}",
            f"empty failed attempts (not in the table): {c['empty']}, input tokens {c['empty_in']}, output tokens "
            f"{c['empty_out']}, without full token numbers {c['empty_no_usage']}"]
    return "\n".join(out)


def main(argv):
    at = [0]
    try:
        if len(argv) != 1:
            raise NeedsOnePath
        path = Path(argv[0])
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        text = report(*count(raw, at), digest)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise LogChanged
    except Exception as e:  # noqa: BLE001
        print(f"ERROR {type(e).__name__} line {at[0]}")
        return 1
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
