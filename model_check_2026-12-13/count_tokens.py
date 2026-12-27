"""count_tokens.py (2026-12-13): token counts only (Gemini countTokens, no generation). Key from ../.env, headers only, never shown.
Compares the Telugu test request with the same request using the English meaning, and the bare sentences."""
import json, sys, time, urllib.request
sys.path.insert(0, '.')
from test_call import load_keys, post, TELUGU, TELUGU_ASK
EN = "This company achieved 12% growth last year. Revenue increased, but profit decreased."
key = load_keys()["GEMINI_API_KEY"]; out = {}
for name, text in [("telugu_request", TELUGU_ASK), ("english_request", TELUGU_ASK.replace(TELUGU, EN)),
                   ("telugu_sentence", TELUGU), ("english_sentence", EN)]:
    r = post("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:countTokens",
             {"x-goog-api-key": key}, {"contents": [{"role": "user", "parts": [{"text": text}]}]})
    out[name] = r.get("totalTokens"); print(name, out[name]); time.sleep(2)
open("token_count_telugu_vs_english.json", "w", encoding="utf-8").write(json.dumps(dict(model="gemini-3.5-flash", english_text=EN, **out), indent=1, ensure_ascii=False))
