# parser_fix_2026-12-16

The parser is the script that reads the scores and the problem list out of a saved reply. This is a corrected, dated copy of
`pilot5_english_free/parse_reply.py`. The older one was not changed.

Two things are different:

1. A score may be written in square brackets, such as `[3]/4`. Gemini 3.5 Flash-Lite did this in 43 of 120 replies.
2. The total is the sum of the five section scores. The total the model wrote itself is kept separately.

- `parse_reply_2026-12-16.py`: the corrected parser. Later scripts load it by hash, so please do not edit it.
- `test_parser_fix.py` and its output: the comparison with the older parser on all 360 replies.
- `build_parsed_data.py`: wrote `pilot5_results_2026-12-16/parsed_pilot_2026-12-16.jsonl`.
