"""check_saved_replies.py: old reader against new reader on every saved reply. Reads only; prints only (no scores).
Part 1: all paid replies (prompt_v3, JSON). Part 2: the free-model replies (older text format): the lines after "Problems:"
go through both splitters. No judge answer, marking key or .env is opened.   python -I -B -X utf8 check_saved_replies.py"""
import collections, glob, importlib.util, json, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_s = importlib.util.spec_from_file_location("v3b", HERE / "parse_reply_v3b.py")
V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
PAID = {"round 1 (study)": "paid_round_2026-12-22/raw/*/*.json", "round 2 (study)": "paid_round2_2026-12-27/raw/*/*.json",
        "first paid test": "paid_test_2026-12-21/raw/*.json", "round 2 test calls": "paid_round2_2026-12-27/test_calls/raw/*/*.json",
        "GLM 32k test (Mistral)": "paid_round2_2026-12-27/glm_32k_test/raw/*/*.json",
        "GLM test (OpenRouter)": "glm54_openrouter_test_2026-12-27/run/raw/*.json"}
bad = []


def files(pattern):
    return [Path(p) for p in sorted(glob.glob(str(ROOT / pattern)))]


def reply(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    if "choices" not in d:
        return None, None
    c = d["choices"][0]; m = c["message"]["content"]
    return (m if isinstance(m, str) else "".join(x.get("text") or "" for x in m or [] if x.get("type") == "text")), c.get("finish_reason")


changed, warned = [], []
for name, pat in PAID.items():
    n = none = 0; tot = collections.defaultdict(lambda: [0, 0, 0, 0])
    for f in files(pat):
        text, fr = reply(f)
        if text is None:
            none += 1; continue
        n += 1
        a, b = V.OLD.parse(text, fr), V.parse(text, fr)
        who = f.parent.name if f.parent.name != "raw" else f.stem.rsplit("_DOC", 1)[0] if "_DOC" in f.stem else "z-ai/glm-5.4"
        t = tot[who]; t[0] += 1; t[1] += a["n_problems"]; t[2] += b["n_problems"]
        w = b.pop("warnings")
        if w:
            warned.append((name, who, f.stem, w))
        if a["n_problems"] != b["n_problems"]:
            t[3] += 1; changed.append((name, who, f.stem, a["n_problems"], b["n_problems"]))
            if (a["scores"], a["total"]) != (b["scores"], b["total"]) or a["status"] != b["status"]:
                bad.append(f"{f.name}: scores or status changed")
            joined = re.sub(r"\s+", " ", " ".join(f"{i}. {p}" for i, p in enumerate(b["problems"], 1)))
            if joined != re.sub(r"\s+", " ", " ".join(f"{i}. {p}" for i, p in enumerate(a["problems"], 1))):
                bad.append(f"{f.name}: text lost or altered by the split")
        elif a != b:
            bad.append(f"{name} {f.name}: something else changed")
    print(f"{name}: {n} replies, {none} files without a reply (refused calls)")
    for who, (k, o, nw, c) in tot.items():
        print(f"   {who}: {k} replies | problems before {o}, now {nw} | replies changed {c}")
print("\nReplies whose count changes:")
for x in changed:
    print("  ", *x[:3], f"{x[3]} -> {x[4]}")
print("Warnings:")
for x in warned:
    print("  ", *x[:3], x[3])
lite = [x for x in changed if "flash-lite" in x[1]]
glm = [x for x in changed if "glm" in x[1]]
if len(lite) != 17 or any(x[0] != "round 1 (study)" for x in lite) or sum(x[4] - x[3] for x in lite) != 30:
    bad.append("Flash-Lite: not the expected 17 replies / 245 to 275")
if len(changed) != len(lite) + len(glm):
    bad.append("a paid reply of another model changed")

print("\nFree-model replies (older text format)")
items = []
for f in ("pilot5_english_free/calls.jsonl", "intellect_pilot_2026-12-20/calls.jsonl"):
    for ln in (ROOT / f).read_text(encoding="utf-8").splitlines():
        r = json.loads(ln) if ln.strip() else {}
        if r.get("reply"):
            items.append((f.split("/")[0], r["key"], r["reply"]))
for d in ("model_check_2026-12-13", "names_check_2026-12-14", "telugu_check_2026-12-14", "flint_check_2026-12-20", "intellect_check_2026-12-20"):
    items += [(d, f.name, f.read_text(encoding="utf-8")) for f in files(d + "/*_reply.txt")]
cnt = collections.Counter()
for src, key, text in items:
    m = re.search(r"^[#*_\s]*problems[*_\s]*:[*_]*", text, re.I | re.M)
    if not m:
        cnt[src, "no Problems: section, not compared"] += 1; continue
    desc = text[m.end():]
    a, b = V.OLD.split_problems(desc), V.split_problems(desc)
    same = a == b[:4]
    cnt[src, "same" if same else "CHANGED"] += 1
    if not same:
        print("   CHANGED", src, key, len(a[0]), "->", len(b[0])); bad.append(f"free reply changed: {src} {key}")
    if b[4]:
        print("   warning", src, key, b[4])
    s = V.stray_ending(desc) if desc.strip() and not b[1] else None
    if s:
        print("   warning", src, key, s)
for (src, what), k in sorted(cnt.items()):
    print(f"   {src}: {k} {what}")
print("\nRESULT:", "AS EXPECTED" if not bad else "NOT AS EXPECTED")
for x in bad:
    print("  -", x)
sys.exit(1 if bad else 0)
