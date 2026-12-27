"""show_refusals.py (2026-12-24): why were judge calls refused? Read-only, one file: <run folder>/calls.jsonl.
No network, no key, no .env. Writes nothing.

  python -I -X utf8 show_refusals.py judge_run1

Looks only at the failed attempts. Prints, once per different refusal, with how often it occurred: error type, error code,
provider name, wait times, OpenRouter's message and the provider's own message. Nothing else is printed.
  * Blind codes, emails, keys, user / account ids and other long id-like strings are replaced by [removed].
  * A message over 400 characters, or one that is not plain text, is not shown, only its length (it could repeat request text).
  * The body of an "empty" attempt is never looked at (it could hold judge text).
On any error: only the error type and the line number of calls.jsonl, never the line.
"""
import collections, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_CHARS = 400
KINDS = ("http_error", "api_error", "error", "empty")
IDS = re.compile(r"[^\s@]+@[^\s@]+"                                              # email
                 r"|\bsk-[A-Za-z0-9_-]+"                                         # key
                 r"|\b(?:user|org|acct|account|req|gen|key)[_-][A-Za-z0-9_-]*[0-9][A-Za-z0-9_-]*"   # ids with a prefix
                 r"|\b(?=[A-Za-z_-]*[0-9])[A-Za-z0-9_-]{16,}", re.I)             # long strings with a digit, UUIDs too
AT = {"line": 0}


def as_dict(x):
    return x if isinstance(x, dict) else {}


def clean(x, codes):
    """A message that is safe to print, or only its length."""
    if x is None or x == "":
        return "none"
    if not isinstance(x, str):
        return "[not plain text, not shown]"
    if len(x) > MAX_CHARS:
        return f"[{len(x)} characters, too long, not shown]"
    for c in codes:
        x = x.replace(c, "[removed]")
    return " ".join(IDS.sub("[removed]", x).split())


def code_of(x):
    if isinstance(x, int) and not isinstance(x, bool):
        return str(x)
    return x if isinstance(x, str) and re.fullmatch(r"[0-9]{3}", x) else "none"


def wait_of(x):
    """Only a plain number is shown."""
    s = str(x).strip() if isinstance(x, (int, float, str)) and not isinstance(x, bool) else ""
    return s if re.fullmatch(r"[0-9]{1,15}(?:\.[0-9]{1,6})?", s) else "none" if s == "" else "other format"


def refusal(a, codes):
    """The printable facts of one failed attempt."""
    kind = a.get("kind") if a.get("kind") in KINDS else "other"
    body = a.get("body") if kind in ("http_error", "api_error") else None
    note = None
    if isinstance(body, str):                # http errors are saved as text
        try:
            body = json.loads(body)
        except ValueError:
            note = f"[body is not JSON, {len(body)} characters, not shown]"
    err = as_dict(as_dict(body).get("error"))
    meta = as_dict(err.get("metadata"))
    heads = {str(k).lower(): v for k, v in as_dict(meta.get("headers")).items()}
    return (("error type", kind),
            ("HTTP status", code_of(a.get("http_status"))),
            ("error code", code_of(err.get("code"))),
            ("provider", clean(meta.get("provider_name"), codes)),
            ("wait, Retry-After header (seconds)", wait_of(a.get("retry_after"))),
            ("wait, in the error details (seconds)", wait_of(meta.get("retry_after_seconds", heads.get("retry-after")))),
            ("limit resets at (as given)", wait_of(heads.get("x-ratelimit-reset"))),
            ("OpenRouter's message", note or clean(err.get("message"), codes)),
            ("provider's own message", clean(meta.get("raw"), codes)))


def main(argv):
    try:
        if len(argv) != 1 or not re.fullmatch(r"judge_run[0-9]+", argv[0]):
            print("REFUSED: needs one run folder, judge_run<N>")
            return 2
        recs = []
        for i, line in enumerate((HERE / argv[0] / "calls.jsonl").read_text(encoding="utf-8").split("\n"), 1):
            AT["line"] = i
            if line.strip():
                r = json.loads(line)
                recs.append((i, r["code"], r["failed_attempts"]))
        codes = sorted({c for _, c, _ in recs}, key=len, reverse=True)
        found = collections.Counter()
        for i, _, attempts in recs:
            AT["line"] = i
            for a in attempts:
                found[refusal(a, codes)] += 1
        AT["line"] = 0
        print(f"failed attempts: {sum(found.values())} | different refusals: {len(found)}")
        for n, (facts, times) in enumerate(found.most_common(), 1):
            print(f"\nrefusal {n}: {times} time(s)")
            for name, value in facts:
                print(f"  {name}: {value}")
        return 0
    except BaseException as e:               # noqa: BLE001  type and line number only
        print(f"FAILED: {type(e).__name__} at line {AT['line']}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
