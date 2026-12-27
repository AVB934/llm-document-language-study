# Note: one added line in the judge's user message (17 December 2026)

- The user part of every judge message (built by run_judge_2026-12-17.py) starts with this heading line:
  PLANTED FLAWS (use these ids in your JSON: F1, F2, F3, F4)
- The words "use these ids in your JSON: F1, F2, F3, F4" are NOT in judge_instructions_v1.txt.
  They were added because the instructions say only "<flaw id>" and the judge is shown labels F1-F4, not study ids.
- judge_instructions_v1.txt is unchanged (sha256 d022b766b202ea6ddd2900d9ba324fd1519172cd2aee341deb01c1254b216969)
  and is sent as the system message exactly as saved.
- Example of a full message: dryrun/example_message_R-3RCP.txt.
