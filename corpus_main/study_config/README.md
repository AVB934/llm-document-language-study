# study_config

**Status: DRAFT v2. These files are NOT frozen.** They may still change.

**Freeze date: 4 January 2027.** Until then, treat everything here as a draft.

Files:
- `prompt_v2.txt`: the prompt template. It has one placeholder, `[document]`.
- `marking_scheme_v2.txt`: the marking scheme. The same text appears inside `prompt_v2.txt`.
- `build_prompt.py`: prints the final prompt for one flawed document (for example `python build_prompt.py DOC-01`).
  The final prompt uses Unix line endings (LF) everywhere; the documents' CRLF line endings are changed to LF in the prompt only, not in the document files.
  `python build_prompt.py --report` lists the prompt length for every document and checks that the two marking scheme texts match. It does not call any model.
