# model_check_2026-12-13

First small test, to help choose the study models. **Not study data.** Four models got two calls each: the real prompt for DOC-01, and a
short Telugu text to translate. All 8 calls gave a reply.

- Models: Gemini 3.5 Flash, Gemini 3.5 Flash-Lite, Nemotron 3 Ultra, Muse Ember 1.1.
- `*_real_reply.txt`, `*_telugu_reply.txt`: the replies. `*_raw.json`: the full answers of the services.
- `calls_log.jsonl`: one line per call.
- `token_count_telugu_vs_english.json`: the Telugu test sentence used 31 tokens, the English one 19. This is one short text only.
- `test_call.py`, `lookup_models.py`, `count_tokens.py`: the scripts. They need API keys and internet.

Two calls per model do not prove how good a model is.
