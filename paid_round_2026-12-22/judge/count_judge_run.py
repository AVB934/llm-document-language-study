"""count_judge_run.py (2026-12-24): read-only counts of one judge run folder. SEALED: never prints an answer, a blind code,
a message, a validator error or any other text from the files. No network, no key, no .env. Writes nothing.

  python -I -X utf8 count_judge_run.py judge_run1

Everything printed is a number or a word from the fixed lists below; any other word is shown as "other".
On any error: only the error type, the file and the line number, never the line.
"""
import collections, json, re, statistics, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
N_REPLIES = 480
STATUS = ("ok", "invalid_json", "failed", "provider_mismatch")
KINDS = ("http_error", "api_error", "error", "empty")
ERRORS = ("TimeoutError", "URLError", "ConnectionResetError", "ConnectionAbortedError", "RemoteDisconnected",
          "IncompleteRead", "JSONDecodeError", "SSLError")
FILES = ("attempts.jsonl", "calls.jsonl", "spend_checks.jsonl")
AT = {"file": "-", "line": 0}                # where we are, for the error message


def number(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else "unreadable"


def word(x, allowed):
    return x if isinstance(x, str) and x in allowed else "other"


def error_label(a):
    """Error type and code of one failed attempt, from the fixed lists and whole numbers only."""
    kind = word(a.get("kind"), KINDS)
    if kind == "http_error":
        return f"{kind} {number(a.get('http_status'))}"
    if kind == "api_error":
        body = a.get("body")
        err = body.get("error") if isinstance(body, dict) else None
        code = err.get("code") if isinstance(err, dict) else None
        if isinstance(code, str) and re.fullmatch(r"[0-9]{3}", code):
            code = int(code)
        return f"{kind} {number(code)}"
    if kind == "error":
        return f"{kind} {word(str(a.get('error')).split(':')[0], ERRORS)}"
    return kind


def records(name, lines):
    AT["file"] = name
    for i, line in enumerate(lines, 1):
        AT["line"] = i
        if line.strip():
            yield json.loads(line)


def show(title, counts):
    print(f"{title}: " + (", ".join(f"{k} = {n}" for k, n in sorted(counts.items(), key=lambda x: str(x[0]))) or "none"))


def spread(title, xs):
    if xs:
        print(f"{title}: n {len(xs)}, min {min(xs):.1f}, median {statistics.median(xs):.1f}, "
              f"mean {statistics.mean(xs):.1f}, max {max(xs):.1f}")
    else:
        print(f"{title}: none")


def count(attempts, calls, spend):
    n_att = collections.Counter(word(r.get("kind"), ("first", "retry", "retry1 first")) for r in records(FILES[0], attempts))
    status, tries, errors = collections.Counter(), collections.Counter(), collections.Counter()
    seconds, failed_seconds, seen, in_records = [], [], set(), 0
    for r in records(FILES[1], calls):
        seen.add(r["code"])                  # only counted, never printed
        status[word(r["status"], STATUS)] += 1
        tries[number(r["tries"])] += 1
        in_records += r["tries"]
        if r["status"] != "failed":
            seconds.append(float(r["seconds"]))
        for a in r["failed_attempts"]:
            errors[error_label(a)] += 1
            failed_seconds.append(float(a["seconds"]))
    readings = []
    for r in records(FILES[2], spend):
        f = r["free_model_daily_requests"]
        f = f if isinstance(f, dict) else {}
        when = r["when"] if re.fullmatch(r"before|after|after [0-9]+ calls", str(r["when"])) else "other"
        readings.append((when, number(r["usage"]), number(f.get("used")), number(f.get("limit"))))
    AT.update(file="-", line=0)
    print(f"replies with a record: {len(seen)} (records {sum(status.values())}) | left: {N_REPLIES - len(seen)} of {N_REPLIES}")
    show("status", {s: status[s] for s in STATUS + ("other",) if status[s] or s != "other"})
    print(f"attempts sent: {sum(n_att.values())} | attempts inside the records: {in_records}")
    show("attempts by kind", n_att)
    show("tries per reply", tries)
    show("failed attempts by error type and code", errors)
    spread("seconds per answered reply (its successful attempt)", seconds)
    spread("seconds per failed attempt", failed_seconds)
    for when, usage, used, limit in readings:
        print(f"usage {when}: {usage} | free requests today {used} of {limit}")


def main(argv):
    try:
        if len(argv) != 1 or not re.fullmatch(r"judge_run[0-9]+", argv[0]):
            print("REFUSED: needs one run folder, judge_run<N>")
            return 2
        lines = []
        for name in FILES:
            AT.update(file=name, line=0)
            lines.append((HERE / argv[0] / name).read_text(encoding="utf-8").split("\n"))
        count(*lines)
        return 0
    except BaseException as e:               # noqa: BLE001  type and line number only, never the message or the line
        print(f"FAILED: {type(e).__name__} at {AT['file']} line {AT['line']}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
