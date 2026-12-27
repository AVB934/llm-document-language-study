# names_check_2026-12-14

A test after the names of the marking criteria were changed. **Not study data.** One English and one Telugu call for DOC-01 to each of
three models.

| Model | English | Telugu |
|---|---|---|
| Gemini 3.5 Flash-Lite | Reply | Reply |
| Nemotron 3 Ultra | Reply | **Empty twice, no reply** |
| Muse Ember 1.1 | Reply | Reply |

- `names_call.py` made the calls. `analyse.py` made `analysis.json`.
- `check_prompts.py` checked all 24 prompts. The newer version is in `names_check_2026-12-15/`.
- `*_raw.json`, `*_reply.txt`: the answers, including the two empty ones.

The records do not prove why Nemotron gave no reply.
