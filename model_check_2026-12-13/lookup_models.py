"""lookup_models.py (2026-12-13): PART A, read-only lookup. Calls only models-list / key-info endpoints. No completion calls.

Keys are read from ../.env into memory and sent only in request headers. They are never printed or saved.
The OpenRouter key-info 'label' field (it can contain part of the key) is dropped before saving.
Writes, in this folder: openrouter_models_all.json, openrouter_models_free.json, openrouter_key_info.json, google_models.json
"""
import json, re, urllib.request, datetime as dt
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = HERE.parent / ".env"


def load_env(names):
    vals = {}
    for ln in ENV.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$", ln)
        if m and m.group(1) in names:
            vals[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return vals


def get(url, headers):
    req = urllib.request.Request(url, headers={"User-Agent": "model-check-script", **headers})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def scrub(obj, secrets):
    """Remove any secret text from a JSON object (belt and braces)."""
    s = json.dumps(obj, ensure_ascii=False)
    for k in secrets:
        if k and k in s:
            s = s.replace(k, "[REMOVED]")
    return json.loads(s)


keys = load_env({"OPENROUTER_API_KEY", "GEMINI_API_KEY"})
secrets = list(keys.values())
stamp = dt.datetime.now().isoformat(timespec="seconds")
print("keys loaded:", sorted(keys), "(values not shown)")

# OpenRouter: models list (public endpoint) and key info (limits, credit, free tier)
orm = get("https://openrouter.ai/api/v1/models", {})
free = [m for m in orm["data"] if str(m.get("pricing", {}).get("prompt")) in ("0", "0.0")
        and str(m.get("pricing", {}).get("completion")) in ("0", "0.0")]
(HERE / "openrouter_models_all.json").write_text(json.dumps(dict(fetched_at=stamp, **orm), indent=1, ensure_ascii=False), encoding="utf-8")
(HERE / "openrouter_models_free.json").write_text(json.dumps(dict(fetched_at=stamp, data=free), indent=1, ensure_ascii=False), encoding="utf-8")
ki = get("https://openrouter.ai/api/v1/key", {"Authorization": "Bearer " + keys["OPENROUTER_API_KEY"]})
ki.get("data", {}).pop("label", None)
(HERE / "openrouter_key_info.json").write_text(json.dumps(scrub(dict(fetched_at=stamp, **ki), secrets), indent=1), encoding="utf-8")
print("OpenRouter: all models", len(orm["data"]), "| free (prompt and completion price 0):", len(free))
print("OpenRouter key info (label removed):", json.dumps(scrub(ki, secrets)))

# Google AI Studio: models this key can list
gm, token = [], ""
while True:
    url = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000" + (f"&pageToken={token}" if token else "")
    page = get(url, {"x-goog-api-key": keys["GEMINI_API_KEY"]})
    gm += page.get("models", []); token = page.get("nextPageToken", "")
    if not token:
        break
(HERE / "google_models.json").write_text(json.dumps(scrub(dict(fetched_at=stamp, models=gm), secrets), indent=1, ensure_ascii=False), encoding="utf-8")
print("Google models listed:", len(gm))

# final safety check: no key text in any file written
for f in HERE.glob("*.json"):
    t = f.read_text(encoding="utf-8")
    assert not any(k and k in t for k in secrets), f"key text found in {f.name}"
print("checked: no key text in saved files")
