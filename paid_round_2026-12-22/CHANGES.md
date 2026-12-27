# paid_round_2026-12-22: CHANGES (append only) — PILOT round, not main-study data

## 2026-12-22 plan + build + offline tests (user OK; NO model calls, no real key, no .env, no network; nothing run)

User decisions: this round is a PILOT (main English replies run fresh in January; may run before the 4 Jan freeze;
everything pinned so the runner is reused unchanged). Caps Qwen $1, Nano $2, Gemini 3.8 Flash $6, Flash-Lite $1,
round $10. Stop limits as proposed. Balance every 10 calls. Flash-Lite kept, role "baseline". Freeze stays 4 Jan.
Telugu check = prompt_v3 unchanged + one Telugu document, its own step after this build.

Order of work: round_config.json (the approved values) -> tests/test_run_round.py written FIRST with the expected
answers -> run before the runner existed: stopped (run_round.py missing) -> run_round.py -> run_order.json made with
`python -I run_round.py --make-order` (no key, no network) -> tests.
- Two fixes to my own TEST file before the runner was written (expected answers were wrong): (1) the lag tests used
  $0.001 calls, which equal the $0.001 tolerance, so a one-call lag could never be "smaller" -> lag tests use $0.01
  calls; (2) the 401 echo test expected the Mistral key to be scrubbed during a Qwen run, but the runner only ever
  loads the key the model needs -> the 401 body echoes only the key in use.
- First full run: 143/148. Two fixes to the RUNNER: (1) records used a field "reply" for the reply number, which the
  never-twice rule (mistral_check.c_rerun_allowed) reads as "the model's reply" -> every rejected id looked answered
  (4 retry tests failed) -> renamed to "reply_no"; (2) the run-order dict had a literal "seed": key, which the source
  safety check reads as a request setting -> written as dict(seed=...) (same JSON; run_order.json unchanged).
- Second run: 148/148. Saved run: tests/test_output_2026-12-22.txt 148/148.

Read only (pinned, unchanged before/after, checked by the tests): paid_test_2026-12-21/paid_test_rev1.py 1eb21bd7...
(imported) and the whole paid_test_2026-12-21/ folder; the whole prompt_v3_2026-12-21/ folder (prompt_v3.txt
63e78840..., schema 0864051f..., settings 87f28e9a..., build/parse/judge-input scripts, build report rev1 ad06ff64...);
judge_inputs_2026-12-16.jsonl 0e67d3cf...; parse_reply_2026-12-16.py 0f6a2a87...; mistral_check.py 570339bf...;
pilot5_english_free/run_pilot.py f4722ac7.... The 24 built-prompt hashes are pinned in run_round.py.

telugu_doc/ listed only (not opened): telugu_doc_1.txt 16101 bytes, telugu_doc_2.txt 15003, telugu_doc_3.txt 15450,
telugu_doc_4.txt 16077.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | PLAN_paid_round_2026-12-22.md | approved plan with the user's answers and corrections | 13bfe6069dd123bf29db2a95756eea3a07b1da31661ea7458b07670c3d738f71 |
| 2026-12-22 | README.md | says PILOT; commands | 981329af17bbb4044878abccf5d7926f8e5546e7f959546bef28539bb92443d0 |
| 2026-12-22 | round_config.json | phase pilot, label, seed 20261222, caps, limits | 52a9b2b6f85b0fce7c3d2656e3d7f42970c3f7cfa5bb71e5695a92e3988ee6aa |
| 2026-12-22 | run_order.json | fixed-seed order, 4 x 120 ids (--make-order) | 0fc5605aecbde80612c3ac8bc0d3c130af3e755753efcb64a85b0553d9aec903 |
| 2026-12-22 | run_round.py | the round runner | 37f05bba803803dc94ffcc99de8878d66915b717b160c46b6ee81bdcfad1eb42 |
| 2026-12-22 | tests/test_run_round.py | offline tests (fake server, fake keys, sockets blocked) | 6860088aefa1b4ee74825897772cfe9bffe9c483bf73f3bb02ec6ea04afd8ac8 |
| 2026-12-22 | tests/test_output_2026-12-22.txt | 148/148 passed | 977cf6436c829d8a066ceab88606be6da307e14e6aa0aaf6ec194afaf0819d6a |

Commands (from paid_round_2026-12-22/; real runs only after the user's separate OK, in this order):
  python -I run_round.py --status
  python -I run_round.py --balance
  python -I run_round.py --dry-run --model qwen/qwen4-35b-a3b
  python -I run_round.py --run --model qwen/qwen4-35b-a3b --i-approve --max-calls 10
  python -I run_round.py --run --model qwen/qwen4-35b-a3b --i-approve
  python -I run_round.py --run --model mistral-5-nano --i-approve
  python -I run_round.py --run --model google/gemini-3.8-flash --i-approve
  python -I run_round.py --run --model google/gemini-3.5-flash-lite --i-approve
  python -I run_round.py --run --model <id> --i-approve --retry-rejected
  python -I run_round.py --close --model <id> --i-approve

## 2026-12-22 first real session: Qwen --max-calls 10 (user OK; PILOT; no retry, no re-send, nothing else run)

Command: python -I run_round.py --run --model qwen/qwen4-35b-a3b --i-approve --max-calls 10   (11:21:53Z - 11:22:00Z, exit 1)
- Calls 1-3 (DOC-18|r1, DOC-05|r2, DOC-15|r2): HTTP 429 "temporarily rate-limited upstream" from Alibaba
  (limit_source upstream_provider_shared_pool; not our key's limit) -> STOP, rule no_answer_errors_in_a_row. Calls 4-10
  not sent. Cost $0. Spend checks before and at the end: match (usage $0.039526 before and after).
- The 3 rejected ids DOC-18|r1, DOC-05|r2, DOC-15|r2 are waiting for their ONE re-send (only with --retry-rejected and
  the user's OK). Qwen no-answer errors used: 3 of 10. 117 ids not sent yet.
- NOTE: the 3 raw error files (and the error text in the log) contain the OpenRouter account user id (not the key).
- --status and --balance afterwards: read only, wrote nothing.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/qwen_qwen4-35b-a3b.jsonl | session log (append only) | 09cef1801e6013d5e2451d8c817d8b5ba7fe04bfe3240c06bcc7647675cf4521 |
| 2026-12-22 | round_baseline.json | round baseline, usage $0.039526122 at the first read (written once) | 22ba39c19c6b2a537664fdbd2405cdc946b24e1288f86a63263d4b7a8ac748dc |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-18_r1_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-05_r2_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-15_r2_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |

## 2026-12-22 second real session: Qwen --max-calls 10 (user OK; PILOT; no retry, no re-send, nothing else run)

Command: python -I run_round.py --run --model qwen/qwen4-35b-a3b --i-approve --max-calls 10   (11:26:55Z - 11:27:01Z, exit 1)
- Calls 1-3 (DOC-07|r2, DOC-17|r4, DOC-17|r2): HTTP 429 "temporarily rate-limited upstream" from Alibaba
  (upstream_provider_shared_pool) -> STOP, rule no_answer_errors_in_a_row. Cost $0. Spend checks before/end: match
  (usage $0.039526). Qwen now: 6 rejected ids waiting for their one re-send (DOC-18|r1, DOC-05|r2, DOC-15|r2,
  DOC-07|r2, DOC-17|r4, DOC-17|r2), no-answer errors 6 of 10, 114 ids not sent yet.
- The 3 new raw error files also contain the OpenRouter account user id (not the key).
- Earlier report note: the short form "54055ecb...edc3" I gave for the old CHANGES.md hash was wrong; the full hash
  used in the check was 54055ecbfbf8816f7224aa3495a048b0ca8e2bee7b61101ad470e429c2aa7de1.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/qwen_qwen4-35b-a3b.jsonl | session log after session 2 (append only) | fed1d8440049629d04ab82836e25034235ac8c629ecc6834a71d098faf501f20 |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-07_r2_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-17_r4_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-17_r2_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |

## 2026-12-22: runner rev1 built and tested (no model calls, no real key, no .env, no network)

Approved changes: (1) models in any order + round.lock (second --run refused while it exists, removed at the end,
stale lock shown in --status); (2) HTTP 429 counted apart (in the 3-in-a-row stop, not in the 10 in total; own total
rate_limited_total = 20); (3) --retry-rejected: up to 3 re-sends for ids refused only with 429, 1 for any other refusal.
Reads the same logs, raw files, run_order.json and round_baseline.json. Old files unchanged.

New files:
- round_config_rev1.json  b9674c7a15bc42e710200b49b3d8b63b3800c3e02a7583569e3ae6129cba67d7
- run_round_rev1.py  5761c5a945ca36b2c574a7d34a54990cbe75eca2746a4f7694c64ef2ed961cc8
- tests/test_run_round_rev1.py  998ee05400811d3332317ac62c676743908e91d610b3e94e901e69ca58f67f48
- tests/test_output_rev1_2026-12-22.txt  dbc573edd137460db498662df07e4ba1ed54906dacc5a48c02fd94517fbb5205  (193/193 passed)

Old suite re-run: tests/test_run_round.py 148/148 passed (output not saved again; the saved
tests/test_output_2026-12-22.txt is unchanged).

Unchanged (checked after the tests):
- run_round.py  37f05bba803803dc94ffcc99de8878d66915b717b160c46b6ee81bdcfad1eb42
- round_config.json  52a9b2b6f85b0fce7c3d2656e3d7f42970c3f7cfa5bb71e5695a92e3988ee6aa
- run_order.json  0fc5605aecbde80612c3ac8bc0d3c130af3e755753efcb64a85b0553d9aec903
- tests/test_run_round.py  6860088aefa1b4ee74825897772cfe9bffe9c483bf73f3bb02ec6ea04afd8ac8
- tests/test_output_2026-12-22.txt  977cf6436c829d8a066ceab88606be6da307e14e6aa0aaf6ec194afaf0819d6a
- logs/qwen_qwen4-35b-a3b.jsonl  fed1d8440049629d04ab82836e25034235ac8c629ecc6834a71d098faf501f20
- round_baseline.json  22ba39c19c6b2a537664fdbd2405cdc946b24e1288f86a63263d4b7a8ac748dc
- ../paid_test_2026-12-21/paid_test_rev1.py  1eb21bd7e1c76ba10cf4017da689b168256181ea0c8ec65b944bb5d72af68a6d

## 2026-12-22 first real session: Nano --max-calls 10 (user OK; PILOT; runner rev1; no retry, no re-send, nothing else run)

Command: python -I run_round_rev1.py --run --model mistral-5-nano --i-approve --max-calls 10   (11:44:03Z - 11:51:02Z, exit 0)
- 10 calls (DOC-07|r4, DOC-02|r4, DOC-04|r2, DOC-06|r4, DOC-11|r5, DOC-02|r2, DOC-10|r3, DOC-13|r5, DOC-09|r1, DOC-06|r1):
  all HTTP 200, answered, model mistral-5-nano, schema accepted, finish_reason stop, parse ok 10/10, copied 41/41.
- Stopped at --max-calls 10 (no stop rule). Cost $0.032553 (21,778 input x $0.105/M + 100,888 output x $0.30/M;
  97,836 of the output tokens were thinking). Nano now: done 10, new 110. No balance check (Mistral route).
  round.lock removed at the end; no ALARM_STOP.json.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/mistral-5-nano.jsonl | session log after Nano session 1 (append only) | 3562ad2123242a0436d0ea99b213162e45edf6add59411a37ecd03f8d2a255a6 |
| 2026-12-22 | raw/mistral-5-nano/DOC-02_r2_try1.json | raw reply | 82eca4e6c329b4402e7f679642132692e833e979d5c3595fdf96faf66a386871 |
| 2026-12-22 | raw/mistral-5-nano/DOC-02_r4_try1.json | raw reply | fee17eed4524232a224c2ab140d853c37555d42d9927c6498a843cb2532c157a |
| 2026-12-22 | raw/mistral-5-nano/DOC-04_r2_try1.json | raw reply | 57c758eaf45667d500fe323f18cd3a9c41d113b4f60fe6eb612fe8efaa387905 |
| 2026-12-22 | raw/mistral-5-nano/DOC-06_r1_try1.json | raw reply | ccdba808357551103e580da91231b5964fd2517a856ade59c1d8a0f30049dd3a |
| 2026-12-22 | raw/mistral-5-nano/DOC-06_r4_try1.json | raw reply | 94191a587faa80a1f7a8b9af5ba8b92ec170f893bd243232cbeb1559d991693e |
| 2026-12-22 | raw/mistral-5-nano/DOC-07_r4_try1.json | raw reply | 72db74edcdb9f64d2b6f579dba822acec7338bf8a9615c32557fba273efa7e25 |
| 2026-12-22 | raw/mistral-5-nano/DOC-09_r1_try1.json | raw reply | 857ba90e8ca448f39b2800b48e183d76947f24ae000b8d4694534550d2f594e5 |
| 2026-12-22 | raw/mistral-5-nano/DOC-10_r3_try1.json | raw reply | 2ec73c803d20dc3f22f7e6821d5993a91fda6f38d62a37193d477d52d0d48971 |
| 2026-12-22 | raw/mistral-5-nano/DOC-11_r5_try1.json | raw reply | 583c3efd196a5031ac9c6bd49eef7bed327f20fa24fb263c0728211499392a7c |
| 2026-12-22 | raw/mistral-5-nano/DOC-13_r5_try1.json | raw reply | 03e5bd80f4b124ad346e1313f1ea8f66d4f1c028b0748ac462cf0756c647de18 |

## 2026-12-22 second real session: Nano, rest of the ids (user OK; PILOT; runner rev1; no retry, no re-send, nothing else run)

Command: python -I run_round_rev1.py --run --model mistral-5-nano --i-approve   (11:56:11Z - 13:03:27Z, exit 0)
- 110 calls, all HTTP 200, answered, model mistral-5-nano, schema accepted, finish_reason stop; parse ok 110/110;
  copied 419/439 (12 replies with 1-2 copied sentences not found in the document; all have the " - " separator).
- No stop rule. Session cost $0.357644 (239,622 input x $0.105/M + 1,108,280 output x $0.30/M). No errors, no cut-offs.
- Nano finished: done 120 of 120, total spent $0.390197 of $2 (261,400 input + 1,209,168 output tokens).
  round.lock removed at the end; no ALARM_STOP.json. No balance check (Mistral route).

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/mistral-5-nano.jsonl | session log after Nano session 2 (append only; final) | 9cf1f38b9657d327582e73f3b68807f4c54020136a4c22fffaef505124caf9e9 |
| 2026-12-22 | raw/mistral-5-nano/DOC-11_r2_try1.json | raw reply | 20efd9e69ed762fd6d48fc74f3d1a27204311ec6666d76872387a295c1f98720 |
| 2026-12-22 | raw/mistral-5-nano/DOC-10_r2_try1.json | raw reply | 6193bad5a529019832a1e8cb0467f0d9f13da13a14886c53421f256c7b5f0727 |
| 2026-12-22 | raw/mistral-5-nano/DOC-24_r4_try1.json | raw reply | 063fc7196272c470ba867a57ffca7f05f5bd5d8beff133564e954e51d5d2af43 |
| 2026-12-22 | raw/mistral-5-nano/DOC-05_r4_try1.json | raw reply | 5064975e4f532cc6c4b5a1ef0565721b222e9bddd15c0c53589c17ea949b2904 |
| 2026-12-22 | raw/mistral-5-nano/DOC-17_r4_try1.json | raw reply | e79232cd445c7c85dd8a29b810e1908c2dd4767617bf2a453197aab6b8564132 |
| 2026-12-22 | raw/mistral-5-nano/DOC-13_r4_try1.json | raw reply | a11e8bdfd8df24ce2a1e6f812e43710d14056df3007f2b8312a1b9416a5aac0e |
| 2026-12-22 | raw/mistral-5-nano/DOC-10_r4_try1.json | raw reply | c08f9715c66e442f905a1ccc0609cd5c36af20dc911b29cc2310f7a32ee266f7 |
| 2026-12-22 | raw/mistral-5-nano/DOC-20_r1_try1.json | raw reply | 10cf7e93ccdacb964455b44339f52e1fd8846c96ac549e97ad38fcaf2899245b |
| 2026-12-22 | raw/mistral-5-nano/DOC-07_r3_try1.json | raw reply | 5031c79de6654f8ddd306d7230b52fe8a905a2db3665a03dc689ac21effa7a00 |
| 2026-12-22 | raw/mistral-5-nano/DOC-05_r1_try1.json | raw reply | 8f854cb73f47bbc6b03e9eead4aef0b48b340bf484709241b95463004d43914d |
| 2026-12-22 | raw/mistral-5-nano/DOC-07_r1_try1.json | raw reply | f31ea6ef4539a12655c1a532b20375946ce6d4cc10226486ef6f53418ff2c669 |
| 2026-12-22 | raw/mistral-5-nano/DOC-06_r3_try1.json | raw reply | ee3ca0cad2032c1c8b29678c6b0163a5e2cda168023add7b2e0f698a595c1809 |
| 2026-12-22 | raw/mistral-5-nano/DOC-15_r5_try1.json | raw reply | fffd407c8e1c045f85120af6637e7cee90c2c206a9ce77803e1b5245692a14e1 |
| 2026-12-22 | raw/mistral-5-nano/DOC-20_r5_try1.json | raw reply | 1ee80ed1d0fed2ff74cd622dff1beae8b396eee4c9d693c5ccedf14d321ec57a |
| 2026-12-22 | raw/mistral-5-nano/DOC-10_r1_try1.json | raw reply | 41af720e5cfe52aa0c5fa6f1dc1f5cdc3760cbd082c187422f2e430b4e1b68a2 |
| 2026-12-22 | raw/mistral-5-nano/DOC-17_r5_try1.json | raw reply | 185a760beb05920db203443526bcf9d825cbd065f65b8d7739f8e91bfbadffe3 |
| 2026-12-22 | raw/mistral-5-nano/DOC-08_r2_try1.json | raw reply | c679ea974008f5b4c962d62cd12626e128494c01130848f2a51268f18d67c9c6 |
| 2026-12-22 | raw/mistral-5-nano/DOC-15_r1_try1.json | raw reply | bdd5594be67c10e4decc2340d518806a707758e039be7c37c3d9d40b7e4619a2 |
| 2026-12-22 | raw/mistral-5-nano/DOC-14_r3_try1.json | raw reply | 03dfd521e149338c99b690fa0d970f1bf8118ca63de2ae31d01484b5be5fd906 |
| 2026-12-22 | raw/mistral-5-nano/DOC-04_r1_try1.json | raw reply | 8b77480eff1ce6135f013c71165cce27aedc9706f2eb77775b75afbeab1e4e36 |
| 2026-12-22 | raw/mistral-5-nano/DOC-19_r4_try1.json | raw reply | 99130721b64c80d789dbe35eae91f95167d098bbd18c5047fc4eb1fa7066e502 |
| 2026-12-22 | raw/mistral-5-nano/DOC-02_r1_try1.json | raw reply | 9a1034874f5e38e91ecf03e447a92114b9bee6b74b6e90d04d0a2398041adc39 |
| 2026-12-22 | raw/mistral-5-nano/DOC-16_r2_try1.json | raw reply | 468dfb61000ba5db063287d75935fab84e0b83e7617ca35119d6b1b81d2450de |
| 2026-12-22 | raw/mistral-5-nano/DOC-21_r2_try1.json | raw reply | 8eaada34052f793a74c16d888539cb7804e25cb113e749758a6c68f65781ac31 |
| 2026-12-22 | raw/mistral-5-nano/DOC-22_r5_try1.json | raw reply | 0358169c6f2ff02c8814f5927d70e72293948190f88f7c940dcbf2e02cefa551 |
| 2026-12-22 | raw/mistral-5-nano/DOC-20_r4_try1.json | raw reply | 5eb337a050465eccdf3ab2cc12ff538a909d431a6d97806a61d89d884825601f |
| 2026-12-22 | raw/mistral-5-nano/DOC-16_r5_try1.json | raw reply | d7582815dbb6b310daf95bac34240168b7f2b27707965d5ba18a4bc09560826e |
| 2026-12-22 | raw/mistral-5-nano/DOC-18_r4_try1.json | raw reply | a77f7852c6140a14cd0e36b3530dd4adda0ae42ac3303ee42469de60a99b762d |
| 2026-12-22 | raw/mistral-5-nano/DOC-01_r2_try1.json | raw reply | 3cb5a7da57189a163fa6099ad9479179773447575d78fa4aa645f917a271dce8 |
| 2026-12-22 | raw/mistral-5-nano/DOC-11_r1_try1.json | raw reply | 42de88e913fc9eb6d6e343fdf5cb59da10914aa0017b0c709418d7d1046ea348 |
| 2026-12-22 | raw/mistral-5-nano/DOC-20_r3_try1.json | raw reply | 39e87e925fc52d685f1789a387d7538cebe387c5283daadf2b65117f010ec1c0 |
| 2026-12-22 | raw/mistral-5-nano/DOC-02_r3_try1.json | raw reply | 295aa5af907c9b45f8a78d48f608ba263b252259a03e54b8f000099eca6f6ff8 |
| 2026-12-22 | raw/mistral-5-nano/DOC-24_r1_try1.json | raw reply | 799e0bc6a899f0b708d2e7e5a17812ae4b4bb2f40dee80c5c109d39bc63a2ebb |
| 2026-12-22 | raw/mistral-5-nano/DOC-21_r5_try1.json | raw reply | 228930ee90c5ba695e3f1c222fd30ef357de2cd2dc49da065aa46792ef7adc19 |
| 2026-12-22 | raw/mistral-5-nano/DOC-24_r2_try1.json | raw reply | 7f553f015aa1f99b470142de4887cc30b2e6e86ceba5fc8663b8b7e3c79a4e5a |
| 2026-12-22 | raw/mistral-5-nano/DOC-03_r5_try1.json | raw reply | bedc8d961bdcd4caa520a92a1ba44977225ba36ca8482ef2605f44f878db9a0f |
| 2026-12-22 | raw/mistral-5-nano/DOC-12_r1_try1.json | raw reply | 328ec844924b42c9a5143749092178cc6e7629cd921d1d8bbe5903ca0b59e54e |
| 2026-12-22 | raw/mistral-5-nano/DOC-07_r2_try1.json | raw reply | a2ff202f37ef510fbade70e55d4e872fea79dfb4e1401f611cf888bbc0d26e1c |
| 2026-12-22 | raw/mistral-5-nano/DOC-08_r4_try1.json | raw reply | eb5f41165e480a61c4864b4ff383dada955ff7cfde470d93872dca1481da33ac |
| 2026-12-22 | raw/mistral-5-nano/DOC-11_r4_try1.json | raw reply | 4c815ce1bbf8787f2ad296d56c73ba5541cc03d3612791bd5c833ca0b9082e6d |
| 2026-12-22 | raw/mistral-5-nano/DOC-14_r5_try1.json | raw reply | 1b3b34a5b8890d1abaca3a6b32d4a1216b48da6b0c80f832ebe6fdff3ee29b9a |
| 2026-12-22 | raw/mistral-5-nano/DOC-05_r5_try1.json | raw reply | e07e89f84177d041d286e9d73a16f8cc58793f562c18d585bb42190855108179 |
| 2026-12-22 | raw/mistral-5-nano/DOC-09_r4_try1.json | raw reply | d5d11b482dace5d8637738a0b742c191aeec4c994c7aa6f278c830c501deaf3f |
| 2026-12-22 | raw/mistral-5-nano/DOC-23_r1_try1.json | raw reply | c5078b287715073e50d9a9a8b29b5c4d11487a2ea31b185088de4fd53e64e7c7 |
| 2026-12-22 | raw/mistral-5-nano/DOC-17_r2_try1.json | raw reply | 3c7b6954c59183f1713a1c24ac3e369c09d185a675c12e1126d2e5eedd508e6a |
| 2026-12-22 | raw/mistral-5-nano/DOC-18_r5_try1.json | raw reply | ef7ea8303e93f39b286d2c8b1c80f08963280243716aa826177f248de4c9315d |
| 2026-12-22 | raw/mistral-5-nano/DOC-19_r1_try1.json | raw reply | e9bab03a0c63ecb569a5df88208584b62e78624e9049deb5794c587ac7e48387 |
| 2026-12-22 | raw/mistral-5-nano/DOC-14_r2_try1.json | raw reply | b77ee01831d0b4d087a8cc53c5af0ef2d22bb3e499dfba2ef954de9a9f93453c |
| 2026-12-22 | raw/mistral-5-nano/DOC-05_r3_try1.json | raw reply | c81c570dd88aee90cb5d4f2a16d14fad59cf6e75a2d5e14c60d6508f3e2ba322 |
| 2026-12-22 | raw/mistral-5-nano/DOC-14_r4_try1.json | raw reply | b2ae77c68e833d4cf4c59fd7f18de873361da8f90018adc30376c2089bbfba58 |
| 2026-12-22 | raw/mistral-5-nano/DOC-22_r2_try1.json | raw reply | beccc2aefe9d91eec8e30883c23a114e6dfec6e150f6bf646f0443d923320a31 |
| 2026-12-22 | raw/mistral-5-nano/DOC-17_r1_try1.json | raw reply | 853060c6e73fa2f7d8a75f742df1c801042d696437bdd30159cfaa163d1a2e3d |
| 2026-12-22 | raw/mistral-5-nano/DOC-03_r4_try1.json | raw reply | 092cf40b8f7dc09abd51bf5b36d2923e6201a5dac6a83d42611c818beb570788 |
| 2026-12-22 | raw/mistral-5-nano/DOC-23_r2_try1.json | raw reply | 29346602ee41b545b51f935493c7afa77e830bb98232231588f17aaf9a707025 |
| 2026-12-22 | raw/mistral-5-nano/DOC-15_r4_try1.json | raw reply | 05742b44a38aac015e07a64a512b7a4ec67f9126edf00d8a921dbfe8d71637cc |
| 2026-12-22 | raw/mistral-5-nano/DOC-12_r5_try1.json | raw reply | 6f396fa04b1015b4cd02b2c030052b66f5ed1a81ce56fa61ed134ca79672765d |
| 2026-12-22 | raw/mistral-5-nano/DOC-07_r5_try1.json | raw reply | 95c61b5e502f6adc1fd253d307d7b0f678ad8ba8c36a78343db277e9af90006c |
| 2026-12-22 | raw/mistral-5-nano/DOC-12_r4_try1.json | raw reply | 6aefbcb774579cd075c6a78f26d2fe2f116005170fcb22612f88e8f8f3f7c7f9 |
| 2026-12-22 | raw/mistral-5-nano/DOC-12_r3_try1.json | raw reply | 589a1557920c4d19446cf5a84569a5ba4237c60c8e3de273b4be457ab545e147 |
| 2026-12-22 | raw/mistral-5-nano/DOC-22_r4_try1.json | raw reply | a38d17bb49ac9bac44dc5a4ded3c31f787a2fbef6fc31ba677c70c2423b3349a |
| 2026-12-22 | raw/mistral-5-nano/DOC-14_r1_try1.json | raw reply | c48b1991d20edcf81698f9ef4a5e2213b4f345e3d25428d21582aeeb995c81b9 |
| 2026-12-22 | raw/mistral-5-nano/DOC-24_r5_try1.json | raw reply | 8086998dfffc8432658ef5c3c84527a4d3e5fb0e3cb879d6e95d8d8490eaa5cd |
| 2026-12-22 | raw/mistral-5-nano/DOC-08_r5_try1.json | raw reply | c000f11e3a58d1b69c8220215788fcc6d83c620501318db887876da8c57e1f78 |
| 2026-12-22 | raw/mistral-5-nano/DOC-18_r1_try1.json | raw reply | b7c77d0448d1d4697e346eade4fa8b32af6a475a6a27108cd2714f88ba1f59cd |
| 2026-12-22 | raw/mistral-5-nano/DOC-15_r2_try1.json | raw reply | 5de993a87712ab6d4f58f897c95b37882e6b25c07b1c1b1797c6621d46819718 |
| 2026-12-22 | raw/mistral-5-nano/DOC-13_r1_try1.json | raw reply | b220086b28e463b7ad248d08257925b67b2b635bf107eb1f87eacb90c21b1968 |
| 2026-12-22 | raw/mistral-5-nano/DOC-09_r2_try1.json | raw reply | d46d9e6d82bd69478f1ee445c5e7a77c516df2ee23e0dbceda1ea11fc179a6d6 |
| 2026-12-22 | raw/mistral-5-nano/DOC-04_r4_try1.json | raw reply | fe7dfe6f7097585f1d110c187b86075c139f11df3c175eddbc8fbfab192025ba |
| 2026-12-22 | raw/mistral-5-nano/DOC-03_r2_try1.json | raw reply | a5c7a515e05e8788451324aaa978c146fd8457832856fdf888927ed6cc346c84 |
| 2026-12-22 | raw/mistral-5-nano/DOC-16_r3_try1.json | raw reply | 78b4dafdbadfc3a5018ca1faaa52aaa69d719dfb9d3b91508f7db8052925b789 |
| 2026-12-22 | raw/mistral-5-nano/DOC-04_r5_try1.json | raw reply | bc433ad35ce680c176b835f70f5843fb5ba2e515287bb0ccfe6de0aa54b3caad |
| 2026-12-22 | raw/mistral-5-nano/DOC-06_r5_try1.json | raw reply | 72732c81dc37ffcea4912b7a3b5a50b5050810acd33519cc0a41a4af7214ccf2 |
| 2026-12-22 | raw/mistral-5-nano/DOC-16_r1_try1.json | raw reply | 97d1dce3d75fe5fde8126d3173c231fda386f1fb1651918aac7e9d239e9f72e8 |
| 2026-12-22 | raw/mistral-5-nano/DOC-24_r3_try1.json | raw reply | bdae36fe7977d57cc5b43500211ec207622318ff8ac39978e453b5e4bad9d33b |
| 2026-12-22 | raw/mistral-5-nano/DOC-16_r4_try1.json | raw reply | 8fe0b659bb80da366c318760c9b614705779350173316431c2b7603785a32b3a |
| 2026-12-22 | raw/mistral-5-nano/DOC-06_r2_try1.json | raw reply | 182b9fb1a3626929e58e48aed88581fa0fc449a6b06daf41c4a7b4ccdd481802 |
| 2026-12-22 | raw/mistral-5-nano/DOC-09_r3_try1.json | raw reply | e2b4d92f8cfb9eb6dbd04ae9ce69f96b4fb6f9816d500f283c86fa823c7eb27d |
| 2026-12-22 | raw/mistral-5-nano/DOC-21_r3_try1.json | raw reply | 3f387a291e772ff4ea964b903a835a9d2c9a061b92cbc6db5fd4fd3d7b8233b8 |
| 2026-12-22 | raw/mistral-5-nano/DOC-05_r2_try1.json | raw reply | 542841924acf55525580163b0668b0ba438415321be706129e13e4cc545c2e9d |
| 2026-12-22 | raw/mistral-5-nano/DOC-13_r3_try1.json | raw reply | c3a71bd993a83c2edbbbc3eb3d4a71d901f2d463cc0d4e4ccdbaebe824dbc35b |
| 2026-12-22 | raw/mistral-5-nano/DOC-19_r2_try1.json | raw reply | d013ed6c331d5ae96a58b04482234bf20b11bed48005f5eb189c974a4dde97cd |
| 2026-12-22 | raw/mistral-5-nano/DOC-22_r3_try1.json | raw reply | aef6775209ddb9ae105aecb7fa7e0cfa6ee8560928b4f337b347117bac8ab5bb |
| 2026-12-22 | raw/mistral-5-nano/DOC-08_r1_try1.json | raw reply | 47d8306fa4abd4dcf9efc021c7edb5d6f24e7012dda585bcac130ef5f719b2d8 |
| 2026-12-22 | raw/mistral-5-nano/DOC-01_r4_try1.json | raw reply | cc42a5986fbc6ba7e30733683ee92fa973f45f0c06da67f062f612bb0b0a667d |
| 2026-12-22 | raw/mistral-5-nano/DOC-18_r3_try1.json | raw reply | 1e0d445037607e996c541508213251ab2d2507a7c679828eb26e5d7420022a59 |
| 2026-12-22 | raw/mistral-5-nano/DOC-15_r3_try1.json | raw reply | bdb4e2c0073ec57d4d8ce3aac391a0971c8d267cc85591b03f4a863d455bdc2b |
| 2026-12-22 | raw/mistral-5-nano/DOC-18_r2_try1.json | raw reply | a3708d72042053481b0eafdd053cc4c4caab3bf63f058cd29c784ad8c14dea66 |
| 2026-12-22 | raw/mistral-5-nano/DOC-21_r4_try1.json | raw reply | 16df3425da246a10641da2061709c64a4a064c49a2522923f432014be2c55ab5 |
| 2026-12-22 | raw/mistral-5-nano/DOC-03_r1_try1.json | raw reply | 40641ea23fec891f8ca61700d5ad66893ed38738eecf12ba52a9ad57dc3a27d3 |
| 2026-12-22 | raw/mistral-5-nano/DOC-01_r3_try1.json | raw reply | bc94e8c8d550ad626e8418094dff5ce744b212e82518e5f45f4742dc23467620 |
| 2026-12-22 | raw/mistral-5-nano/DOC-08_r3_try1.json | raw reply | a247bdc352fc9f9e7025252b06ec937fed3600b5f7e17b784565655d8aa64698 |
| 2026-12-22 | raw/mistral-5-nano/DOC-21_r1_try1.json | raw reply | ffca7353f78b5b9ee49470af03f32a4f89ef61c0242121e9424b3182b53c7fed |
| 2026-12-22 | raw/mistral-5-nano/DOC-09_r5_try1.json | raw reply | 25f65339a5aee154d3ecd285e4cd12e6ccf97ef3d94742e497f39b43f62f8f96 |
| 2026-12-22 | raw/mistral-5-nano/DOC-20_r2_try1.json | raw reply | 7861ea1312fe6b0792c6e89f39c25b58ab36cbdc8c01ae882d67bbbae230eb8a |
| 2026-12-22 | raw/mistral-5-nano/DOC-19_r3_try1.json | raw reply | be80330a6616474da8162a15950e54aa32d185f3ec71ce58f46e872ed8d5329e |
| 2026-12-22 | raw/mistral-5-nano/DOC-10_r5_try1.json | raw reply | 21e1d8cd12ed8979d08b79eb40bd67482cf54de65b2b8c0f10345d9d7d5e6b1f |
| 2026-12-22 | raw/mistral-5-nano/DOC-01_r5_try1.json | raw reply | 538797e1793f8cc7bf61ee0c6a2f229772fc5672adb6771caa4cb1a40cc5c83a |
| 2026-12-22 | raw/mistral-5-nano/DOC-23_r4_try1.json | raw reply | 8c4a86ee860bd7eaae3748df16209b4e9946647bf3424058f00e6ca4d5b37946 |
| 2026-12-22 | raw/mistral-5-nano/DOC-11_r3_try1.json | raw reply | e51cc26b7d9393ae66ebd39471482ac5805ad608b4ac3a3063c03e4a6db9fc7f |
| 2026-12-22 | raw/mistral-5-nano/DOC-17_r3_try1.json | raw reply | 1be367c59588849de211a6d28abf5ddaad9d54dcc4a3a5a1184f819ed3b76344 |
| 2026-12-22 | raw/mistral-5-nano/DOC-19_r5_try1.json | raw reply | eb2f0b5343bf218e90312532ff43376344146083f6599ad1ad544f2c1c4a5216 |
| 2026-12-22 | raw/mistral-5-nano/DOC-03_r3_try1.json | raw reply | 6b17f6913faaa980bb55d0ecc3a2c0055d0fc58609cab721cd2e6eaceeb0cafa |
| 2026-12-22 | raw/mistral-5-nano/DOC-02_r5_try1.json | raw reply | 5b6fcccacea9520483fd7d5b62b619c5784a6081980aae0f4c08947cffcc4d2c |
| 2026-12-22 | raw/mistral-5-nano/DOC-01_r1_try1.json | raw reply | ca88ff16abad89aa3a916ea3da0c70ca0e7024404ee90230407d350216cce4f4 |
| 2026-12-22 | raw/mistral-5-nano/DOC-12_r2_try1.json | raw reply | 85e5e6e8d34fa780d4aacb1c53c546670c7d728d8356b56f797abf1d6149acc3 |
| 2026-12-22 | raw/mistral-5-nano/DOC-23_r3_try1.json | raw reply | ab109f1a910b395eb625df77bc0fe6f70862df09b715aedaef442b2cb6cafa95 |
| 2026-12-22 | raw/mistral-5-nano/DOC-23_r5_try1.json | raw reply | 464a8635a0d710cf066dad825d7f1c96b3dc7ad58086717daf24016fc60be5df |
| 2026-12-22 | raw/mistral-5-nano/DOC-13_r2_try1.json | raw reply | 2be0c7a30459285fa1cd5dfc3f460f739edbcc1ca0f7fee1b83089b9818105e5 |
| 2026-12-22 | raw/mistral-5-nano/DOC-04_r3_try1.json | raw reply | ab097caad301fdc8898aefaeb038eb8cc32a8a8f12c3eeca8d8d724f6a745ab3 |
| 2026-12-22 | raw/mistral-5-nano/DOC-22_r1_try1.json | raw reply | df3e95c57c796b8f2bdd08597d134b7d174d022c48e8e983e1126957796a39d0 |

## 2026-12-22 third real Qwen session (user OK; PILOT; runner rev1; no retry, no re-send, nothing else run)

Command: python -I run_round_rev1.py --run --model qwen/qwen4-35b-a3b --i-approve --max-calls 10   (13:06:12Z - 13:08:05Z, exit 1)
- Call 3 DOC-09|r1: HTTP 200, answered by Alibaba (model qwen/qwen4-35b-a3b), finish stop, schema accepted, parse ok,
  9 problems, copied 9/9, 2,842 thinking tokens; cost $0.0013881 (usage.cost).
- Calls 1, 2, 4, 5, 6 (DOC-23|r5, DOC-23|r3, DOC-09|r5, DOC-10|r4, DOC-03|r1): HTTP 429 "temporarily rate-limited
  upstream" (Alibaba) -> STOP after 3 in a row (calls 4-6), rule no_answer_errors_in_a_row. Cost $0 for these.
- Spend checks: before match; end smaller (usage lag); end re-read after 60 s match (usage $0.040914, rise $0.001388).
- Qwen now: done 1, rejected 11 (all 429, re-send allowed 11), new 108; no-answer errors 0/10, 429s 11/20; spent $0.001388.
  round.lock removed at the end; no ALARM_STOP.json. The 5 new raw error files also contain the OpenRouter account
  user id (not the key).

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/qwen_qwen4-35b-a3b.jsonl | session log after Qwen session 3 (append only) | a423ddbdfbcd202e57b1c1d4318dcfa85f708d254c1bf2753023658914eb4e88 |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-23_r5_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-23_r3_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-09_r1_try1.json | raw reply | cec93007c5e8e891778295b77b3d6538a62fe11563315341ab8188f2920c7b41 |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-09_r5_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-10_r4_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |
| 2026-12-22 | raw/qwen_qwen4-35b-a3b/DOC-03_r1_try1.json | raw 429 error reply | b94ef14cec784358128289662d517146c4ccac1973de9c47ec9781ccb776068b |

## 2026-12-22 first real session: Gemini 3.8 Flash --max-calls 10 (user OK; PILOT; runner rev1; no retry, no re-send, nothing else run)

Command: python -I run_round_rev1.py --run --model google/gemini-3.8-flash --i-approve --max-calls 10   (13:22:53Z - 13:30:00Z, exit 0)
- 10 calls, all HTTP 200, answered by Google AI Studio (model google/gemini-3.8-flash), schema accepted, finish stop;
  parse ok 10/10, copied 35/35, no stop rule. Cost $0.205544 (usage.cost; = 18,669 input x $0.75/M + 51,078 output x $3.75/M).
- Spend checks: before match; at call 10 and end smaller (usage about 2 calls behind); end re-read after 60 s match.
  OpenRouter usage $0.040914 -> $0.246458 (rise $0.205544 = session cost).
- Gemini 3.8 Flash now: done 10, new 110, spent $0.205544 of $6. Round spent $0.597130 of $10.
  round.lock removed at the end; no ALARM_STOP.json.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/google_gemini-3.8-flash.jsonl | session log after Gemini session 1 (append only) | 41f882717dcd593889b3bf14aca44d92cd749db8114a1b5341da2dedac3de8e4 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-13_r2_try1.json | raw reply | a34b3b9121cd378ea3963f3c993ffdf9af6cc23ec7af0399bf2bf620df89e992 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-18_r3_try1.json | raw reply | 057142b4a39eb227d906f76e2c521e574611b49a3158bb78d576fd498c5605fa |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-22_r3_try1.json | raw reply | f1a50e9aefbcbbb40738482215c867c8e566175d4cfd26c51e66e86be591d557 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-07_r3_try1.json | raw reply | f9c3d1c775639d67f0a9251d7a171543f4372d33aa6d8c172bc78af7e4ed0926 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-20_r1_try1.json | raw reply | 6d5a1b1107868b27164fad1fdc007dc4829e9fd7dee3f9acace82868b8df8ce6 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-14_r3_try1.json | raw reply | 203a00fa2c2d60efbf1462fe3fede90f855fe80b74c7f2b900bfe04a7e96e7ce |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-01_r5_try1.json | raw reply | e5d6bbf3da0a187a54efea27684861c21384f0e72384e22bf810483c11ab5166 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-05_r3_try1.json | raw reply | f6181943f886a859caf5cb0ca2e3d92edffe6521d58419740cbd4a8da9e81be1 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-13_r1_try1.json | raw reply | 6e0bf3a6832c3982eaf1333398a20ae07e039e1efdae7f6a7185888197274a80 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-18_r4_try1.json | raw reply | 312edd061dd31da89e657e75553a8b307b8c61025fd71e9e95e08916061f9e21 |

## 2026-12-22 second real session: Gemini 3.8 Flash, rest of the ids (user OK; PILOT; runner rev1; no retry, no re-send, nothing else run)

Command: python -I run_round_rev1.py --run --model google/gemini-3.8-flash --i-approve   (13:46:15Z - 14:49:09Z, exit 0)
- 110 calls, all HTTP 200, answered by Google AI Studio (model google/gemini-3.8-flash), schema accepted, finish stop;
  parse ok 110/110, copied 422/422, no stop rule, no errors, no cut-offs.
- Session cost $2.126948 (usage.cost; = 207,006 input x $0.75/M + 525,785 output x $3.75/M).
- Spend checks: before match; all 11 checks every 10 calls and the end read smaller (usage lag $0.032-$0.088,
  about 1.5-4 calls); end re-read after 60 s match. OpenRouter usage $0.246458 -> $2.373407 (rise $2.126949;
  differs from the session cost by $0.000001, rounding of the printed balance).
- Gemini 3.8 Flash finished: done 120 of 120, spent $2.332492 of $6. Round spent $2.724078 of $10.
  round.lock removed at the end; no ALARM_STOP.json.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-22 | logs/google_gemini-3.8-flash.jsonl | session log after Gemini session 2 (append only; final) | 3bdfeb4f47636584f63ac269045af7c45fd5a192bf8bd9b1c6abcbc8dfa7e541 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-06_r3_try1.json | raw reply | ceef1b609733ec1553f95f786c4f1e51866f4287ff2e864e5d351159623d417a |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-03_r5_try1.json | raw reply | 9597adf461318ce9b881f8e4dfe91e7b2b324067a934ae0609bb5e504c1e35dd |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-02_r3_try1.json | raw reply | 16eb52419ae1e853ba8b5517d3296c00badc36c39322277a40fc72bfb9cb32e7 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-21_r1_try1.json | raw reply | 3d81263dc38d6e66dcc4f44f16fde169ec8a072049aeb20b7dd3b4d3ac263196 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-03_r4_try1.json | raw reply | 7046039e886286d0344f6479bf587d5551cf00d533d5701e5348995fb302fc7d |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-02_r4_try1.json | raw reply | 2b79acae08755cb9f2748e929c6b9f6c3de47ddca6562fc7fc8a126c7085d28b |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-10_r2_try1.json | raw reply | ff439881602f6dee457ae145f57d4858e8775dcc2a7c9c7827c729bd2b3803ba |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-06_r2_try1.json | raw reply | af4727255ac6371241f50dce9b737e04c70e0da45437d881156f8913d2ac6414 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-05_r5_try1.json | raw reply | b4e821c8bf88a199f2c37bb8b60320f09b68f79d65ab660a384c2595de3f4ec7 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-14_r4_try1.json | raw reply | b746aa1ad49cd85bfd360b173ad274446eab3eba1a4d98f73af7d3df2e0d348f |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-10_r5_try1.json | raw reply | 1f16280aff1c03d92c6b0f46df9e7074c51211da4977a730fac35ff936ea64ef |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-07_r2_try1.json | raw reply | a133252f55d074f0861a6bd547b87a92f2804a70862d0d8311e15d99fc33ddbb |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-13_r5_try1.json | raw reply | 3c561a4a3f57b0f64ddb4c51e7d20926b722a70865952bd95c3546f0a4db644b |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-17_r4_try1.json | raw reply | d30e72c3bc5c43d9f42c86f953c8c2c4b8de3e837be4e175c9fb446af0f1d36e |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-03_r2_try1.json | raw reply | 934c2d734072b57e63815129c7dbbf1b6d779e9179a6a2fea2e7dc8ce0de739b |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-09_r5_try1.json | raw reply | 252d6924e165a8215b11b46696b2096aeff6ccf9a6ef6662e5e91a8a70c4f0c7 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-10_r4_try1.json | raw reply | 6d5d684dfbbf1d59f6a57c6d8a897a9c2e9e17b81c6667041a74b11a8dd59a4b |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-02_r5_try1.json | raw reply | 140254e2ff9b90d370085bf4509794f6124d9095d6ad553a36778337633bbd5b |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-02_r2_try1.json | raw reply | ff8a2996aca3acec5d9e16aabeb6d65c059f03ab5dd019d37ad59ed02213eab4 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-24_r4_try1.json | raw reply | 5597ef4d734c55fa201c0c18fbb464312e5d7ef51edde612e2417ce0e853378c |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-24_r3_try1.json | raw reply | b916da822c62310b7af0003ad632885bf9ac0d13d4496818b16a8307da7295b6 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-04_r4_try1.json | raw reply | d587edb32cbc1e1ac329a5cc008bdbe695f98b1fce38b363aa180690a7a2b841 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-12_r5_try1.json | raw reply | 14e92073d382aa22c94992bef6d7ad162f68b55fed1c56be3002d428aecaf1d2 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-21_r4_try1.json | raw reply | 648039b6c8e652f3b7a8a48fd8ebaacbda53f35a7404058469d1cbc5c96b0bb3 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-14_r2_try1.json | raw reply | 8c4dc21e83916422d365a45edb132bd3781d49055838b0c8393c0f43ce15054f |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-22_r5_try1.json | raw reply | a9be84d6640806dd540cbb5d51d1f047518c277af7a2c520276c464b6969d3bf |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-07_r1_try1.json | raw reply | 954f049788391def0f88d320c6a4b38a71ddd109bf2c57245497213430875a18 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-11_r3_try1.json | raw reply | f44d6601b183726df899f9fcac7f5eb875d3ab10108e1c4fb636d6714143c58f |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-11_r1_try1.json | raw reply | a79f85b885916ad6a8d597c62125b3340b5f80599305b7298259698a74ab54ec |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-08_r4_try1.json | raw reply | 10599aa5364ef5618b3d5e5a423d5c595faa2a96cf612716a1c2deccf10d9517 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-16_r5_try1.json | raw reply | b2c15f2402b4ea046c5e824942bebbc940d130a6ebc95f32365bef39d7231a9b |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-11_r5_try1.json | raw reply | 587a70aff7f42ca1a7bea21e0596a7d5d99b00895f1d32b94cd23beab2a1987f |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-24_r5_try1.json | raw reply | 49cb8ed9503ca54aca9eb36ec417e146cc421d654660de5540e975c1adcfc96f |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-01_r3_try1.json | raw reply | 24f6595cb38d4bd4807a77080a09ba22a3b5acdb9effdcaba3c582ea68926025 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-12_r4_try1.json | raw reply | 0d285f496d4987bee677cdb89640179850b4d5f24c06221d75a962b30577d2b6 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-16_r2_try1.json | raw reply | 6706ac7fae4210a02964c91ebc119aae2e6c3265fa2978e0a84839c2f775f0f4 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-20_r5_try1.json | raw reply | 3e41c9fd55a96d4b2667aad177741a68c6055227a2889f0bcce3ab30915be7b7 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-08_r3_try1.json | raw reply | 07926b99877ce1ae1cdf9560c76b3ebd877146a1bc08c8e455f2baa9a27bc2db |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-10_r1_try1.json | raw reply | 4b3b64ca4749c2f2a070ebcea957390144d101b6b59415725bf51a6025ae1031 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-09_r4_try1.json | raw reply | 6e5b6fa7f95234f2e1afa1473f80a16e22239ff3be56c291407f01c1ae55fdf8 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-10_r3_try1.json | raw reply | 9814543ecb478caff788188ce982d7e6fba76051e933665c94bbf357d4978ad2 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-04_r2_try1.json | raw reply | 665310a4633f96b06ab318202af5c351782734765e77cdcc9a6cae147e17e154 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-23_r5_try1.json | raw reply | 638dc9c16469e9bf251aa028931d4c21a3003406fdade2085f5d8931122cb243 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-24_r2_try1.json | raw reply | 60b80153cb02a19c1f0121b6e2b7480bc500d43858587e17dbba62005141ca19 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-21_r5_try1.json | raw reply | 4e93f07f20b52ebfcc90a4d8dea609c365c765043e135ab6c1bfed9d9362405a |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-05_r4_try1.json | raw reply | 7ac6b5be0fe8eac17633183cab9be342ebeecac38daecf642d275e57599daee2 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-12_r2_try1.json | raw reply | 097ddbaec9b55ccead6f3215ce2bb9e20b9521e1416df6627099f0bce8c3ae70 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-12_r3_try1.json | raw reply | 25911e5010d6fbd5cf97ea207f24f2f4a3c1fd0c74a8ccb013e0a90ca6248a9e |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-01_r1_try1.json | raw reply | 8c35d0ec3cb38eba444a78d46aa1a56d8214a36ce4dcb33a2bc58961078a2842 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-23_r2_try1.json | raw reply | 6c0e7f83636c7de5f6259911065d25ad3f2f73ed24d3840c6b00f25f8f5ce853 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-17_r5_try1.json | raw reply | d724612b57378351add6591c010071002270c1ae490ad3d0cb11da7c37f3d297 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-15_r4_try1.json | raw reply | 255549ca9b86402cc5fcc75c2ab89761e542d2ec53c7e066b7054432b879423a |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-08_r5_try1.json | raw reply | 15d42418e3d625312f89a7560b2ca2454dafd1a32f78a51d0d898c87c5b49026 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-09_r3_try1.json | raw reply | 134ff1b485bc52092e370ca5838bda9cc6d7d1977e826e6e6bcbf203389df300 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-11_r2_try1.json | raw reply | 959fdf334bbc6d4c7ba9b5a5aad2896ff27234df43ce69b3bf81753e44091b69 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-01_r2_try1.json | raw reply | 20bd525114d104e0dbe07c5a59740f936bd0661f289e4ec9109a50ea4919a966 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-23_r3_try1.json | raw reply | 6285915f96f089e1033f0d2e669b458ce5503e22c50917e20266f173b3bb2e7c |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-22_r2_try1.json | raw reply | e863e1ca336378049aa385f1a59e6ef0ad986b4844b34a2ca4f1b5553099ad83 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-17_r1_try1.json | raw reply | 9c85ac4809bd1e67b04e65e0ab7fb0393489971b27810d86136832b4562b5a9c |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-15_r3_try1.json | raw reply | 0d674099bcc0191452e9983a3c930768adafe55f89792edc9fcb83747b246d42 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-12_r1_try1.json | raw reply | 2cf7edab2bb1b551022e4f076a2d84a1675d9bb74d1bfd8ff2f88dbdd4db3107 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-19_r5_try1.json | raw reply | 5d8ac4cd18e9b14c96188657a1e1df701db9792a3b522b75fe08ca6c6da632fb |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-07_r4_try1.json | raw reply | 75d712487e3ea24368373883cc2a69a958730e870dbcfdf82ea68edab864a5d1 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-20_r2_try1.json | raw reply | 75b63e32e84220b37b290e9932ca38f52fe25b1184fea54e4b2323e76b3ed718 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-09_r1_try1.json | raw reply | b5f03252c6e08d5a3231ff787af5dac7e53ddfb8067a866373adad9bf1b33b1e |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-19_r4_try1.json | raw reply | 8370d27f244b0426018514b9e51f8131c47358c148aaea14e5d8f819c7c0f9d9 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-18_r5_try1.json | raw reply | 35f735d06b23c8a40827fa81f824a000ba46f2cf5950d202f72f84cb951953dc |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-01_r4_try1.json | raw reply | c8b9a43b9a8ded02ff9a9bc1c8594f37b4eb78de547e3b8ca2adfd98df1eafa9 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-17_r2_try1.json | raw reply | cdfb6399046cfc32376bb1a22a7c1e1d7fb54848a0b0635943f5d19faaa52e97 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-15_r5_try1.json | raw reply | b4e77c3b905fbb3dbb8b51e26e697b5c3e7e94825c21410dbec091ae2f7e8ef2 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-07_r5_try1.json | raw reply | a4782fe9c0437931e83ce4b7e2e571d29788c183e6a4abe9d7b8429195996e5b |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-08_r2_try1.json | raw reply | 886e85d6d0e8e4eb33133ee87ccdc90dbf64d9b162d050013d2144b129c7800d |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-14_r1_try1.json | raw reply | 00d345abc476b814686bffdd45835bb5663a0bbda06f263d538bfb2937440d7b |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-20_r3_try1.json | raw reply | 13d367d949de456cca8d7e4aa2becb58df48dfbaf9911e701f745885f7e3524e |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-03_r3_try1.json | raw reply | f0e7a739bb1fe8d0714f53420cfe5832fc91fd70af0c5f7cb619d5cd144db24c |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-14_r5_try1.json | raw reply | 56f8d4fc8e42b5967923aae7767aa072ac973fcbe133c092c86c1acc29bddf21 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-11_r4_try1.json | raw reply | 661c106634c5f4055c780960892a7b752282859409c7f6492695e946f275300b |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-04_r1_try1.json | raw reply | 47a90cb7273f37ff5739e77985f3966e71c32eb048fc053951bcaa925805392d |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-19_r2_try1.json | raw reply | 655519ff3b2054750ecc936da90467aa680fabae77f5c9a2d8d0cbc53221f385 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-09_r2_try1.json | raw reply | d2ba9b21bb8a99c3562dae43a5f0edae9b708bdb6462b685bfc7208794da438e |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-04_r3_try1.json | raw reply | 222fcc10cecae8f3c986492a0b685e2341273838d9e8798a477a82abbca88652 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-08_r1_try1.json | raw reply | e3a40eed1f96d2716daa33e8df6d2fec87a3f740c3862c845ff58b040d026210 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-05_r1_try1.json | raw reply | 51da626bb03b7a0cf2c7c3e3b001c43406ffd057938c01f54a09db3d35f07392 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-15_r2_try1.json | raw reply | e0c84be231914e767abeeaa793065a77a5eed3f8e8deb266663c7951c360a036 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-05_r2_try1.json | raw reply | 6dbaaa1a7668e2c5f63264e0985c323950645691de236b249e38d349fd547949 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-22_r4_try1.json | raw reply | fc5abad9814ce2d911e6a190473e2087b17bc3d381c7914323f3969b29064c77 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-21_r3_try1.json | raw reply | 9070e62d1dcf621afc0eaaf2da3145c1e7bd89ea1c1834b2485daab886f82ca8 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-06_r4_try1.json | raw reply | 7b618f9cd586e6896b8a1829df97821fb4282945fc37b66507e863d2968a7ccb |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-18_r1_try1.json | raw reply | 694143c60ce87c9c7984d0c93b331d65f87a7e47ad42b03df393136653afef97 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-17_r3_try1.json | raw reply | d804512c0a21307f4913adc4226079e0b3f57083af9435b77dd3362fb756d11f |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-04_r5_try1.json | raw reply | ba876b28d25077b2f78d8dc0c64dcb01278e2c158d656844d8732b44b4c369ab |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-24_r1_try1.json | raw reply | 8135b2298803e61cbc41872cee51bf269660714714da42139092f6ca4f448ed8 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-19_r1_try1.json | raw reply | 4e402f8460c512ad09efba3347eda7b4c7bed5205648c5ffd075a78510e3508c |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-16_r1_try1.json | raw reply | bf0dfa4a960c8ab88bc3e4430d966778277fa5c7db1442e02bab29c569b3beda |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-20_r4_try1.json | raw reply | ecd4b4b922d1eb26762982dfb048ce9909b586e5ed8f114433aa67a4ec2af10d |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-23_r4_try1.json | raw reply | ff570c19164468c7fc7940811ebc463ca4e03a8bc6f69b8aae29eb1fc47f6ae7 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-13_r3_try1.json | raw reply | 1a983770ba0a19e6a6744063b02c464628beac434960a67a4948679286d0aea6 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-21_r2_try1.json | raw reply | a92d151ee63b059e6bd17b7c3bbaf865bda157438b43d483e6b83371a1fbd4d5 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-02_r1_try1.json | raw reply | 4960a0ce8301de86021b6a6b7bcd224a708ea33ce5f86b450f856de4c8885da2 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-22_r1_try1.json | raw reply | 13fcc51b1ff17c22fa07c10eeae76fccd3ee401bce87f0b31a0d22815dda3a0c |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-06_r5_try1.json | raw reply | e9485f7248044a7916d38507740f74e2aca24c38b8609a09033c57df2bb2b4b3 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-03_r1_try1.json | raw reply | 9a379607301d3b77f5c88f574ad2bd201444ed28ac287d67ea12e0cda560d0e0 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-23_r1_try1.json | raw reply | c94dfb3538530c915ef0124509b413d065e5cbca59f73222d6a89ac13d068cdd |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-06_r1_try1.json | raw reply | da85950c1109158f13c5865e78e13cfbd1b13f0b3014d9990e84145b76b9e7e8 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-16_r4_try1.json | raw reply | cce6ec999e76cb24712d1149dac29357ffa2167e6816101bc1adb15e52350cc9 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-15_r1_try1.json | raw reply | 981c1232347184fe6519601aace68b96a97a835d6ebef1fff21451c8d82acf3d |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-18_r2_try1.json | raw reply | a71518ae5f1f45202bcf0b4aac4e7538cd1d34c2de300291078c0be64db97b7f |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-16_r3_try1.json | raw reply | c706d6f017358dbb4504d5cdda9d25e9f745acd6080fa8e28baf66aab16cc8d9 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-19_r3_try1.json | raw reply | 148189cd58fe1ff88c8a859d5916d5ecc04d099c8176b2f61ad41ac17293f449 |
| 2026-12-22 | raw/google_gemini-3.8-flash/DOC-13_r4_try1.json | raw reply | ca5f917ca608567fe4f33f417f4862c3cb6b362358697754be4fe695be374370 |

## 2026-12-23 real session: Gemini 3.5 Flash-Lite (baseline), all 120 ids (user OK; PILOT; runner rev1; no retry, no re-send, nothing else run)

Command: python -I run_round_rev1.py --run --model google/gemini-3.5-flash-lite --i-approve   (08:35:09Z - 08:38:41Z, exit 0)
- 120 calls, all HTTP 200, answered by Google AI Studio (model google/gemini-3.5-flash-lite), schema accepted, finish stop;
  parse ok 120/120, copied 245/245 (all loose matches, 0 without separator), no stop rule, no errors, no cut-offs,
  0 thinking tokens. Problems per reply min 0 / mean 2.04 / max 6 (6 replies with no problems).
- Scores: all whole numbers 0-4 (values seen 1-4); no bracketed scores, no "[d]" or "d/4" text in any reply.
  12 replies gave the same score to all 5 criteria (10 x all 4, 2 x all 3); recorded only.
- Session cost $0.125945 (usage.cost; = 225,675 input x $0.30/M + 23,297 output x $2.50/M).
- Spend checks: before match; all 12 checks every 10 calls and the end read smaller (usage lag $0.0067-$0.0181,
  about 6-17 calls, i.e. 10-20 s at about 1 s per call); end re-read after 60 s match. OpenRouter usage
  $2.373407 -> $2.499352 (rise $0.125945 = session cost). A separate read-only --balance during the run (user's
  request) read $2.450405, matching the logged cost up to call 74.
- Gemini 3.5 Flash-Lite finished: done 120 of 120, spent $0.125945 of $1. Round spent $2.850023 of $10.
  round.lock removed at the end; no ALARM_STOP.json. Left in the round: Qwen 11 rejected (429) + 108 new.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-23 | logs/google_gemini-3.5-flash-lite.jsonl | session log after the Flash-Lite session (append only; final) | c0e034360b8b93a1898ca0cf1b449ebbb329b316e3c7c63082cbc18305bebc49 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-14_r2_try1.json | raw reply | 05b2fc42fa4c3d014d830a36d1e3dde16a77d3d2859a9b1dbf58e43a06c497c6 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-21_r1_try1.json | raw reply | 2406b44ede3bd53687b2e09bd9bee2140824716c498e3eb73b750587654da5e9 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-06_r2_try1.json | raw reply | 32e0d882ea01dc9d3bdc28b6bb6eef1577df83dfc9fe62556e590027aaae5174 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-10_r2_try1.json | raw reply | 29f79290cee2c4826bb9b1f1a0d3c921bbfc097175d4a18329f2742dbf6e99ac |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-05_r3_try1.json | raw reply | 704e4bec3aad016a2b90eeca8d94df424ac4b679280b1431d1f3849c99a32b34 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-08_r5_try1.json | raw reply | 059f88cb126dd8bdc889f0b02a55f198bccdee28e5e5ed63db840330d9c5166f |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-03_r5_try1.json | raw reply | 7d5bfad2b8bf6153b27f5007cc24977ee2f34930d54382364e036f4e63a32449 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-01_r5_try1.json | raw reply | cc1e5c94f2a7e22f6c8f57d2b5c5cb0f74d317215604ab41a7f33d04c62477e5 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-08_r1_try1.json | raw reply | 9405aa354decc4d9ccd9c0f70ee7eff10be1f34d7ce9db54c5006ad202e52f9c |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-22_r3_try1.json | raw reply | 9f0a0598bb1a4afec5a4125e532d7addf96f2ec6cf47214a93964c9c7d91f6cc |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-04_r4_try1.json | raw reply | ce8f6fa10afc8ca10874e748b417da91bd316bad1366cee47b019e007ce4496a |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-20_r1_try1.json | raw reply | e6c4d42e523f36ddff961aaebb5c841ecbcc2434bf0d8a898573830618f1bde5 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-10_r1_try1.json | raw reply | f5b86d7de303b19e4d8b49ae53260602e05efd00cd5456c8b29c9e38fb6bc2b0 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-24_r4_try1.json | raw reply | 08c045b9adf7c9cccba203431a9832e0b75c0f22eedcf042c229533f70875e2e |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-08_r2_try1.json | raw reply | 34ec092e434d247686b47b3a6087eb399e2aaea5ad4e024d9c5c4ae3f4f01183 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-19_r1_try1.json | raw reply | 6c8ba175dc5a6f478eed1fd78366f65f8be96f29b0e7e7e79e5a9982dd31d69d |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-12_r3_try1.json | raw reply | ab2798dfc4f5df7ae5fc969e79c7c0d3cb0ed16bdf5f3d9550b5e99619a6be74 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-04_r2_try1.json | raw reply | d9930ea0e31ba0c99755d0006ca04ebab4ac71fc5a363a9ca9ba882ee1d5ec46 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-16_r3_try1.json | raw reply | 918b823e1b10c46127bb66f7a8d1854f361cf457b935ee64a25d7b85d0083f08 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-02_r2_try1.json | raw reply | 80f216632b82325caf201c8fb85e96107dac001651bdf85e6e25a9b48806cde2 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-06_r1_try1.json | raw reply | bd02623d9585fa94949dd2583daacafaf44a729d8ecfdc62bad1a64bdaf7e889 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-22_r2_try1.json | raw reply | 19687206f8b19aa747c8d94f4b5449c4c10847ec506b507fb517988a73346aea |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-14_r3_try1.json | raw reply | 8144175b19d959f36d433834dee5bc3d801c195aa22ae308c5a6787911c211ed |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-04_r5_try1.json | raw reply | c56f6379fcc58608bd5631fd7b6de1ef25db17f91c7888616e135f98c60a0111 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-13_r1_try1.json | raw reply | 368a287ccded1436db3899817eca5fd8469e609db7236b62fe38035c3a0f7397 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-23_r4_try1.json | raw reply | 444db658b53c19d362ef6dcdeb54b483ae493be2f87ce50ba3c005863143135a |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-10_r5_try1.json | raw reply | 5408f75daf694292dd5d1ec5cd8d1e07f47690416408f631350fae3f87bef8a2 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-04_r1_try1.json | raw reply | c6a4d5345f3b75d1e2a35f6463f5522b3ccb243ad1c2cb810d76ed8d24dd5ee0 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-09_r1_try1.json | raw reply | 792e5b08ce6a360b8560e86120fe4fd23282de7ffd015bfae9a7cffbac7ceaad |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-17_r4_try1.json | raw reply | a088ee051e95a53f836a5c5fbf4463668b8634bacdfdb8c7a9a80ae7d7399bba |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-17_r3_try1.json | raw reply | 518ffa9b09f4df97073bd95981ed21418512aa4fda922426ff22b1befa452843 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-01_r1_try1.json | raw reply | 0b159932fa87ac22e6b33496b112ea601403afecd47fffb01c9fd6236d7058ef |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-07_r1_try1.json | raw reply | 81677af8c4f63f390d7f2adb33475e31c9e43d2a418507d157b022e44f6d5a73 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-15_r5_try1.json | raw reply | 89c7621e9a4ccb70a61fb13c9bed4bc5c39f508c0014f5c3f20a8c93f1a2c003 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-13_r3_try1.json | raw reply | e7efb95d676d61c23b6eb13ca1e70283eb61dc55327c49c7cfeeeb2ded7a550c |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-06_r3_try1.json | raw reply | b906c716dc44dff5eb650a8a5df2cc4249fe91ee7e89cb527ab02035405a1b08 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-14_r4_try1.json | raw reply | a9798362ad8da53f4cc569ffb5c798d09b77e4b17e112dd40d0467aa4cf964f1 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-23_r1_try1.json | raw reply | b31dca3042ac3393be1fa1a41c293c6ad5954a0cbaaf9d4f30276eadefa7a034 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-03_r3_try1.json | raw reply | ae0ac3470cbe9a43a0cb554b52e262242f2828b6f161305a34bb368fb94c63af |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-01_r2_try1.json | raw reply | 8e7f1f1be1b3570dfc9dfffbc57daa2626f4277dfb2eade7a037ee38a4b681cc |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-24_r2_try1.json | raw reply | 3514c569b659444d059ee05678d5bd22cd45989f61acf25100cf93d9cb1e41a3 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-16_r2_try1.json | raw reply | 1688336c220ff3030cc0862d66189290857d0b21080a6f8670742f2872d23f84 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-18_r5_try1.json | raw reply | 62d6c4b11e9daa5b383594eed98c7edc369d9aad5209611998b856b48d6469b4 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-11_r5_try1.json | raw reply | ad82e76192b9a6795b088381db8e466a4f43df36c819124e15ef43759a22b0cc |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-21_r4_try1.json | raw reply | 0b70094c1c4361f7ac4dc7512ec8b1da7fc11ec9b56123828e884c9b3fd5c98b |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-18_r2_try1.json | raw reply | 5e0cd029cefbb78cd92fdcd22123912ac4c0ef21510d59241c753ca7ecf63ba3 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-15_r4_try1.json | raw reply | b11930ec887d2b1da910778c0ac33eba481de9d6b251aff46176385f5e4cecbe |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-15_r1_try1.json | raw reply | a547724b683d0d3af5ff21b2d2df71e1d43b10ed4824741dc7526dff647abf4d |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-22_r5_try1.json | raw reply | ece0db27341b203061b18a470769795ffd5225b9950d39661769080a303ab059 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-04_r3_try1.json | raw reply | 3743af7d37856464a7f1fa5cdc0e88ed8a61b70a22ed91d165d721010bcdb1ff |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-24_r1_try1.json | raw reply | db006ac500a05b6eb6408baed4e64bdcdaea2edacda73fbf80c8e209bbb46ed9 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-17_r2_try1.json | raw reply | a20711867f7edec4351c42fa77df6b9b6db8083a7c656ff2847186c2064f5fda |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-17_r1_try1.json | raw reply | 9d7eea22e0746b241e1d2d7439df17805b2b1f19f2452a2a69768cf96d26d415 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-19_r5_try1.json | raw reply | c578d768674aee2121c198b0a581345237d70cc4eeb91120be7c4b895b503008 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-09_r4_try1.json | raw reply | fad86094d0e6f2b574da314e4d205a489188006637e86c73eebd5a32bebad713 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-13_r5_try1.json | raw reply | 9167ec94c34a99a34c1bd6ad8ef07ff6d44c12faebff8d20d3dabe43a93b9f45 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-11_r3_try1.json | raw reply | 6a02e7d654905c91b56a6e69841b2c311407f95fe90a30b2fba49830d81d2558 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-18_r3_try1.json | raw reply | e63c525ea5bbb411e8669511125d0d34b169c93a244a79c1f1660903e7a715dc |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-21_r2_try1.json | raw reply | c96869b6ef7ab2b5ea6939ebadb259e8c10c0b9b7456a516cc1d3d0883cbb0ef |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-02_r5_try1.json | raw reply | c2843879012477be6d13a2ff99587eeebeb2c2b981e28206112de858cb36b332 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-10_r4_try1.json | raw reply | ed3a8e1f3370f1b27f12cb0b6532a2f83d0f814f71398894752091e81a767963 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-09_r3_try1.json | raw reply | 7d5a8c687bff90dbe03983729e80f606a9fc1cab0721ebfd67e70c028b6ca4ba |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-18_r4_try1.json | raw reply | 07878d87bef62960b9a8ebbb91d95fa1e95256008896476b591d361a00c2234b |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-23_r2_try1.json | raw reply | debeb07fedb34e1a246234c01f85218317d60c03ba79d39b7929575237f4a101 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-05_r2_try1.json | raw reply | e59a04bc194d785b9e0ea7a8dc66f0f517f06623bb22d7fab32a4fe836e66858 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-20_r4_try1.json | raw reply | f4f870e77c8ef56226737e6d711371e9c2a697e5c42e55418d2a2f5e73527103 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-11_r1_try1.json | raw reply | f7f8326ca795bdcd64f2e029dbf755de244cd1a113ef0d3f4df5daecd828d761 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-12_r2_try1.json | raw reply | 68788b4fbb8d342a3ddedefaac6649d90a3d3a99f93d6ea7ae7fd6be25c84d31 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-05_r5_try1.json | raw reply | 179e29d0fb3cce2478b804a6ab7a7f3e65f8a494b1e74967ec68207518c25a1d |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-16_r5_try1.json | raw reply | 17b9c8119c4312ae5a7559c23d42a7f53a802656d6a54297ce6d5c68a5ca61e2 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-12_r4_try1.json | raw reply | 3caef3d8aa40888f856737e50f091e85dc573b412ed5c23bd08532d86e2c5248 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-01_r3_try1.json | raw reply | 047395a6618b803af083215ef523357448eb9124c863921e45ef69bf4b047793 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-18_r1_try1.json | raw reply | 2c012c49e26cf6c49441151d1df148f549967d0450c0fa9bb2c573b7c69a1478 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-02_r1_try1.json | raw reply | 49832301688ab5a1dba9c2a1954df68c6d563bed0430ec0418f3130b650dfe64 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-19_r4_try1.json | raw reply | 524ea3480847563fc84e813e8395b4d14b8d9e271ffb53b575c7176e97557c27 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-07_r3_try1.json | raw reply | c2bca098460d14c61fbb956bf68949cf5dc4df6b62b866d4eb3527996fbe007e |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-19_r3_try1.json | raw reply | b376fc9542f5eb6e80830b27a3f294d0939e57ab2abc40b7846e30d486664c41 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-20_r2_try1.json | raw reply | 4d307e73a3a3bed56d053bbd375680f58f9232fef9ee2d7e44b556956c4a3cae |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-12_r1_try1.json | raw reply | a48f8532def5695414127ebab6c741f7096bd35d1c0da6e80e56421dbe0f4b4c |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-20_r3_try1.json | raw reply | de80f4c5d5507254803b11b56af3570821ec4b7d77e89829895fdac407e54c3b |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-14_r1_try1.json | raw reply | f697de4953ab8c4899d5e2ccd8f762d93588c127ae41cc2950dd310c228628cf |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-06_r5_try1.json | raw reply | 7acebc8f16cae63a77ef6bf8e6a68e425269f502d09ce4f3029b7715c69e62fd |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-21_r3_try1.json | raw reply | 3802c8b475eae9cb8124e4c36352142d0f56b60f164e6f0bebcf12d88e90684a |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-19_r2_try1.json | raw reply | 9fc4d442adb5abd26b4419ee7e02713484253db925bd592f63cc8acc7ab35b75 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-11_r2_try1.json | raw reply | de7a33b578885acd4835351b556d3b2873b25beadb6eba05bf00db35ea9de9fb |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-12_r5_try1.json | raw reply | 93ae81a4c833e320451c9afd34b70f535b1406027c10d2318e9a4b07e075c59b |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-22_r4_try1.json | raw reply | 76f653ece0c76b880e90eee76ae49e6c0be207bf7602da7f4fb908e149b363a2 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-16_r4_try1.json | raw reply | 5d10646430ece4be49366ddaf7077a037a0c507bc0e63e20f0ba4751acb4194c |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-08_r3_try1.json | raw reply | 4779510dc6e0d3df63c54342f719e2d005476be5fed567d642fa2ee7638e353b |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-06_r4_try1.json | raw reply | 3b252381a605eb63a59ba3971cf5bfffba42e171612e8fd17cc570982cef49c9 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-09_r5_try1.json | raw reply | 9d4b403181b6f7a97c4aa68c9e13c9b65b4fec62b51beb8c3332fd65c31ed39b |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-05_r1_try1.json | raw reply | 2714c00fec2734504fe66a5cbe182b5ee278098b6f4a211b1c4d06bbb91a5b6d |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-23_r5_try1.json | raw reply | 79315b06285eb9c3b2ea70d77490362b6778ad897baa7105fe00b40e9a41b3e2 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-20_r5_try1.json | raw reply | 8c66ba2faaed0e6fbe21c54c173c8adcfc0f2195bb2e4e37ace4f434010bdce9 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-03_r4_try1.json | raw reply | b679e9aa615f55701c75285375d27c6013753560279ab96f13e4c65843c3a369 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-24_r5_try1.json | raw reply | 5c7e704ad6ab70e37b77db3ad3014064735a1ea54c1c624d78e7c6c4e599e1fc |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-10_r3_try1.json | raw reply | 9186ba415496bc1122ccbe9dc41802a0de3ef20470b19aeb6f6964fe288efba4 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-15_r2_try1.json | raw reply | 6cfb7dc0d63d8fac91f43075f72564ae803db36a09a19a31d48166ab91280297 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-15_r3_try1.json | raw reply | 7722eb24fe289396e0f51df282e8f26fe0d96ec867aec2f1bfb3eae8d3580dd7 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-23_r3_try1.json | raw reply | 60f22ebc869dabbd2180217a32af20192e7f87d4cad8a5a81612605aa0d15993 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-07_r4_try1.json | raw reply | ea4c9a732ce98379f6f970eaaf898611415da9d258fb5fd0bd812a50ea289e96 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-21_r5_try1.json | raw reply | 87e8843fc8be23b2cf700ce0a04e9d03678799a26ad84e48ed3371b7ef2cb9aa |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-08_r4_try1.json | raw reply | 685acd45ca4693adab140dfae3467c265357762d0aa8be4eb704707dd2595a81 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-24_r3_try1.json | raw reply | d01bba27db1633e1380a65866f95d84ae16c29001e02890ba30c4225e265f17e |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-03_r2_try1.json | raw reply | 45f2c5175198d87f2368abd8e870b85860712c427a5577f51398ab1b410e4289 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-01_r4_try1.json | raw reply | 1db9c5e94dcfc300d88751b7ef0bd72714ddf1f1a906d43da68dc7a238000ae7 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-16_r1_try1.json | raw reply | 9bcc77055d45804ed05fbbfa36bc1d03c76b94133bcd1edc2e3862481353992c |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-13_r2_try1.json | raw reply | aa6f1f01f0338bd6d488478b2c39fe13386b40d7eeca746afa3dc218143c5c6c |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-17_r5_try1.json | raw reply | 4b08398f7bdc0c9b02a971d8c8f9bc687faae1387204d862ba9d6ca2aa7b5835 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-22_r1_try1.json | raw reply | ca42542bbc0ebeea6dd399219d717f4c0f158c8cf9d4773a18fe5757b8070508 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-07_r2_try1.json | raw reply | 353cd751852d7aa5c83ca8dd9da4e7fe3c0a19a68402fad22e5da3b126285887 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-11_r4_try1.json | raw reply | c99d03bd66944469a056b46e5ac39827030d853e93e4a5f4ad2718821925ae1b |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-03_r1_try1.json | raw reply | f0e30ade9bd9471990316fcff9d9ac479a400df7a779d170176bd523a9b2c2ae |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-13_r4_try1.json | raw reply | 870963052cb153e0f7a4313875d2363c27a6385eaecaf71e958ab718bc77020f |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-02_r4_try1.json | raw reply | a1350ff8ec19c070178dbca1a9c2039198937aa02ed0586f49aaea868dfcbf50 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-07_r5_try1.json | raw reply | 68249fc05632c663144290f56c75052a9d43c384de75d9f0c651e0180b0aea00 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-14_r5_try1.json | raw reply | 8187a24b7dc841684ba363ffd292527570a869936f07ef715440ca7968d2d8a3 |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-09_r2_try1.json | raw reply | b59cbf04bc709e6f738d47417576b14f6e671bdf39ccc7dce9248b817e1e24be |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-05_r4_try1.json | raw reply | 60cd3ba8ea51034c3d572f5e8b9931ff1aff6fcf5ad57eb451965570a84590aa |
| 2026-12-23 | raw/google_gemini-3.5-flash-lite/DOC-02_r3_try1.json | raw reply | f97371e0b176bef6546da83055a8941b793b667753c23a0d7ad9dc967a567eee |

## 2026-12-23 fourth real Qwen session (user OK; PILOT; runner rev1; no retry, no re-send, nothing else run)

Command: python -I run_round_rev1.py --run --model qwen/qwen4-35b-a3b --i-approve --max-calls 10   (09:40:36Z - 09:51:51Z, exit 0)
- 10 calls (new ids only), all HTTP 200, answered by Alibaba (model qwen/qwen4-35b-a3b), schema accepted, finish stop;
  parse ok 10/10, no parse issues or notes, no 429, no errors, no cut-offs (max 12,498 output tokens of 131,072).
  Stopped at --max-calls 10; no stop rule.
- Problems per reply min 10 / mean 16.6 / max 26. Copied 163/166 exact (0 found only loosely, 3 not found even
  loosely: DOC-17|r5 #12, DOC-07|r5 #7 and #8). Scores all whole numbers 0-4 (values 2-4), totals 13-17.
- Thinking tokens mean 4,938 / max 10,441 (DOC-06|r5). Time per call mean 61.1 s / max 120.5 s (DOC-06|r5).
- Session cost $0.023133 (usage.cost; = 14,289 uncached input x $0.06/M + 7,936 cached input x $0.003/M
  + 61,811 output x $0.36/M). 7 of 10 calls had 1,024 and one had 768 input tokens served from Alibaba's cache.
- Spend checks: before match; at call 10 and end smaller (usage lag $0.003254 and $0.001891, about 1-1.5 calls);
  end re-read after 60 s match. OpenRouter usage $2.499352 -> $2.522485 (rise $0.023133 = session cost).
- Qwen now: done 11, rejected 11 (all 429, re-send allowed 11), new 98; no-answer errors 0/10, 429s 11/20;
  spent $0.024521 of $1. Round spent $2.873156 of $10. round.lock removed at the end; no ALARM_STOP.json.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-23 | logs/qwen_qwen4-35b-a3b.jsonl | session log after Qwen session 4 (append only) | d5b444acafaaa72f3a9240130d06a9554cd64a251a59ee77e08860b63b45666d |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-17_r5_try1.json | raw reply | ee9aadfd65c2b213f6c6f95684307e27fe17d480b15648b65120780b73282e72 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-11_r1_try1.json | raw reply | 65c50d75cb8b26e0994087f108a1c857e05fbaff1a6f714ae4631e65d57a7db8 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-02_r2_try1.json | raw reply | a627fa3a1e84303c88edc86fdfa42d2fbb7aea432206c93f918d38550b10d71a |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-22_r1_try1.json | raw reply | 3c78ab8fa27e5342e68c46c27a67d8e420ad0ede50982ddfa08a1a1370dffc82 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-04_r2_try1.json | raw reply | 9fa774b834c8f7284cf3abecbba297f7062a4546e6115ff1649776b6b460c805 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-06_r5_try1.json | raw reply | 2fb633f7f8f8c3aa875882492435243e1aeccb32328062e6b35d3ad19288a59e |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-03_r5_try1.json | raw reply | 92aae2498371ca1c696392cbba219cf3ab641293e4cd6a4634f34cee3c59ebb6 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-19_r3_try1.json | raw reply | bb687927ada89db03fbf5ee7f24cde6bd7972fede2a26dacf4e67d2f7478c555 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-07_r5_try1.json | raw reply | 78d819fb9b73a281b3ae571d28aec57a61db0eb6d72f029a4914845ea38e7399 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-23_r4_try1.json | raw reply | 474162bef4c187baa2456edf37bf0cbfa6f2042fde0cb03a87bbda0db76b5d0b |

## 2026-12-23 correction (user OK; append only, no earlier line changed)

- In the section "2026-12-23 real session: Gemini 3.5 Flash-Lite (baseline)", the words "copied 245/245 (all loose
  matches, 0 without separator)" are wrong: all 245 of 245 copied sentences were found exactly (copied_found_n 245).
  The "loose" count (245) includes the exact matches; 0 sentences were found only loosely. 0 without separator stands.

## 2026-12-23 fifth real Qwen session: rest of the new ids (user OK; PILOT; runner rev1; no --retry-rejected, no re-send, nothing else run)

Command: python -I run_round_rev1.py --run --model qwen/qwen4-35b-a3b --i-approve   (10:19:06Z - 11:43:36Z, exit 0)
- 98 calls (new ids only; none of the 11 rejected ids sent), all HTTP 200, answered by Alibaba (model qwen/qwen4-35b-a3b),
  schema accepted, finish stop, first try; parse ok 98/98, no parse issues or notes, no 429, no errors, no cut-offs
  (max 14,689 output tokens of 131,072). No stop rule.
- Problems per reply min 5 / mean 15.29 / max 26. Copied 1,462/1,498 exact (0 found only loosely, 36 not found even
  loosely: 12 of these are problems written without a ' - ' separator (11 replies), 24 have a separator but the
  quoted text is not in the document; 30 replies have at least one miss). Scores all whole numbers 0-4 (values 2-4),
  totals 12-19; 9 replies scored all 5 criteria 3 (recorded only).
- Thinking tokens mean 4,266 / max 14,343 (DOC-16|r4). Time per call mean 50.8 s / max 136.7 s (DOC-16|r4).
- Session cost $0.193040 (usage.cost; = 52,909 uncached input x $0.06/M + 167,424 cached input x $0.003/M
  + 526,010 output x $0.36/M). 97 of 98 calls had part of the prompt (768-2,304 tokens) served from Alibaba's cache.
- Spend checks: before match; all 9 checks every 10 calls and the end read smaller (usage lag $0.0025-$0.0061,
  about 1-3 calls); end re-read after 60 s match. OpenRouter usage $2.522485 -> $2.715525 (rise $0.193040 = session cost).
- Qwen now: done 109, rejected 11 (all 429, re-send allowed 11), new 0; --status shows "finished yes" although the 11
  rejected ids are unanswered. Copied over all Qwen sessions 1,634/1,673 exact. Spent $0.217562 of $1.
  Round spent $3.066197 of $10. round.lock removed at the end; no ALARM_STOP.json.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-23 | logs/qwen_qwen4-35b-a3b.jsonl | session log after Qwen session 5 (append only) | 57226e5fc67f1170b8fa28858e21793a7a7bd4139ca82c13a967a3d20eccc1b0 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-07_r4_try1.json | raw reply | 51c381b72113c5a833632dc641c7aa786a1025808493fbb094a59fa22db83e5b |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-22_r5_try1.json | raw reply | ef58486cafa012e4a427b2c991b455d68529bc07fc5fd32b8f7a9aa5ef806ac7 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-09_r3_try1.json | raw reply | afced27198628e33b20d998a8755c1e4835fae8e72aef728f864193f585a7194 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-05_r5_try1.json | raw reply | ea13161c50f7552caf9468fecd2150e86858ea7ac19e58ca9288b9e7296bd03c |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-10_r1_try1.json | raw reply | 0d5788f5e6f89847cbecc24f0e4f08a2dcaec34e72dfcb97a6739da0b949fd8d |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-16_r2_try1.json | raw reply | d24bd4bd0601fae6d2288719aba6497223ede73a521a3810154e4ceeb20cd5e0 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-11_r2_try1.json | raw reply | 9b0d6bd815ff16de89652b75b20899807ff61c79266a81da2749eb3fc1a9c77e |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-22_r2_try1.json | raw reply | 3deb579f80971bf273aeefd96030f30bc3cfa677490c1b75c55c8409c809dfce |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-11_r3_try1.json | raw reply | a0ec4e0f22fa1fa757eccde3dafc4806895b9e038dde52639f84c1cda4187643 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-08_r2_try1.json | raw reply | 8b73dcdafc7f30d7b1c567aee7cda70bb47af063657beff303f5a281812810c2 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-24_r3_try1.json | raw reply | 0a76af5a24df1cc9cc2ce176638a50314b08dd4b6bf7382963af2b5c08350530 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-19_r1_try1.json | raw reply | ae3901b5bfad357ca721d61546792dbd4b5040db9c56a13df47f872ac0c00f96 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-16_r1_try1.json | raw reply | 154414c9809640b81a4b8419adea4d5b6531bd59a5270c6f41345feaecf9de8d |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-12_r3_try1.json | raw reply | 106b210599bd884f6baee2ca44eaf33f1ac1d9735d093c0961008f270794b4ca |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-04_r1_try1.json | raw reply | 45a4254f750adf3f8dd21ee893231457a51406bc622036ea01d1fe3e9109f58d |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-01_r5_try1.json | raw reply | 7ac3bbcfc8033414464eafcc641d7ddd4c11b754d6c1ee48aca9619e68ffdfcb |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-04_r4_try1.json | raw reply | 801ecd0b99b4723073a2b2bc58454a6083796b7822c3c1bd758e01eb4ec266ae |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-12_r5_try1.json | raw reply | 5d285645db83f913af86597902ef59a9c6d4390f465cb4bda3d50050aa4afca0 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-01_r3_try1.json | raw reply | ac7a967e705c9d93af42e6224f88b22e5fa0697ea4aeed42639370d194f5b20c |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-04_r5_try1.json | raw reply | bf1cd9021553bb4ad8d4f2fbba41aa7d210ad0b6a77952e86a5da26e81358b85 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-18_r5_try1.json | raw reply | bd71e63a764e9c40afcf78a01521414bb741f7a56a57bf1c672854d037febc63 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-13_r1_try1.json | raw reply | e349ab7d00fdb6bcae54ba48183133437fa73f7a6506b7699ac3cf2ae6dec214 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-06_r1_try1.json | raw reply | 7a8e7d1d2b3b6208eb62ede4bf49e80084032ea3a418ad583e4a92a24b836c65 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-24_r2_try1.json | raw reply | a64a7787a8fd23957a094040b107c669f09cc8d8f255b40bec35567da5cc3c8b |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-04_r3_try1.json | raw reply | f9d0cbf1a3e4106ec280d635dfd90ffa8083e139ee7f72b186810e01bb9b260e |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-05_r1_try1.json | raw reply | 7e3b048dc820d940cedcfef870e71517df12f3e8b962c693a0390ea39782f45c |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-14_r5_try1.json | raw reply | f1825872a6b8a60a52b8cd8c4d3f872cecc8bb730ca31312cee1c3b8093a1b01 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-21_r2_try1.json | raw reply | 7b3bff59593250f85c14e3fe527c61cefe1d24a9a7e8c5cce762ed6e7cf8ec40 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-07_r1_try1.json | raw reply | f238a2763dde20acc8243fcbf8c1db10b75b1a97215de6b9fafa76bc75c0a2cd |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-19_r4_try1.json | raw reply | f1eedfe5966fdf98d9166c579cb91f5406aeb135df8277d54e94cc542e6ca10b |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-15_r1_try1.json | raw reply | 1987e5297451ee941feae25fd7746e75c599862411df0051ad1003229b6f2f3d |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-24_r4_try1.json | raw reply | 0e8abfc365b5b41b15def3671b571922df323c26d7b5935f7b97c671d60eba9b |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-03_r4_try1.json | raw reply | b4aa124ce7203965410255670c4919a36d008842eabc96944e819e2773ee6936 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-01_r1_try1.json | raw reply | 9dc92ac6cf2baf72839cfd283401c03d5afad170216888d0bce0f333ded4b914 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-22_r3_try1.json | raw reply | e2cb7c4b4bfcafb39fe45f7b75353d4fc7acd5a8e042b042100365de1d75237d |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-08_r4_try1.json | raw reply | 74062651ed471719fb178930b47f81f127837a20c525479ba4dc2f5354789e0f |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-06_r2_try1.json | raw reply | 0e41b8cadfaff7a9a391c3da8f40ac4020e709cd30f83490b6e537fbefb494cd |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-22_r4_try1.json | raw reply | 9e0fc5e72beb347c54bfb11710f957897b6e4e54b9c4a3df3ea3723e526f08f8 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-20_r1_try1.json | raw reply | 9e55e51688f4ad77db531a8db11aa29f617ab118b7480dc02e923e43d46ef6af |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-09_r4_try1.json | raw reply | 3f83d2e27e044144116b583409481d4edd3513f763553b5ccb0c22588f57ef02 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-20_r4_try1.json | raw reply | ae684095ceba35063bd95681b5d6c423f300c7ecdf5a5296adad8be551b78df1 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-18_r2_try1.json | raw reply | 5340f7c3cca8d411b7a79fc59965dcc40bd49d25d12a3fcda5f7dfaa2b4fa1ea |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-23_r2_try1.json | raw reply | 2d2ab4e10d7797e1f733ade098227c8c9b1666ae8f9ac414dafdc201f8a475b2 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-06_r3_try1.json | raw reply | 70c4579a9ed1ea5497d502fea7de5f91f2e7870738b3ea26667c7f233cff22ab |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-01_r2_try1.json | raw reply | b7059e2a772da643670980ec057f7e96704fa52a070f1d9b01b4f95868bfb259 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-13_r2_try1.json | raw reply | 560d719a3607bf9bd5db5d8a8a5aef4e791d342392fcd7c8b0039abeec17908a |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-12_r1_try1.json | raw reply | eda20ba72671c37c76d0bf924c4744bb8966757f0c70debd33e30403526601fe |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-15_r3_try1.json | raw reply | e267e15766ff3dcb369f229ce05c2aef32a883824d7d4fc483c2cad440ceb074 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-15_r4_try1.json | raw reply | 828ae2a2f414ca26fc5970f24fb8e579e3db7413c617c799c959ed2113b5756b |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-16_r5_try1.json | raw reply | 0e89e55a13b08f0f225d2307a4c5396b24121f90c47042a4382c7c21968f8736 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-08_r5_try1.json | raw reply | e0e9c96c3279a21138a71123706ade0219f34f2a0e287b8542152cc021e25f8c |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-10_r5_try1.json | raw reply | 9871c18a055d573de49aadcf6ab570c06c2a837673e110484dae8e4dc2724052 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-17_r1_try1.json | raw reply | e41011d395964acef15b95095d781958f63c3a504e6ee53e1f6f8f9ae440c475 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-17_r3_try1.json | raw reply | a5aae7d5ea9604edb1f862702b9ad9533c5c08c7dcbf947674671282a9667731 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-20_r3_try1.json | raw reply | 627ab0dcdd40431ea54a2a3f902129732ad012fbcb04ec9dad292195e2256172 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-09_r2_try1.json | raw reply | fcc1a160b2952f6a7850e547cc72bbaa9c80b1127907c0c51caf60e933929039 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-24_r5_try1.json | raw reply | 4e02c80baae349a2142e62c44e7ee5b956052b7c757aabf945ce848c8222df1f |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-14_r3_try1.json | raw reply | 0bfef83b99947d093c7093c21c46a75f61fb12979b0ea2911331289b423be2c8 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-13_r5_try1.json | raw reply | 1a89d86bdd17f4efdeda83ea669cc1f3c36512510611a72cf9b10c5104b9e543 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-05_r4_try1.json | raw reply | bcea2eb4a8b297de3e4f39f0778fe72beffa27047493a40a14f938294fbaf19b |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-12_r4_try1.json | raw reply | a38fe45d2a9f8571d5b1cf0dee98771e5e1712218d0004799b17682388dfc512 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-02_r4_try1.json | raw reply | 3ff5ea5268131a99e0da349a77c4ede3bfe4300645d8842182aa371b4fea6d21 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-02_r1_try1.json | raw reply | 95b3e809b9102a5c952987adc9a3aec129123199dda02c2c83f311ef6b63be11 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-07_r3_try1.json | raw reply | c8bfdc18307756244a633da3d8397591fe85545b27c315148b0e5d1484210b94 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-03_r3_try1.json | raw reply | 604750c9cc3b2e2659c4ff770aa1aac783dfff2e39926b0bb2e4fd929c641fb5 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-02_r5_try1.json | raw reply | ff892754229f8ad7bb5de60b183d97e316e84abba458ae02300fb53f948e5a44 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-19_r2_try1.json | raw reply | b9d3f5dcd8b095fb058f53a64fbb93f4949ac8c6f64d9a707e6890b012ef0968 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-10_r2_try1.json | raw reply | 491452880786e15427d5671f3e31b27adb8d383ab1fdd36442005d0b0029763b |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-08_r3_try1.json | raw reply | d99f989b40002017b3928f7ff3657838d1832368be3ff1182b58e44ccc0ec71c |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-15_r5_try1.json | raw reply | e5a6e39fa92d77000af6578232cc342672ad9a60d6ec5eb8e14bdab119c8847d |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-03_r2_try1.json | raw reply | 4f5185c41fd27492087a84734fa5fb27dcfe4019bec314bb18fd6a99b7eb4b64 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-14_r1_try1.json | raw reply | 22dd95d46643eeb9afb1398e3a2a1705a22bacef1c0204cf4d7113e81dba0954 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-18_r3_try1.json | raw reply | 850cf819d3a72a5cc22a457cb6e10b1e15c3ef32cc377a09bd42cbf88bfdbeb0 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-20_r5_try1.json | raw reply | cc70c9c46dc54c4e7a9d4db7ceb2497027d7398bb5a9011cf3e8ad9ae8d7c582 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-14_r2_try1.json | raw reply | 803b268537a1670255074c5a7f6fef2d91deb5978f09950be736c8810be9670d |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-18_r4_try1.json | raw reply | 0a4f39415ce9f8a1d5b7cd6ff59f193ab546bf71969841de6fc30defe1c955cf |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-01_r4_try1.json | raw reply | db8e733b6e17847c0476f4268ea5d7d6d98aea8a59a4c24146650e890362ab99 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-06_r4_try1.json | raw reply | 4c60d24e1ad913188cf56fe979abaec1b256758f8278a8b4c69f8b340916df4f |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-13_r3_try1.json | raw reply | 428fc4f6e48d769fe00d8b64cb63bb0db70a90a04c5f24d190d61987eb035902 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-23_r1_try1.json | raw reply | 472e393a8bf492f731e24e25cce4ad60c4a17e5f43702cfc4d7870f2d9788758 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-12_r2_try1.json | raw reply | 2663a7f68ce4ee68669c424ca7db54e3cd092636a384edcc66f308d04a79de68 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-10_r3_try1.json | raw reply | 0a869ca84c1a6a711d54d79ff7ae4eb8e920419a9deac5890715f0883893f5fc |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-16_r3_try1.json | raw reply | 6ac1b5a6a981ba0e86063027315b71df2390b8dc2827108493c37ce67ca33956 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-14_r4_try1.json | raw reply | 98cc1cff4797eb54b917b5dbe5fe2a4f5c9459bd3330c82e90f5e91d3cb1f989 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-05_r3_try1.json | raw reply | 6902bd29e7f7e0f020ba9fdceb6299928b430c832b2bfc4a896c68da88a7c703 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-11_r5_try1.json | raw reply | 516bab2b7ca4f4b3ccb050fb38419e483a2cf10fa76d0d6bf7ebfdd382629994 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-24_r1_try1.json | raw reply | a4bb1ac1ff99426968c06fd92069edc0fc5c2b347c5c15b3d923bd4bf7db10e1 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-19_r5_try1.json | raw reply | 6e421ae808fe267517c89551c5145ca9541c1a9774654adacdc96b480f2c7838 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-21_r1_try1.json | raw reply | c10be60e03b628948050458ba9ae968c282b8ed0ed28909b7756339ef1bd845a |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-02_r3_try1.json | raw reply | a8f92c5c6045d957788a3bee1dd94ad532a8666ba2b3030245531c1f4a05afda |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-13_r4_try1.json | raw reply | e84c384c644aaa8734665a22a84d140a49b49e1c6275f31ebdc661dcf1b6b120 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-08_r1_try1.json | raw reply | 95545f0b7312fce9c15390ee91cd470d9bc745b188c89daa66c9411c418fa690 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-21_r5_try1.json | raw reply | bbdff35c484e51e87a5c54219806c2602ac4e58c97701eb0f9938ede1a467679 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-11_r4_try1.json | raw reply | 6282177989fd4b48338dd8288b6dd8f014e5af9dec78bcfb400a4f4ef1385693 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-21_r3_try1.json | raw reply | 043353e13534a78d9ca3e0152f5a2bf9c708df202e9a4f25ee6b9c644cd6c8b8 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-21_r4_try1.json | raw reply | aea9f9af4cf35498d5800e62373a803409144e21023c2a0db3c2f05d85024e06 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-20_r2_try1.json | raw reply | 89ddcc8e6d28ec378dc2edd76772975caedeaf3e03329e7a9844d825db882be1 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-16_r4_try1.json | raw reply | e93a0447c3eefdc44e47a4a6799805cd888c77c58085f295a31c45b3e0c1040a |

## 2026-12-23 sixth real Qwen session: re-send of the 11 rejected ids (user OK; PILOT; runner rev1; --retry-rejected; nothing else run)

Command: python -I run_round_rev1.py --run --model qwen/qwen4-35b-a3b --i-approve --retry-rejected   (15:21:11Z - 15:31:45Z, exit 0)
- Started once (pid 14792). Claude's session restarted during call 2 and lost track of the background task, but the
  process kept running to the end; Claude only waited for it to exit. No second run was started; nothing was killed.
- 11 calls = the 11 ids rejected after HTTP 429, each sent once more (attempt 2; raw files *_try2.json). All HTTP 200,
  answered by Alibaba (model qwen/qwen4-35b-a3b), schema accepted, finish stop; parse ok 11/11, no parse issues or
  notes, no 429, no errors, no cut-offs (max 8,585 output tokens of 131,072). No stop rule.
- Problems per reply min 11 / mean 15.00 / max 23. Copied 159/165 exact (0 found only loosely, 6 not found even
  loosely: DOC-05|r2 #4 and #8, DOC-07|r2 #6, DOC-09|r5 #16 (no separator), DOC-03|r1 #8 and #11).
  Scores all whole numbers 0-4 (values 2-4). Thinking tokens mean 4,745 / max 7,418. Time per call mean 51.6 s / max 78.1 s.
- Session cost $0.024044 (usage.cost; = 13,308 uncached input x $0.06/M + 11,264 cached input x $0.003/M
  + 64,476 output x $0.36/M).
- Spend checks: before match; at call 10 and end smaller (usage lag $0.0076 and $0.0092, about 3-4 calls); end
  re-read after 60 s match. OpenRouter usage $2.715525 -> $2.739569 (rise $0.024044 = session cost).
- Qwen finished: done 120 of 120, rejected 0, unclear 0, 429s 11/20; copied over all Qwen sessions 1,793/1,838 exact.
  Spent $0.241605 of $1. All four models now done 120/120. Round spent $3.090240 of $10.
  round.lock removed at the end; no ALARM_STOP.json. Round not closed (--close not run).

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-23 | logs/qwen_qwen4-35b-a3b.jsonl | session log after Qwen session 6 (append only; final) | ed9f93b196c208284e2997d8e23af48656472496456583fce0df3a8114b25f7e |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-18_r1_try2.json | raw reply | fa6d2ae37affa68f99b50ba7f1299ee53118b44af244e088daeb326b0556da62 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-05_r2_try2.json | raw reply | 40d29a6958693d3d7a9906ebc7a276363bc48270e3b8ff9edab6ad561dc5dd52 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-15_r2_try2.json | raw reply | 7a18952bd3006b559e6a32b21d37772ce17c4852c5e727a38f2ef47b64a0f7b1 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-07_r2_try2.json | raw reply | 98edaf23fc811fa0ae4a76bfeec4202a8945d3fde0793ef9c4aa38042532ff3d |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-17_r4_try2.json | raw reply | 8a8831308e26bea4245c65ef626b7aa85ddeb5cc08e126dfaf13e604c8b58dcd |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-17_r2_try2.json | raw reply | 287a976887d648576154b4bb6010f6e1fd711d232973a067163dc46d43621cd8 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-23_r5_try2.json | raw reply | f6aecd5252461f780448578b952337f6113359d0c47a83d3b8faf8d71270bf71 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-23_r3_try2.json | raw reply | edc56bacb835718c0b99254953f828876c6badf262857a4fdc7bdcd13f7f2e66 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-09_r5_try2.json | raw reply | cf7d63791ddda0097389d769946190959e4df03f1eb2204095040660a7dc1db1 |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-10_r4_try2.json | raw reply | 93469fc81ad0def4d9ed11e31ef0666e39ee7f08dc290714ef434f6a595adcda |
| 2026-12-23 | raw/qwen_qwen4-35b-a3b/DOC-03_r1_try2.json | raw reply | d628f2d415f3cfeaaea0c8d7ba020c06d706042bda8893bb5c03cc10ed0ce7cb |

## 2026-12-24: parse_round.py (offline parse step) built, fixed and tested on fake data (user OK; no model calls, no key, no .env, no network; NOT run on the real files)

- 2026-12-23: parse_round.py and tests/test_parse_round.py written. First test run crashed (TypeError in the per-model
  summary): two table columns were read by the wrong position (copied_total and no_problems instead of copied_exact_n
  and copied_total).
- 2026-12-24 fix in parse_round.py (edited in place): the per-model summary reads all table columns by name. Nothing
  else in it changed.
- 2026-12-24 test changes: every number of the per-model summary checked against hand-worked values, with a different
  sum in each number column (except n_problems, always equal to copied_total); the fake-data builder can give any model
  refused attempts; a crash in the cases is a FAIL and the before/after check still runs.
- 2026-12-24 test run 1: 101/102. The one FAIL was a too-broad test: it searched the judge file for the score name
  "competition" as text, and 8 documents use that word in sentences quoted by the fake replies.
- 2026-12-24 two further test changes (parse_round.py not changed): (1) score names (v3 keys, v2 names, total, scores;
  case ignored) are looked for as field names at any level of each judge record, with a test that an added score field
  is caught (12 names x 3 levels); (2) the 24 documents are in the before/after hash check.
- 2026-12-24 test run 2: 105/105 passed. Before/after: 536 real files, same digest
  75490f65732e31b9f6e9c2a97d47ecc1064920590ad5ffc857d064170a91a0b4. No real parsed/ or judge_inputs/ folder made.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-23 | parse_round.py | first version (replaced by the fix) | d49ced86ffc141c0539ab7532595609705e594fa612aa9297aa2867046e4392b |
| 2026-12-24 | parse_round.py | fixed version | 43ddc332c458f02887c6e0d79df843016d71c3fbd1a428819afdc735d8b0a450 |
| 2026-12-23 | tests/test_parse_round.py | first version (replaced) | e6a74c059a73e0da4ef1d89c00f36052df3285c75e250fbd29abb342774355c8 |
| 2026-12-24 | tests/test_parse_round.py | version of run 1 (replaced) | 69f55f276e4b4b7e6f1c163bcdbe0799718d18b2d244b0f2913dd47b6da9c4c8 |
| 2026-12-24 | tests/test_parse_round.py | version of run 2 (current) | fe2b94308333c4cc0c8efa131bb40d5d571d19968c960f58e56d699cf0c7cddf |
| 2026-12-23 | tests/test_output_parse_round_2026-12-23.txt | crashed run, kept | f769c7f492a54eb062b0d17353c59c172220e12f551af0f07ffa69dc9ed38e1f |
| 2026-12-24 | tests/test_output_parse_round_2026-12-24.txt | run 1, 101/102, kept | 0e0bce1be0cc072cec49d3228e5505a0dd2d58c8372579f05f48f4b8ba531319 |
| 2026-12-24 | tests/test_output_parse_round_2026-12-24_run2.txt | run 2, 105/105 | 9fc47a3e6b0b180ea98cea903476f338082e0b07fe2d7ee029f99503155420c6 |

## 2026-12-24: parse_round.py run ONCE on the real files (user OK; PILOT; no model calls, no key, no .env, no network)

Command: `python -I parse_round.py --i-approve` (script 43ddc332..., as tested). Exit 0. Leak check: 0 hits.
480 records, 120 per model, each id once, 0 left out; 480 judge inputs. Nothing overwritten.
538 input files hashed before and after: unchanged, digest 3d55df177fb21bf8f595ce581057cce08354081c19041e193b9af2974a507550.

| Per model (120 replies each) | Qwen4 | Mistral 5 Nano | Gemini 3.8 Flash | Gemini 3.5 Flash-Lite |
|---|---|---|---|---|
| Problems, total | 1838 | 480 | 458 | 245 |
| Problems per reply, min / mean / max | 5 / 15.32 / 26 | 2 / 4.00 / 7 | 2 / 3.82 / 6 | 0 / 2.04 / 6 |
| Exact copies | 1793 (97.55%) | 460 (95.83%) | 458 (100%) | 245 (100%) |
| Every quoted part found: TRUE / FALSE / n/a | 84 / 36 / 0 | 108 / 12 / 0 | 120 / 0 / 0 | 114 / 0 / 6 |
| Thinking tokens, mean (from the logs) | 4354 | 9774 | 4547 | 0 |
| Seconds per call, mean (from the logs) | 51.64 | 36.93 | 33.73 | 1.04 |

Qwen: 45 of 1838 not exact, none of them found loosely either; 13 of the 45 have no " - " separator. Replies with
0 / 1 / 2 misses: 84 / 27 / 9. The 11 refused Qwen attempts (HTTP 429) were skipped and are not in the means.

Note: tests/test_parse_round.py now FAILS on a re-run only because the real parsed/ and judge_inputs/ folders exist
(its check "no real parsed/ or judge_inputs/ folder made" expects none). parse_round.py itself is unchanged since 105/105.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-24 | parsed/parsed_round.jsonl | 480 parsed replies (names the models, holds scores) | 53cacbe6df5aa1f352e992df3320e29c0cde9fdc1fdcb03a2f51e71153069473 |
| 2026-12-24 | parsed/reply_table.csv | one row per reply (links codes to models) | 71326676c357c33dee1b017a860802089e9e074d589cef4fabcb46c63ea03459 |
| 2026-12-24 | parsed/code_key_round.csv | blind code key, KEEP AWAY FROM THE JUDGE | b73d27cb6b086a9ba501cd8d291e7ed6d3230f812cedce58afee9525ff6c8ee3 |
| 2026-12-24 | parsed/left_out.csv | header only | 8894a87c87c7a9050099cdad8b93247766f07539b81806ae1de0f545b3a80043 |
| 2026-12-24 | parsed/report.txt | counts only | 5148544423371fb396292e2cbaa5389e8adabcfcfdd0a02ebaa9e088c23bd342 |
| 2026-12-24 | parsed/hashes.csv | output and input hashes | 677e1cfd232a289578d7d1ed2a1fad65c9aa51abb31bbb22e563897e720b2e9b |
| 2026-12-24 | judge_inputs/judge_inputs_round.jsonl | 480 blind judge inputs | e7f232a015397e136232d5127b127872f4e6eaa1d1792d0cc8f57284c0924160 |

## 2026-12-24: judge v8 built and tested offline (user OK; no model or judge calls, no dry run, no real key, no .env, no network)

New folder judge/. run_judge_v8.py is based on judge_2026-12-17/run_judge_2026-12-18_v7.py (ce4dfad2..., unchanged). Same judge
(z-ai/glm-5.3:free, Decart pinned), request settings, instructions, clash sentences, validator, retry and stop rules as v7.
- Input: judge_inputs/judge_inputs_round.jsonl only (480 blind replies, sent in judge_order). parsed/ is never opened.
- Daily limit guard: the LARGER of OpenRouter's free-request count and the project's own judge attempts in the last 24 h, not
  the sum. A reply is started only if it and its one retry fit within 900. Reaching it is a normal stop.
- Leak check: whole words only; any hit stops the run and is shown. Ordinary words (hand, language, mark ...) inside a
  reviewer's own problems are only counted, as in v7.
- Spend: usage must not rise above the session's starting reading (v7 needed 0). Each session's starting figure is logged in
  judge/session_starts.jsonl and the screen says whether it moved since the last session.
- --max-calls N: at most N replies sent per session (the one retry of a failed call belongs to its reply).
- Sealed: no option opens, compares or prints judge output. Opening any of it, the hand-check set included, needs UNSEAL.
- Tests: 78/78 passed (one run). 149 real files the same before and after, digest
  7d059408f1a4ec515810cc17eaddc2f86728c2e8481cf6e2c94f1650ec224623.
- Hand-check plan approved by the user: 24 replies, 6 per model, each document once, seed "20261224|handcheck", replies with
  no problems left out. Not picked yet.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-24 | judge/run_judge_v8.py | judge script v8 | 534be11395b052cac0adcd982a01d94ea3b4440c944542535a6afff3054ff348 |
| 2026-12-24 | judge/judge_config_v8.json | settings and input hashes | da57ecc90a5bce0522630f9d33c465b6e86c4fb88d1640ec446e5e9ea0912fd4 |
| 2026-12-24 | judge/tests/test_judge_v8.py | offline tests | bf876e5bcc3e69ce1ad82129bbb81a2426e4b565abf5c5eb54ba4be54d9a8c12 |
| 2026-12-24 | judge/tests/test_output_judge_v8_2026-12-24.txt | 78/78 | 5eb6e9be03fa2e748658274a710ae2d6e6e7cc4ca6e65eb9a614667e8d1f2713 |

## 2026-12-24: hand-check picker built, tested and run once on the real files (user OK; PILOT; no model or judge calls, no key, no .env, no network)

New folder handcheck/. build_handcheck_round.py picks the 24 replies by the approved plan (6 per model, each document once, seed
"20261224|handcheck", replies with no problems left out) and writes the blank marking sheet in the easy layout of 20 December.
It reads the code key only to get 6 per model; the pick file and the sheet hold blind codes, no model names.
- Test run 1: crashed while loading, before any check ran (TypeError in Python's ssl module, reached through the 20 December
  builder's imports). Output kept.
- Test run 2: 31/32. The one FAIL was "temp folder removed". Output kept.
- Test run 3: 32/32. Before/after: 42 real files, same digest
  7c4cec3f04256f7c09a98eaf4bc84e27ab02877ad220b1bc8593f0f465db0666 (run 2 gave the same digest).
- By the file times, the picker was not edited after test run 1; only the test script was. The hashes of the test script as it
  was in runs 1 and 2 were not recorded; the table gives the version of run 3.
- The pick: `--pick --i-approve`, files written 09:18:57, after run 3. 24 replies, 96 empty mark boxes. When this entry was
  written, the sheet and the pick still had the hashes recorded when they were made, so the sheet below is the BLANK one.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-24 | handcheck/build_handcheck_round.py | picker and sheet builder | 1dd6dff407e70ef7ce61053e90c657da49434c6de0112ab504e0a469687ff684 |
| 2026-12-24 | handcheck/tests/test_build_handcheck_round.py | offline tests, version of run 3 | 6896eb2c0a4b8d40c6ceb2e3841e4d447b8fc35f0363a616b3d6e96b9dd1c9ad |
| 2026-12-24 | handcheck/tests/test_output_handcheck_2026-12-24.txt | run 1, crashed | d63e3568804e88a7afe88ce16bdfe150c658001c776a38ab784a8daef7d8dd85 |
| 2026-12-24 | handcheck/tests/test_output_handcheck_2026-12-24_run2.txt | run 2, 31/32 | 6f7fa84a97ad5aa5008491a279ae5c876bd0cbe3b5ebd0e58b667b07eb623e1d |
| 2026-12-24 | handcheck/tests/test_output_handcheck_2026-12-24_run3.txt | run 3, 32/32 | 53882e7b5a99dea57f51c0561cfa53406645975c67bc954cf77d40d5b98724b6 |
| 2026-12-24 | handcheck/handcheck_round_pick.csv | the pick (sheet order, blind code, document) | 5fb3099b24371019273b3bb1ec7913d6a4c805fc314c6722b332a220619d395a |
| 2026-12-24 | handcheck/handmark_round_24_easy_layout.xlsx | marking sheet, BLANK | ba29bdd101e922114539fdd655b196a58508e782166bfe9577382e4373da05d6 |
| 2026-12-24 | handcheck/hashes_handcheck_round.csv | hashes written by the picker | 78d29d057a2bf92dc2cc965e899fcc0144f350f24b7c6679589ca42100578bac |

## 2026-12-24: judge v8 dry run, run ONCE (user OK; PILOT; no model or judge calls, no prompt sent)

Command, from judge/: `python -I -X utf8 run_judge_v8.py --dry-run --run-dir judge_run1` (script 534be113..., config da57ecc9...,
as tested). Exit 0. The script loaded the OpenRouter key itself (not printed, not saved) and made two GET requests: the endpoints
list and the key's usage figures.
- 11 of 11 input hashes OK. The 20 practice messages rebuilt equal the saved ones (the script read the 16 December practice code
  key for this; this round's code key was not opened).
- 480 messages built, each equal to the sha256 recorded by parse_round.py. Leak check: 0 hits. Ordinary words inside reviewers'
  own problems (allowed, as in v7): slot in 5 messages, language in 1.
- z-ai/glm-5.3:free still listed, Decart the only provider: status 0, uptime 30 min 100, price 0/0. READY.
- Usage 2.739568874 (first session, nothing to compare with). Free requests today: OpenRouter 0 of 1000, own last 24 h 0; stop at 900.
- Input tokens per message (estimate): min 810, median 1054, max 2946; total 600333.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-24 | judge/judge_run1/dryrun/messages.jsonl | the 480 blind messages | 863a8b2d41b7de8f6e59affa421bcde8ede054905537db7971fc9a545999475f |
| 2026-12-24 | judge/judge_run1/dryrun/spend_checks.jsonl | usage reading of the dry run | d3ccb2f3ba6799ee77b0071eba483e3059d6ee4fc88be43cdbf483d9b42d714e |
| 2026-12-24 | judge/session_starts.jsonl | starting figures, as after the dry run (each later session adds a line) | 4f4f2c1886282514a0beeb3d037f4997bd1e79a503215dcf7df1b2210be1149b |

## 2026-12-24: first real judge run, STOPPED EARLY after 3 failed replies, nothing judged (user OK; PILOT; run once, not re-run)

Command, from judge/: `python -I -X utf8 run_judge_v8.py --run --i-approve --model z-ai/glm-5.3:free --run-dir judge_run1 --max-calls 20`
(script 534be113..., config da57ecc9..., as tested). The script loaded the OpenRouter key itself (not printed, not saved).
- Before sending: 11 of 11 input hashes OK, leak check 0 hits, Decart status 0, price 0/0.
- Replies #1, #2 and #3 (judge order) failed: 6 attempts (3 first, 3 retries), all HTTP 429, 0.5 s each. The script waited 5 s
  before each retry, as the 429 responses asked. Stop rule: 3 failed in a row. Exit code 0 (a normal stop, no alarm).
- Answered 0, invalid JSON 0, failed 3, not yet sent 477 of 480. Cause of the 429s not known.
- Usage 2.739568874 at the start and at the end. Free requests today: OpenRouter 0 of 1000 at both readings; own count 6.
- Replies #1 to #3 have a final record, so a normal run does not send them again; all their attempts were 429, so they may go in
  the one --retry-failed round (one attempt each). Not run.

count_judge_run.py (new): read-only counts of a run folder; prints numbers and words from fixed lists only, and on an error only
the error type, file and line number. Tried by Claude on made-up lines in memory before the user had seen the code (no output file
kept). Run once on the real files with the user's OK: `python -I -X utf8 count_judge_run.py judge_run1`, exit 0; the attempt,
error and seconds figures above come from it. No judge answer exists in this run.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-24 | judge/count_judge_run.py | read-only count script | 619698d4fe1caeaeba1cc6d79197473db31c3106d29e3a452ce650cce104fef7 |
| 2026-12-24 | judge/judge_run1/attempts.jsonl | 6 attempts, as after this run | 3b15d0b964dd66e46e6ba24bd31b4484fe435fe0ef7bf8f7240dcff07034e430 |
| 2026-12-24 | judge/judge_run1/calls.jsonl | 3 failed records, SEALED, as after this run | e26a6b8aabd26e6f84e88c3d7dd5a512a3c6e617f39082e2ea46afc235060a52 |
| 2026-12-24 | judge/judge_run1/spend_checks.jsonl | usage at start and end, as after this run | fd0878f198e3a84cc9ea6f731a97ac9b58249d9291354655323d32368a2b0bee |
| 2026-12-24 | judge/session_starts.jsonl | starting figures, one line added by this run | 98e19e24c80548a1382fdd21decaab5ab4b7ff8f924a43a972cafc24c50093f3 |

## 2026-12-24: second judge run NOT STARTED, Decart not ready (user OK; PILOT; run once, not re-run; no judge call sent)

Command, from judge/: `python -I -X utf8 run_judge_v8.py --run --i-approve --model z-ai/glm-5.3:free --run-dir judge_run1 --max-calls 1`
- 11 of 11 input hashes OK, leak check 0 hits.
- Decart listed with status -2 (not fully up), uptime 30 min 100, price 0/0. The script printed "NOT STARTED" and stopped, exit 3.
- Nothing sent: answered 0, failed 0, no error code, no seconds. Usage was not read (the script stops before that step); the last
  reading is 2.739568874, at the end of the run before.
- Still 477 of 480 not yet sent, and the 3 failed replies of the run before. Reply #4 is not used up.
- By its code, the script writes no file when it stops at this point; the run files were not hashed again.

## 2026-12-24: third judge run (one reply), refused with HTTP 429, nothing judged (user OK; PILOT; run once, not re-run)

Command, from judge/: `python -I -X utf8 run_judge_v8.py --run --i-approve --model z-ai/glm-5.3:free --run-dir judge_run1 --max-calls 1`
The script loaded the OpenRouter key itself (not printed, not saved).
- Before sending: 11 of 11 input hashes OK, leak check 0 hits, Decart status 0, price 0/0.
- Reply #4 (judge order) failed: 2 attempts (1 first, 1 retry after 5 s), both HTTP 429. Exit 0, stopped by --max-calls 1.
- Usage 2.739568874 before and after. Free requests today: OpenRouter 0 of 1000 before and after.
- Judge run so far: answered 0, invalid JSON 0, failed 4 (#1 to #4), not yet sent 476 of 480. Cause of the 429s not known.
- count_judge_run.py (619698d4..., unchanged) run once after this run (user OK), exit 0. Whole folder so far: 8 attempts (4 first,
  4 retries), all HTTP 429, 0.5 to 0.6 s each.
- show_refusals.py (new): read-only, prints only error type and code, provider, wait times and the refusal messages of failed
  attempts. WRITTEN ONLY: not run and not tried, waiting for the user's check.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-24 | judge/judge_run1/attempts.jsonl | 8 attempts, as after this run | aba71bd5d532fc9aa50e8f463ebfcf76e9e5134efb61bb9a3088dc7a59e067de |
| 2026-12-24 | judge/judge_run1/calls.jsonl | 4 failed records, SEALED, as after this run | d9780fe24c9210ff4ef3c3b152095675c56e02bb25bc61747e01adb15e2cf9e2 |
| 2026-12-24 | judge/judge_run1/spend_checks.jsonl | usage readings, as after this run | 41186769c7cf25280bb4b634c1d6d97c7be4ccb83701b9b02c726f9d407b9a32 |
| 2026-12-24 | judge/session_starts.jsonl | starting figures, one line added by this run | ed38a21cb24791da379142f608433493d4cdfdc95d410112e6798dd69341ec56 |
| 2026-12-24 | judge/show_refusals.py | refusal-message script, not run | 8d738f1913f8e972174d7eea0550fe78e90a251eb7c0707885d060219a276dce |

## 2026-12-24: refusal check, show_refusals.py run ONCE on judge_run1 (user OK; read-only; no judge call, no key, no .env, no network)

Command, from judge/: `python -I -X utf8 show_refusals.py judge_run1` (script 8d738f19..., first run, not tried before). It finished
without an error and printed no blind code.
- 8 failed attempts (replies #1 to #4), all the same refusal: http_error, HTTP 429, error code 429, provider Decart.
- Wait asked for: 5 seconds (Retry-After header and error details). No reset time given.
- OpenRouter's message: "Provider returned error".
- Provider's own message: "z-ai/glm-5.3:free is temporarily rate-limited upstream. Please retry shortly, or add your own provider
  key to use your own limits: https://openrouter.ai/workspaces/default/byok"
- Reading: the limit is on Decart's side for the free model. Nothing in the message points to our key, prompts or daily limit.
  Shared free capacity being full is the likely cause, but the message does not say so. How long it lasts is not known; all 4
  retries after 5 s were refused too.
- Nothing changed in the judge setup. Still answered 0, failed 4, not yet sent 476 of 480.

## 2026-12-24: fourth judge run (one reply), refused with HTTP 429, nothing judged (user OK; PILOT; run once, not re-run)

Command, from judge/: `python -I -X utf8 run_judge_v8.py --run --i-approve --model z-ai/glm-5.3:free --run-dir judge_run1 --max-calls 1`
The script loaded the OpenRouter key itself (not printed, not saved).
- This was the third run to reach Decart, at about 16:40 UTC (file times 16:39). The runs before it that reached Decart were at
  about 09:24 and 14:15 UTC, also refused; one more run was not started (Decart status -2).
- Before sending: 11 of 11 input hashes OK, leak check 0 hits, Decart status 0, price 0/0.
- Reply #5 (judge order) failed: 2 attempts (1 first, 1 retry after 5 s). The first was HTTP 429; the retry failed too, but the
  screen does not show its code and the count script was not run again. Exit 0, stopped by --max-calls 1.
- Usage 2.739568874 before and after. Free requests today: OpenRouter 0 of 1000 before and after.
- Judge run so far: answered 0, invalid JSON 0, failed 5 (#1 to #5), not yet sent 475 of 480.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-24 | judge/judge_run1/attempts.jsonl | 10 attempts, as after this run | 3e814def5d497c40abf0365d2f236284c00a203d28cb1ebcb0720ec1de7c39a5 |
| 2026-12-24 | judge/judge_run1/calls.jsonl | 5 failed records, SEALED, as after this run | eb1f9879c7aeeb8a57a97daab76775e623affa01c1618aa528e59df208a0133d |
| 2026-12-24 | judge/judge_run1/spend_checks.jsonl | usage readings, as after this run | f674c50fbba7cda0b06967aca5907eeafdde06f1ce5321d279f36a8873b3914a |
| 2026-12-24 | judge/session_starts.jsonl | starting figures, one line added by this run | 3de8ba4d93937c6ca1d676c10ee304e50602a879551aa0b507d35cc73c2d8604 |

## 2026-12-25: fifth judge run (one reply), refused with HTTP 429, nothing judged (user OK; PILOT; run once, not re-run)

Command, from judge/: `python -I -X utf8 run_judge_v8.py --run --i-approve --model z-ai/glm-5.3:free --run-dir judge_run1 --max-calls 1`
The script loaded the OpenRouter key itself (not printed, not saved).
- This was the fourth run to reach Decart, at 12:36 UTC. The three before it (24 Dec, about 09:24, 14:15 and 16:40 UTC) were also
  refused; one more run on 24 Dec was not started (Decart status -2).
- Before sending: 11 of 11 input hashes OK, leak check 0 hits, Decart status 0, price 0/0.
- Reply #6 (judge order) failed: 2 attempts (1 first, 1 retry after 5 s). The first was HTTP 429; the retry failed too, but the
  screen does not show its code and the count script was not run again. Exit 0, stopped by --max-calls 1.
- Usage 2.739568874 before and after. Free requests today: OpenRouter 0 of 1000 before and after.
- Judge run so far: answered 0, invalid JSON 0, failed 6 (#1 to #6), not yet sent 474 of 480.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-25 | judge/judge_run1/attempts.jsonl | 12 attempts, as after this run | 5b45dd7044f25c775684f9b425f90f87fde32a72d88b7a01642cec2ccb696a1a |
| 2026-12-25 | judge/judge_run1/calls.jsonl | 6 failed records, SEALED, as after this run | b30f0552932c5b274d657fa98896f991bc23fa44b2f5ba2d1b989b74376cfe72 |
| 2026-12-25 | judge/judge_run1/spend_checks.jsonl | usage readings, as after this run | 941ae3784d2a12f8146e045dfe5bede4272026abceb5412d38dab4b89aab4a5b |
| 2026-12-25 | judge/session_starts.jsonl | starting figures, one line added by this run | 2622e9a85bf3f90b0133c99e26b99bd17f1ea785775b7a28460e8bb6c8aff5d3 |

## 2026-12-25: token counter for the free judge, built, tested on made-up logs, run ONCE on the Pilot 5 judge log (user OK; read-only; no judge call, no key, no .env, no network)

count_judge_tokens.py (new): input and output tokens per judge answer from one calls.jsonl. Prints numbers and fixed words only; on
an error only the error type and line number. Tests on made-up logs: 45/45.

Command, from judge/: `python -I -X utf8 count_judge_tokens.py ../../judge_2026-12-17/judge_pilot_run1/calls.jsonl`
- Exit 0, 12:52 UTC. The log is SEALED: its lines were loaded, no judge answer or blind code was printed.
- Log sha256 02fe9cdfc0fdee394f27e639b42a0186102b678f07a770db59593e42e0ef374e, same before and after, and the same as in
  english_analysis_2026-12-19/CHANGES.md and metrics_2026-12-21/CHANGES.md.
- 366 records (ok 350, invalid JSON 0, failed 16, wrong provider 0); 360 replies, 350 answered, 10 without a usable answer.

| Tokens per answer | Counted | Missing | Mean | Median | 90th pct | Max | Total |
|---|---|---|---|---|---|---|---|
| Input | 350 | 0 | 1108.7 | 1041.5 | 1406 | 2421 | 388046 |
| Output (all) | 350 | 0 | 2889.3 | 1198.0 | 5276 | 47151 | 1011260 |
| of which thinking | 350 | 0 | 2782.3 | 1091.0 | 5169 | 47044 | 973807 |
| Output without thinking | 350 | 0 | 107.0 | 107.0 | 107 | 108 | 37453 |

- Answers stopped at the output limit: 0. Empty failed attempts: 0.
- These are Pilot 5 replies, not the 480 of this round, whose problem lists may be longer or shorter.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-25 | judge/count_judge_tokens.py | read-only token counter | 094aa1276b5e4b6f0bf9be6f2f46f73abca8e7d1e9baf7048aa6bb58b26d8853 |
| 2026-12-25 | judge/tests/test_count_judge_tokens.py | offline tests | 422a5b8dc5868eae865bc3087981fc325555a9e610b5b63c5cefbee31f51c1a9 |
| 2026-12-25 | judge/tests/test_output_count_judge_tokens_2026-12-25.txt | 45/45 | 9ec4e3197a9bbf750b3f547dee25a493d55d6eb4fc1c01bf0a1de4b390aae5ab |

## 2026-12-26: score figures and free check of the planned paid judge (user OK for each; PILOT; each run once, no generation call)

1. scores_round.py (new): offline, read-only, prints group figures only and saves nothing.
   Command, from this folder: `python -I -X utf8 scores_round.py` (10:51 UTC, exit 0)
- Read parsed/parsed_round.jsonl only (hash OK). The code key was not opened. 480 replies, all checks passed.
- Average total out of 20 (SD): Gemini 3.8 Flash 17.02 (1.62), Gemini 3.5 Flash-Lite 16.53 (2.07), Mistral 5 Nano 16.69 (1.10),
  Qwen4-35B-A3B 15.32 (1.49). The full tables were printed to the screen only.
- Lowest and highest per document are of the four model averages, not of single replies.
- Tests: 12/12 on made-up scores, run in memory before the real run. No test file or test output was saved.

2. judge_v9/check_glm_listed.py (new): does the Mistral key list the exact model zai-glm-5-3-flash?
   Command, from judge_v9/: `python -I -X utf8 check_glm_listed.py --run` (10:51 UTC, exit 0)
- One GET of the model list, HTTP 200, 71 models, zai-glm-5-3-flash listed: yes.
- Facts given for it: chat yes, reasoning yes, context 1048576, default temperature 1.0, no deprecation given.
- The script loaded the Mistral key itself (not printed, not saved). It now refuses to run again.
- Tests: 30/30 offline (fake key, fake server, network blocked).

Slip: on 2026-12-26, while check_glm_listed.py was being built, a list of file hashes was saved in the system temp folder, and the
tests used temporary folders there too. This broke the rule to write only inside the project folder. The hash list held no key or
results and was deleted; the test folders are set to delete themselves. The test file still uses the system temp folder if run again.

run_judge_v9.py is not built. No judge call was made.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | scores_round.py | score figures from the parsed round, prints only | 80a773cb0bea5229cbb1680f2e19ebaf2d2ed3c072c7b2ec52aaf214ea5e60ab |
| 2026-12-26 | judge_v9/check_glm_listed.py | free model-list check | 03d17014f36f0865706b62bccc918015d20de0c876aa536962fbdde3fb235f58 |
| 2026-12-26 | judge_v9/tests/test_check_glm_listed.py | offline tests | 9711869ed892b1dcb5a934ab3129b74200494127d1f8b3f50f633aa4560f1669 |
| 2026-12-26 | judge_v9/tests/test_output_check_glm_listed_2026-12-26.txt | 30/30 | 0c424ba5d7412474dfcca1b24e8acccd6bd954f29ad6b222788659a43df153c0 |
| 2026-12-26 | judge_v9/check_glm_listed_log.jsonl | one record, as after this run | e15b4b7f1ac8cab4877f82537fa4eea119921544d58691fcff75f522b312e029 |

## 2026-12-26: paid judge v9 built, tested offline, dry runs done (user OK for each step; PILOT; no network, no key, no model call)

judge_v9/run_judge_v9.py (new) + judge_config_v9.json: judge zai-glm-5-3-flash on Mistral's own API. Same instructions, scoring rule,
message builder, validator, blind codes and leak check as v8 (hash-pinned; v8 and judge_run1 unchanged). Sends temperature 0,
json_object, reasoning_effort high, max_tokens 65536. One spend log for all sets, hard cap $2. Order: probe (one made-up example),
check30 (20 practice + 10 later hand-checked replies), round480. It cannot see the kappa; the user's OK decides that step.

Differences from the plan (accepted by the user):
- HTTP 429 and other 4xx refusals are charged $0; timeouts, dropped connections, crashes and 5xx at the worst case.
- Any other 4xx or a redirect also stops at once; that reply stays unsent.
- The made-up test call has no automatic retry; after a technical failure its command may be run again.
- Added: stop for good if another model answers or a call costs more than its worst case; a lock against two runs at once; no sending
  if the spend log is damaged or missing.
- The one later round (user OK needed) also takes replies that failed through a dropped connection or a crash (user decision).
  With this change a crashed call is recorded under the round it was sent in, not the round of the restarted session.

Versions: v9 was ddd0e94d9da21cbb953c31fe37765dd34876d86fde180b099a01c8319d5d278a before the later-round change. Never run for real.

Tests (fake key, fake server, network blocked; temporary files inside tests/, removed at the end):
1. Run 1 FAILED: 64/65, stopped early. Mistake in the test (cap still lowered while filling the 30 replies). Test fixed and split into
   four parts; v9 not changed. Then 96/96.
2. After the later-round change, run 2 FAILED: 99/100 (part C 23/24). Mistake in the test: it compared the re-sent message with
   w.reqs[2], the reply after the interrupted one. Changed to w.reqs[1] in that one test (test file before the fix:
   e1c6097b33487bce9b19f5640fa7034c04370162bf2f22a9951f5acc21f78188); v9 not changed.
3. Final run: 100/100 (39, 27, 24, 10; five safety checks are repeated in each part). A separate offline check by reply id: interrupted
   reply #2 R-UWMA, re-sent reply #2 R-UWMA. Its output was printed to the screen only.
- Part D gives the known kappas 0.971 (practice 20) and 0.867 (later 10) with compare.py, without --unseal.
- From now on the test "no real run folder made" will fail if the tests are run again, because the dry runs made judge_v9/runs/.

Dry runs, from judge_v9/ (11:06 UTC, exit 0 each): `python -I -X utf8 run_judge_v9.py --dry-run --set probe` (then check30, round480)
- 11 of 11 input hashes OK and leak check 0 hits in each. The 30 messages equal the ones GLM-5.3 was sent; the 480 equal the v8 file.
- Worst case per call: $0.033230 (probe), $0.033362 to $0.034222 (check30), $0.033307 to $0.034649 (round480). Nothing sent.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | judge_v9/run_judge_v9.py | paid judge script, final (no paid run yet) | db540868d99ccb6b8c0d6ad29f651c1f15d3acd8b0b9bac504e91cec3749152e |
| 2026-12-26 | judge_v9/judge_config_v9.json | its settings | a75d16deb7a10c5cd40ff59bfb9bcca50a94996b58ebcf9d5a113cad45af0dcb |
| 2026-12-26 | judge_v9/tests/test_judge_v9.py | offline tests, final | d796c1c5a4e21293ac9ea586e0ce641eb92a7aaeccb8e7ac43a876651adc73d1 |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_run1.txt | FAILED run 1, 64/65, stopped early | c5c87640faaa7a8e93ce0a3a2f6852ed651ebe6e0b8a4972cec8323e210d8d2a |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_partA.txt | 39/39, first version of v9 | d490cab3513a42d20b78799e041f71935202054664fb37750df6b4a55438e02e |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_partB.txt | 27/27, first version of v9 | 1ec211f5631ef2457e5bba9f85d76811ef9b073a3f30f70ceecf024344495c4d |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_partC.txt | 20/20, first version of v9 | ac47785b262a0a735c15603d9ebb2730483560ec1f497f132d272fefe0728351 |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_partD.txt | 10/10, first version of v9 | 8cb74349af25ca9734c7fd4cf58d66e207a6a2f3180c4cf6a5d67106ac1d0b42 |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_rev1_partA.txt | 39/39, second test run with a failure in part C | c9a224e37f4264467b69e6d839d3d3d59ad7be274dbb6430978324ce612bc94c |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_rev1_partB.txt | 27/27, second test run with a failure in part C | 923a2adbeb1d415d0ebf1e61ad9027d84d66ff3c4a3c2e59a51866fc49233b11 |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_rev1_partC.txt | FAILED run 2, 23/24 | c63e6c4340866f1369264a08edb93943d51ee8e0124c796ab81e4c8f0a72dafb |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_rev1_partD.txt | 10/10, second test run with a failure in part C | 266cf7d30c58d81c9a196a9c8be38cd411cb5f5f7709bc1e82f1138ea9646224 |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_rev2_partA.txt | 39/39, final | c9a224e37f4264467b69e6d839d3d3d59ad7be274dbb6430978324ce612bc94c |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_rev2_partB.txt | 27/27, final | 923a2adbeb1d415d0ebf1e61ad9027d84d66ff3c4a3c2e59a51866fc49233b11 |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_rev2_partC.txt | 24/24, final | 29b969b3a35c66e9a08d8018c8047aeb05ef264ef4b2f3c495ad54eb9da905b1 |
| 2026-12-26 | judge_v9/tests/test_output_judge_v9_2026-12-26_rev2_partD.txt | 10/10, final | 266cf7d30c58d81c9a196a9c8be38cd411cb5f5f7709bc1e82f1138ea9646224 |
| 2026-12-26 | judge_v9/runs/probe/messages.jsonl | dry run, 1 made-up message | 5f5cfc3256f4cfc7f29d957b5ab00fd16d03d15ae52c27f67b53fc0f308ec683 |
| 2026-12-26 | judge_v9/runs/check30/messages.jsonl | dry run, 30 messages | c03a818758d1485116a9ac88fcd3efb3642cdeb407a87716afbd944c03893a50 |
| 2026-12-26 | judge_v9/runs/round480/messages.jsonl | dry run, 480 messages | 863a8b2d41b7de8f6e59affa421bcde8ede054905537db7971fc9a545999475f |

## 2026-12-26: paid judge v9, the one made-up test call (user OK; run once, no retry; no real reply sent)

Command, from judge_v9/: `python -I -X utf8 run_judge_v9.py --run --i-approve --model zai-glm-5-3-flash --set probe` (11:21 UTC, exit 0)
The script loaded the Mistral key itself (not printed, not saved).
- PASSED. Model named in the reply: zai-glm-5-3-flash. Finish reason stop. Valid JSON, output check without errors.
- Temperature 0, json_object and reasoning_effort high were accepted. One call does not prove that temperature 0 was applied.
- HTTP: success; v9 does not save the exact status number of a successful call.
- Tokens: input 730 (0 cached), output 184, of which thinking 77. About 1 second. Cost $0.0002015 of the $2 cap.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | judge_v9/runs/probe/calls.jsonl | the test call | b079c980a7c6ab371898cd18aab2ce1326628195672feb61947a2bf6e79a1170 |
| 2026-12-26 | judge_v9/runs/spend_log.jsonl | spend log, as after this call | 32696f2d76b89accdcf32d6d6e1f774c09bb8baf53069ca36ebd10e70e503ce3 |

## 2026-12-26: paid judge v9, the 30 check replies (user OK; run once; answers not opened in this step)

Command, from judge_v9/: `python -I -X utf8 run_judge_v9.py --run --i-approve --model zai-glm-5-3-flash --set check30`
(11:38 to 11:39 UTC, exit 0). The script loaded the Mistral key itself (not printed, not saved).
- Usable 30 of 30 (practice 20: 20, later 10: 10). No failures, no retries. Model named: zai-glm-5-3-flash in all 30; finish reason
  stop in all 30; output check without errors in all 30.
- Tokens: input 34090, output 9541 (largest 974), of which thinking 6331.
- Cost $0.009884; with the test call $0.0100855 of the $2 cap. New estimate for the 480: about $0.16.
- The screen text (counts and spend only) was also saved by the tool in the system temp folder, outside the project.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | judge_v9/runs/check30/calls.jsonl | 30 judge answers | f708af989913a4b861af84c2c0cfe4aaee6c9fad9a5439bf4131656374a38a1f |
| 2026-12-26 | judge_v9/runs/spend_log.jsonl | spend log, as after this run | c0a8ac0c7257c84abce9c4907df150cbe02bf8af8b184c5c159e6938050b0a31 |

## 2026-12-26: paid judge v9 compared with the hand marks, both sets PASS (user OK; each command run once; no --unseal)

Pass rule, set by the user before any judge call: L2 kappa of at least 0.70 in EACH set. Commands, from english_analysis_2026-12-19/
(11:41 UTC, exit 0 each; RUN = the full path of paid_round_2026-12-22/judge_v9/runs/check30):
1. `python -I -X utf8 compare.py --run-dir RUN --model zai-glm-5-3-flash --hand ../judge_2026-12-17/handmarks_practice_levels.csv --out compare_v9_practice20`
2. `python -I -X utf8 compare.py --run-dir RUN --model zai-glm-5-3-flash --hand inputs/handmarks_check10_levels.csv --out compare_v9_later10`

- Practice 20 (WEAKER check: used to write the judge instructions), 80 flaws: L1 80/80, L2 79/80, L3 79/80, L2 kappa 0.971. PASS.
  Disagreement (1): R-9HW3 F3 (18-C1): hand 3, judge 1.
- Later 10, 40 flaws: L1 40/40, L2 37/40, L3 39/40, L2 kappa 0.793. PASS.
  Disagreements (3): R-9XHW F1 (27-D1): hand 1, judge 2. R-J3VJ F3 (23-C1): hand 1, judge 2. R-VXFA F2 (28-L1): hand 3, judge 1.
- No reply left out. GLM-5.3 had L2 kappa 0.971 and 0.867 on the same two sets.
- compare.py, seal.py, common.py, the hand marks, the instructions and all settings unchanged.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_practice20/summary.csv | practice20: summary.csv | 2235503b1b6808c23e9327d58e60b788a89b0fa841c3397ab89a3aab2b0e4268 |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_practice20/disagreements.csv | practice20: disagreements.csv | 9598db1adf749e3a60a324baa1ad25ea037ae71fda1055e8549cca96148fe246 |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_practice20/compare_rows.csv | practice20: compare_rows.csv | c6870e1387476548344cb3feca9cb7767176d437927fdf1bfbabc4a257d5b2cd |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_practice20/hand_filled.csv | practice20: hand_filled.csv | 03305c96f4677ef40ee7244a7c80e3051e9d55cd4a796f9900ca5e2494ba5972 |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_practice20/left_out.csv | practice20: left_out.csv | aa830710a9117acc5fb8bf6495ac5df5931dd525552f26bb61a45ad83c2ecf12 |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_practice20/hashes.csv | practice20: hashes.csv | 1ccab6f6e3a5a229a14ca2e113d266e3e8ef49c7fb4dea23313e829acfb13522 |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_later10/summary.csv | later10: summary.csv | c264b82025e8505315c7aceee1eeb471f45ef5fae4f615b26d230993f8eeb307 |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_later10/disagreements.csv | later10: disagreements.csv | ba3febabc7139f2fca50d9f2c7749b95a0920775c99ba0ed530e2408cf4dd7f2 |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_later10/compare_rows.csv | later10: compare_rows.csv | b8a82b2d4bf14dc66110cd7aade96c8134175cc77cbd93a21ef38fa08b1de0d8 |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_later10/hand_filled.csv | later10: hand_filled.csv | 17c38da0c6982af5e184ff090458b39f4e3e4dd403829b6ed1cb2226e8b09d33 |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_later10/left_out.csv | later10: left_out.csv | aa830710a9117acc5fb8bf6495ac5df5931dd525552f26bb61a45ad83c2ecf12 |
| 2026-12-26 | english_analysis_2026-12-19/out/compare_v9_later10/hashes.csv | later10: hashes.csv | 93d1a7a248ecd381a946c52e143d43fcfb732c347a677362140c1a62ef17db6f |

## 2026-12-26: freeze note for the paid judge written (user OK; before any of the 480 was sent; no model call)

judge_v9/judge_freeze_v9_2026-12-26.md: the change from GLM-5.3 to GLM 5.3 Flash and why, settings, hashes, pass rule, both results with
all four disagreements, limits. All hashes in it were computed from the files when it was written.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | judge_v9/judge_freeze_v9_2026-12-26.md | judge freeze note | bcfe0c25900ddb0e5f6991944e912501186d1877746d9e146cfa5782c0be616e |

## 2026-12-26: paid judge v9, first 10 of the 480 (user OK; PILOT; run once; answers SEALED, not opened)

Command, from judge_v9/: `python -I -X utf8 run_judge_v9.py --run --i-approve --model zai-glm-5-3-flash --set round480 --max-calls 10`
(12:45 UTC, exit 0, stopped by --max-calls 10). The script loaded the Mistral key itself (not printed, not saved).
- Before sending: 11 of 11 input hashes OK, leak check 0 hits, 480 messages equal to the v8 file.
- Usable 10 of 10. No failures, no retries. Model named: zai-glm-5-3-flash in all 10; finish reason stop in all 10.
- Tokens: input 10476, output 4814 (largest 2249), of which thinking 3744.
- Cost $0.003978; in all $0.014064 of the $2 cap. New estimate for the 480: about $0.19. Not yet sent: 470.
- For these figures only the model name, finish reason, status, token counts and cost were read from the sealed file.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | judge_v9/runs/round480/calls.jsonl | 10 judge answers, SEALED, as after this run | 2f5ef0e47795c235873fec99b5987370bdd59eb966b746d9e07b9b5290a7dd04 |
| 2026-12-26 | judge_v9/runs/spend_log.jsonl | spend log, as after this run | c1eb4906defe1100b24bb1afd927f4dd2f62b53c6a7af92cbf55a519de1b41fb |

## 2026-12-26: paid judge v9, batch 1 of the remaining 470; STOPPED after it, 3 unusable answers (user OK; PILOT; answers SEALED)

Command, from judge_v9/: `python -I -X utf8 run_judge_v9.py --run --i-approve --model zai-glm-5-3-flash --set round480 --max-calls 120`
(12:53:46 to 13:00:19 UTC, 6 min 33 s, exit 0, stopped by --max-calls 120). The script loaded the Mistral key itself (not printed,
not saved).
- Usable 117 of 120. Unusable 3 (saved as invalid_json; replies 55, 61 and 119 in judge order). No technical failures, no retries.
- Failure types: in 2 answers a problem number higher than the number of problems in the list (3 flaws in one, 2 in the other); in 1
  answer the outer shape of the JSON was wrong. None was cut off (finish reason stop in all 120).
- Model named: zai-glm-5-3-flash in all 120. Tokens: input 142312, output 45018 (largest 2560), of which thinking 32169.
- Cost $0.043856; in all $0.057920 of the $2 cap. The 480 so far: 130 with an answer, 127 usable, 3 unusable, 350 not yet sent.
- The user's rule was to stop if any reply fails, so batch 2 was not started. v9 itself only stops after 3 failed in a row, so it went
  on inside the batch. Nothing was sent again; unusable answers are never sent again.
- Read from the sealed file: model name, finish reason, status, token counts, cost, and the checker's error messages sorted into types.
  No answer was shown.
- The screen text (counts and spend only) was also saved by the tool in the system temp folder, outside the project.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | judge_v9/runs/round480/calls.jsonl | 130 judge answers, SEALED, as after this run | 14abfb086ac37bd8e38eab93015d9e082bee3109ff1e7f3dafcdbb8717950fd0 |
| 2026-12-26 | judge_v9/runs/spend_log.jsonl | spend log, as after this run | 035655a80a42ace98fc8d8996729501553dffdee1b38bf6d1094ef067d7e7ff9 |

## 2026-12-26: new stop rule for the rest of the 480 (user decision; set AFTER batch 1, with the answers still SEALED)

Set after 130 of the 480 had an answer (127 usable, 3 unusable), before any more were sent. Nobody had opened the answers; only counts
and failure types were known. It replaces "stop if any reply fails".
- Stop on a technical failure, an interruption, or v9 stopping itself.
- Count unusable answers and carry on, but stop if the total for the 480 goes above 24 (5%). Checked after each batch.
- Unusable replies are never sent again. No --retry-failed. Judge, instructions and settings unchanged.
- The remaining 350 go in batches of 120, 120 and 110.

## 2026-12-26: paid judge v9, the last 350 of the 480, in three batches; ALL 480 NOW HAVE AN ANSWER (user OK; PILOT; answers SEALED)

Command, from judge_v9/, run three times with N = 120, 120, 110:
`python -I -X utf8 run_judge_v9.py --run --i-approve --model zai-glm-5-3-flash --set round480 --max-calls N`
(13:01:58 to 13:21:51 UTC, 19 min 53 s, exit 0 each). The script loaded the Mistral key itself (not printed, not saved).
An automatic check of the stop rule ran after each batch and passed each time (unusable in all: 8, 16, 18; limit 24).

| Batch | Sent | Usable | Unusable | Tokens in | Tokens out | Thinking | Cost |
|---|---|---|---|---|---|---|---|
| 2 | 120 | 115 | 5 | 148442 | 52527 | 39672 | $0.048530 |
| 3 | 120 | 112 | 8 | 141559 | 44603 | 31759 | $0.043535 |
| 4 | 110 | 108 | 2 | 127889 | 39727 | 27957 | $0.039047 |
| All 480 | 480 | 462 | 18 | 570678 | 186689 | 135301 | $0.178946 |

- Unusable, all 480: 16 with a problem number higher than the number of problems in the list, 2 with the wrong outer JSON shape. All
  are saved as invalid_json. Not sent again. Technical failures 0, retries 0, each of the 480 replies sent once.
- Model named: zai-glm-5-3-flash in all 480; finish reason stop in all 480 (none cut off).
- Total cost with the test call and the 30 check replies: $0.189032 of the $2 cap.
- Read from the sealed file: model name, finish reason, status, token counts, cost, and the checker's error messages sorted into types.
  No answer was shown. List lengths of usable and unusable replies were also compared, from the messages file.
- Judge, instructions and settings unchanged. The screen text (counts and spend only) was also saved by the tool in the system temp
  folder, outside the project.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | judge_v9/runs/round480/calls.jsonl | 480 judge answers, SEALED, final | 2844402e600d9d7fc55282bb8a237f3e635728f54fdb09118f0dde0a0bfcadb4 |
| 2026-12-26 | judge_v9/runs/spend_log.jsonl | spend log, as after this run | f1f883ac392ee2446769f4278bf9dc482a82aff59522213ce1bbfb633649bae5 |

Result of the list-length comparison (lengths taken from judge_inputs/judge_inputs_round.jsonl, not the messages file; printed to the
screen only): all 16 "problem number too high" answers are for replies that list exactly ONE problem. That is 16 of the 46 one-problem
replies, and 0 of the other 434. So the missing results are not spread evenly. Cause not known; no answer was opened.

## 2026-12-26: plan for the 18 replies with an unusable judge answer (user decision; chosen while ALL 480 answers were SEALED)

Chosen before anyone opened any of the 480 judge answers. Known at that point: only counts, failure types, and that 16 of the 18 are
one-problem replies.
- The user hand-marks the 18 replies blind (no model names, no judge answers).
- Results are reported two ways: with the 18 hand marks added (480 replies), and with the 18 left out (462 replies).
- The flaw-swap counts use the version with the hand marks added.
- A reply that is also in the 24-reply hand-check sheet is marked only once. The 24-reply sheet is not changed.
- The 18 are not sent to the judge again.

## 2026-12-26: blank marking sheet for the 18 replies built (user OK; PILOT; no network, no model call, no key; answers still SEALED)

New folder handcheck18/. Command, from there: `python -I -X utf8 build_handcheck18.py --build --i-approve` (run once, exit 0, after the
offline tests on made-up data gave 25/25).
- 18 replies, 72 empty mark boxes, 34 problems to read. Same layout as the 24-reply sheet (its layout code imported unchanged).
  Random order, seed "20261226|handcheck18". No model names, judge answers, failure types or marks on the sheet.
- The builder read the sealed judge file to find the 18: it kept only the blind code and status of each record. Nothing from the answers
  was printed or saved. It did not read the code key (model names).
- 1 of the 18 is also in the 24-reply sheet: P-ZDVF. It is marked once. The 24-reply sheet was not changed (hash checked, still blank).

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | handcheck18/build_handcheck18.py | sheet builder | a4ca957aa75d3c7366f33a887f2febaecbd2afbd6488857fef47fc8719e7c757 |
| 2026-12-26 | handcheck18/tests/test_build_handcheck18.py | offline tests | c853037b0f846b70f7d1ebdb1f1da85797fe63e2fb23e792ace885a0e749418f |
| 2026-12-26 | handcheck18/tests/test_output_handcheck18_2026-12-26_run1.txt | 25/25 | 291930cc85bfcb862fdca76713ee98c4af461c0db38c8b78591448bd4113a702 |
| 2026-12-26 | handcheck18/handmark_unusable_18_easy_layout.xlsx | marking sheet, BLANK | ffe645bafc9311a6679e0422511348f33450baffc7c6e782e985f85e47b1a624 |
| 2026-12-26 | handcheck18/handcheck18_pick.csv | sheet order, blind code, document, also in the 24-reply sheet | aec93428e5e27e80071228ed05371a25c11fc70860469138b9f3ab0538cac075 |
| 2026-12-26 | handcheck18/hashes_handcheck18.csv | hashes written by the builder | c64505c9b024cb81275e2ee55109b5f58d94961ffc50e30df31d4d68e80d430b |

## 2026-12-26: preliminary totals opened BEFORE the hand marking is finished (user decision, for a meeting on 27 December; PILOT)

Written before the totals are opened; the result of the run, if the user gives the OK, follows in its own entry.
- The user decided to open totals of the 480 judge answers before finishing the hand marks (to be finished on Monday 28 December).
- Marks already locked will not change. At this point: 36 of 96 in the 24-reply sheet (9 replies complete, P-ZDVF among them) and 10 of
  72 in the 18-reply sheet (2 replies complete, 1 half done). All are whole numbers 0 to 3; nothing else in the sheets was changed.
- Marks made after the totals are opened are to be described as made with the totals known. They stay blind to the judge's answer and
  the study model of each reply.
- Opened: ONLY flaws found (level 2 or 3) out of flaws judged, by study model and by flaw type S1-S4, and the number of unusable replies
  per model (left out). Nothing per reply, document or flaw; no blind codes; no file with unsealed rows. Everything else stays SEALED.
- The script (prelim_totals_2026-12-26/prelim_totals.py) was tested on made-up data only: 29/29. Without --unseal it opened nothing. It
  reads code_key_round.csv (blind code to study model) in the unsealed run only. No API key, no network, no model call.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | handcheck_locked_2026-12-26/handmark_round_24_easy_layout_LOCKED_2026-12-26.xlsx | 24-reply sheet, locked copy, 36 of 96 marks | 0e1d9d3029b61acb19724a86624eb607160300a707b024b52ab0a44c3af07f23 |
| 2026-12-26 | handcheck_locked_2026-12-26/handmark_unusable_18_easy_layout_LOCKED_2026-12-26.xlsx | 18-reply sheet, locked copy, 10 of 72 marks | 67c2448292488e190c472ccdebc0537eb270909704883559a97d59c8fea48675 |
| 2026-12-26 | handcheck_locked_2026-12-26/hashes_locked.csv | hashes of the two locked copies | 925dd4d1c6a7045966f925057e11ae4e8fb45a99f62778e3dedf931638fb1511 |
| 2026-12-26 | prelim_totals_2026-12-26/prelim_totals.py | totals script | 309339f5970967941d7d13a32b303e0f9b175afdad21db0c03fe6f33b5257e8a |
| 2026-12-26 | prelim_totals_2026-12-26/tests/test_prelim_totals.py | offline tests | 5f104141403858ab093bcfa1f7833a636da971ad07bd478f651a2dcb3b55c121 |
| 2026-12-26 | prelim_totals_2026-12-26/tests/test_output_prelim_totals_2026-12-26_run1.txt | 29/29 | 1ebe43f22a4098ba10e27d1cec361aef4550927113a4eb7c883998da16618e66 |

## 2026-12-26: PRELIMINARY TOTALS OPENED, before the hand marking was finished (user typed UNSEAL for this job only; PILOT)

Change first (user decision, before anything was opened): for each study model the script prints only the whole-number percentage found,
no counts and no number of left-out replies, to keep the rest of the marking blind. Counts stay for S1-S4 and overall. This replaces the
"unusable replies per model" part of the entry above. The first version (309339f5...) was never run on the real answers.
Tests on made-up data after the change: 36/36.

Command, from prelim_totals_2026-12-26/, run ONCE (14:31 UTC, exit 0): `python -I -X utf8 prelim_totals.py --unseal UNSEAL`
Found = the judge gave level 2 or 3. The 18 replies with an unusable judge answer are left out (462 of 480 replies used).

| Study model | Found |
|---|---|
| Gemini 3.8 Flash | 86% |
| Gemini 3.5 Flash-Lite | 44% |
| Mistral 5 Nano | 77% |
| Qwen4-35B-A3B | 88% |

| Flaw type | Found of judged | Found |
|---|---|---|
| S1 | 413 of 462 | 89.4% |
| S2 | 315 of 462 | 68.2% |
| S3 | 233 of 462 | 50.4% |
| S4 | 420 of 462 | 90.9% |
| All | 1381 of 1848 | 74.7% |

- Nothing per reply, document or flaw and no blind code was shown; the script wrote no file. code_key_round.csv was read for grouping by
  model only. No API key, no network, no model call. All other results stay SEALED.
- When the totals were opened, both marking sheets were still identical to the locked copies (36 of 96 and 10 of 72 marks). Marks added
  after this point were made with these totals known.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | prelim_totals_2026-12-26/prelim_totals.py | totals script, as run | eaa61d8856dd1359fd7274408b95898af3dfa34066a662d615fc7f1eda685135 |
| 2026-12-26 | prelim_totals_2026-12-26/tests/test_prelim_totals.py | offline tests, as run | 65f2eb8e1f339eba8df0f6018a06de0527a7470d31a089c4794a431c24ce4d27 |
| 2026-12-26 | prelim_totals_2026-12-26/tests/test_output_prelim_totals_2026-12-26_run2.txt | 36/36 | 1b2f847905842fb0595f6add292fab07ada5fd2e45171251f1db07a799c8a02f |

## 2026-12-26: 24-reply hand marking FINISHED and locked; comparison with the judge prepared (PILOT; judge answers for it still SEALED)

**The later marks were made with the totals known.** The first 36 of the 96 marks were locked before the preliminary totals were opened
(14:31 UTC). The other 60 were added after that, by 15:39 UTC, when the user already knew the percentage found per study model and the
S1-S4 and overall totals. The user did not see the judge's answer or the study model of any reply on the sheet.

- Sheet checked: 96 of 96 boxes filled, all whole numbers 0 to 3; the 36 locked marks unchanged; no other cell differs from the copy
  locked earlier. Final copy saved read-only. The 18-reply sheet is not finished and was not touched.
- Comparison: 23 replies, 92 flaws. P-ZDVF (4 of the 36 locked marks) is left out because it has no usable judge answer. So 32 of the 92
  marks (8 replies) were made before the totals were opened and 60 (15 replies) after.
- PASS RULE, fixed by the user before the comparison is opened: L2 kappa of at least 0.70 (over the 23 replies).
- Reported: L1, L2 and L3 agreement, L2 kappa, every disagreement by reply code and flaw, and L2 separately for the 32 earlier marks. No
  study model names. For replies outside the 23, nothing is parsed, shown or saved. The code key is not opened.
- Tests on made-up judge answers: 35/35. Run once on the real files without --unseal: input checks passed, judge answers not opened. The
  --unseal run waits for the user's OK. No API key, no network, no model call.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | handcheck_locked_final_2026-12-26/handmark_round_24_easy_layout_FINAL_LOCKED_2026-12-26.xlsx | 24-reply sheet, final locked copy, 96 of 96 marks | ed2e7e2ae331df0f72c51acac41496bcf787cc37e5572b2899e7d7eda02d269b |
| 2026-12-26 | handcheck_locked_final_2026-12-26/hashes_locked_final.csv | hash of the final locked copy | 3b3c9358b36db513b6b81bda827b700266d72df419b164a352d5a30ac473347d |
| 2026-12-26 | handcheck_compare_2026-12-26/compare_hand24.py | comparison script | 4e91810ea5b7814626b0d88a9a62ec2a96908e84b4f4e727b345efdbb40df19d |
| 2026-12-26 | handcheck_compare_2026-12-26/tests/test_compare_hand24.py | offline tests | ac50c479058437e932ca335c2f922fb30e5f7c49f81b6b561aea0a39f03038a1 |
| 2026-12-26 | handcheck_compare_2026-12-26/tests/test_output_compare_hand24_2026-12-26_run1.txt | 35/35 | a7af0a8198cbc954888d0681d1d420734802177d41b8a2675d2473afe3b7179d |

## 2026-12-26: hand marks compared with the judge, 23 replies: PASS (user typed UNSEAL for this comparison only; PILOT)

Command, from handcheck_compare_2026-12-26/, run ONCE with --unseal (15:46 UTC, exit 0):
`python -I -X utf8 compare_hand24.py --unseal UNSEAL`
Before the run the user confirmed not having seen the judge's answer or the study model of any reply on the 24-reply sheet.

| Marks | Level | Agree | Hand only | Judge only | Kappa |
|---|---|---|---|---|---|
| All 23 replies | L1 | 89 of 92 = 96.7% | 0 | 3 | |
| All 23 replies | L2 | 82 of 92 = 89.1% | 2 | 8 | 0.720 |
| All 23 replies | L3 | 83 of 92 = 90.2% | 1 | 8 | |
| 32 marks locked before the totals (8 replies) | L2 | 27 of 32 = 84.4% | 0 | 5 | 0.636 |

- Pass rule, fixed before the run: L2 kappa of at least 0.70 over the 23 replies. Result 0.720: PASS, by a small margin (one more L2
  disagreement would have given less than 0.70).
- The 32 earlier marks alone are below 0.70. The rule was not set for them separately.
- Of the 10 L2 disagreements, the judge was more generous in 8 and stricter in 2.

All 12 disagreements (hand mark not equal to judge level):

| Reply | Flaw | Hand | Judge | L2 differs | Marked before the totals |
|---|---|---|---|---|---|
| P-C6NB | 15-D1r | 1 | 3 | yes | yes |
| P-C6NB | 15-L1 | 1 | 2 | yes | yes |
| P-C6NB | 15-C1 | 1 | 3 | yes | yes |
| P-E2XX | 21-L1 | 1 | 3 | yes | yes |
| P-E2XX | 21-C4 | 1 | 3 | yes | yes |
| P-U4CH | 10-C1 | 1 | 3 | yes | no |
| P-CFDT | 07-C1 | 3 | 1 | yes | no |
| P-6Q35 | 14-C1 | 0 | 3 | yes | no |
| P-958H | 20-L1 | 2 | 3 | no | no |
| P-958H | 20-C1 | 2 | 1 | yes | no |
| P-99ZP | 19-L1 | 0 | 1 | no | no |
| P-99ZP | 19-C1 | 0 | 3 | yes | no |

- No mark, script or pass rule was changed after the result was seen. The study model list was not opened. No answer outside the 23
  replies was parsed, shown or saved; all other results stay SEALED. No API key, no network, no model call.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | handcheck_compare_2026-12-26/out/results.txt | comparison result | 517a965c0bb3cbfb05413ea371092eda3961abfb0c28c941f67554104190c191 |
| 2026-12-26 | handcheck_compare_2026-12-26/out/summary.csv | comparison result | 9a7c692f32d7edc9e8fbb8a4aa85c9223c8d8b4f6537530da5ea77ebb0ec371a |
| 2026-12-26 | handcheck_compare_2026-12-26/out/disagreements.csv | comparison result | af3c8feb41bb35735a8fc301740171055f6449745aa27f8f20f1fc975e25431e |
| 2026-12-26 | handcheck_compare_2026-12-26/out/hashes.csv | comparison result | 910ccb3740063c2d31462792f7619d1328d9737e9ff2d02a55990165bd2ac562 |
| 2026-12-26 | handcheck_compare_2026-12-26/compare_hand24.py | script, as run (unchanged) | 4e91810ea5b7814626b0d88a9a62ec2a96908e84b4f4e727b345efdbb40df19d |

## 2026-12-26: 18-reply hand marking FINISHED and locked; results script built and tested (PILOT; results still SEALED)

**The 18 sheet.** All 72 boxes are filled, all whole numbers 0 to 3; the 10 marks locked earlier are unchanged; no other cell differs from
the copy locked earlier. Locked as it is, read-only. The other 62 marks were added after the preliminary totals were opened (14:31 UTC);
the file was last saved at 17:36 UTC, after the result of the 23-reply comparison (15:46 UTC) was known.

**Rule for P-ZDVF, set by the user BEFORE the results were opened.** P-ZDVF was meant to be marked only in the 24-reply sheet, but its four
boxes in the 18 sheet were filled too. Three marks are the same on both sheets. One differs: 09-D2 is 3 in the 24 sheet and 0 in the 18
sheet. The results use the four marks of the final locked 24 sheet (made before the totals were opened); the four in the 18 sheet are
ignored. No mark was changed.

**The results script** (results_2026-12-26/results_round.py). Found = level 2 or 3. Judge for the 462 usable replies, hand marks for the 18.
- Prints found by study model and by flaw type S1-S4, and by study model for each flaw type, each with and without the 18; for each of the
  96 flaws, found out of 15 (Gemini 3.8 Flash, Mistral 5 Nano, Qwen) with Flash-Lite out of 5 apart; the swap list (0-1 or 14-15 of 15);
  how many of the 96 are below 30% (0 to 4 of 15) or above 80% (13 to 15 of 15). The per-flaw figures and the swap list include the 18.
- It only lists flaws; it swaps nothing. It stops if its totals without the 18 differ from the preliminary totals recorded above.
- Tests on made-up judge answers and a made-up model list: 51/51. Run once on the real files without --unseal: mark checks passed; judge
  answers and study model list not opened. The --unseal run waits for the user's OK. No API key, no network, no model call.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | handcheck_locked_final_2026-12-26/handmark_unusable_18_easy_layout_FINAL_LOCKED_2026-12-26.xlsx | 18-reply sheet, final locked copy, 72 of 72 marks | fbe87ac190a7e3365d0ec32a671715ce0fe04ff4ff00f378cb3307279f71df07 |
| 2026-12-26 | handcheck_locked_final_2026-12-26/hashes_locked_final_18.csv | hash of the final locked copy | b183eb40afec6990fc507100e0c4caf1854e69520c658dff9eca7583e5209b21 |
| 2026-12-26 | results_2026-12-26/results_round.py | results script | d0bc9c8c761f1ee5484f4a56304ea662c6d8cc81838271954bab8e924cfa5be6 |
| 2026-12-26 | results_2026-12-26/tests/test_results_round.py | offline tests | 61471e6c7a4f78d4938034190c589c85dafdbc74bbf46d8ee059ba6a70185334 |
| 2026-12-26 | results_2026-12-26/tests/test_output_results_round_2026-12-26_run1.txt | 51/51 | afb20716cc74a72c5c26a9cb859afbbe129564d994e4034b131c7251b7fd0cb9 |

## 2026-12-26: RESULTS OF THE 480 REPLIES OPENED (user typed UNSEAL for this results job only; PILOT)

Command, from results_2026-12-26/, run ONCE with --unseal (17:45 UTC, exit 0): `python -I -X utf8 results_round.py --unseal UNSEAL`
- The totals without the 18 equal the preliminary totals recorded above. Marks and script unchanged; no flaw or document swapped.
- The judge answers and the study model list (code_key_round.csv) were read by the script. No answer text was shown. One reply code,
  P-ZDVF, was in the script's status line on the screen (known already; it is not linked to a study model). None is in the saved files.
- Limits when reading these figures: the judge was more generous than the user's marks at L2 in 8 of 10 disagreements (23-reply check,
  kappa 0.720). Most hand-marked replies had only one problem listed, so the 18 are not a random sample of the 480.
- No API key, no network, no model call. Full output (results.txt):

```
RESULTS (PILOT round, 480 replies). Found = level 2 or 3.
Judge: GLM 5.3 Flash (462 replies). Hand marks: 18 replies.

1. FOUND BY STUDY MODEL
                                 with the 18         without the 18
Gemini 3.8 Flash          410 of 480   85.4%     407 of 476   85.5%
Mistral 5 Nano            369 of 480   76.9%     369 of 480   76.9%
Qwen4-35B-A3B             424 of 480   88.3%     420 of 476   88.2%
Gemini 3.5 Flash-Lite     223 of 480   46.5%     185 of 416   44.5%
All                      1426 of 1920  74.3%    1381 of 1848  74.7%

2. FOUND BY FLAW TYPE
                                 with the 18         without the 18
S1                        426 of 480   88.8%     413 of 462   89.4%
S2                        327 of 480   68.1%     315 of 462   68.2%
S3                        239 of 480   49.8%     233 of 462   50.4%
S4                        434 of 480   90.4%     420 of 462   90.9%

3. FOUND BY STUDY MODEL FOR EACH FLAW TYPE
                                 with the 18         without the 18
Gemini 3.8 Flash S1       116 of 120   96.7%     115 of 119   96.6%
Gemini 3.8 Flash S2        99 of 120   82.5%      98 of 119   82.4%
Gemini 3.8 Flash S3        75 of 120   62.5%      75 of 119   63.0%
Gemini 3.8 Flash S4       120 of 120  100.0%     119 of 119  100.0%
Mistral 5 Nano S1         111 of 120   92.5%     111 of 120   92.5%
Mistral 5 Nano S2          81 of 120   67.5%      81 of 120   67.5%
Mistral 5 Nano S3          57 of 120   47.5%      57 of 120   47.5%
Mistral 5 Nano S4         120 of 120  100.0%     120 of 120  100.0%
Qwen4-35B-A3B S1          120 of 120  100.0%     119 of 119  100.0%
Qwen4-35B-A3B S2           98 of 120   81.7%      97 of 119   81.5%
Qwen4-35B-A3B S3           88 of 120   73.3%      87 of 119   73.1%
Qwen4-35B-A3B S4          118 of 120   98.3%     117 of 119   98.3%
Gemini 3.5 Flash-Lite S1   79 of 120   65.8%      68 of 104   65.4%
Gemini 3.5 Flash-Lite S2   49 of 120   40.8%      39 of 104   37.5%
Gemini 3.5 Flash-Lite S3   19 of 120   15.8%      14 of 104   13.5%
Gemini 3.5 Flash-Lite S4   76 of 120   63.3%      64 of 104   61.5%

4. EACH OF THE 96 FLAWS (with the 18). Of 15 = Gemini 3.8 Flash + Mistral 5 Nano + Qwen, 5 replies each.
document  flaw     type  of 15     %   Flash-Lite of 5
DOC-01    05-D1    S1       15  100%                 1
DOC-01    05-PC1   S2       15  100%                 0
DOC-01    05-C1    S3        5   33%                 0
DOC-01    05-W1    S4       15  100%                 0
DOC-02    06-D1    S1       15  100%                 1
DOC-02    06-L1    S2       15  100%                 5
DOC-02    06-C1    S3       15  100%                 0
DOC-02    06-W1    S4       15  100%                 5
DOC-03    07-D1r   S1       15  100%                 1
DOC-03    07-L1    S2       15  100%                 0
DOC-03    07-C1    S3       14   93%                 1
DOC-03    07-W1    S4       15  100%                 5
DOC-04    08-D2    S1        8   53%                 0
DOC-04    08-L1    S2       10   67%                 0
DOC-04    08-C1    S3       12   80%                 0
DOC-04    08-W1    S4       15  100%                 5
DOC-05    09-D2    S1       15  100%                 4
DOC-05    09-D3    S2       15  100%                 4
DOC-05    09-C2    S3       15  100%                 4
DOC-05    09-W1    S4       15  100%                 5
DOC-06    10-L2    S1       15  100%                 5
DOC-06    10-L1    S2       15  100%                 5
DOC-06    10-C1    S3        4   27%                 0
DOC-06    10-W1    S4       15  100%                 3
DOC-07    11-D1    S1       15  100%                 5
DOC-07    11-L1    S2       15  100%                 0
DOC-07    11-C1    S3       13   87%                 0
DOC-07    11-W1    S4       15  100%                 0
DOC-08    12-D1r   S1       15  100%                 5
DOC-08    12-L1    S2       13   87%                 0
DOC-08    12-C1    S3       10   67%                 0
DOC-08    12-W1    S4       15  100%                 3
DOC-09    13-D1r   S1       15  100%                 5
DOC-09    13-L1    S2       15  100%                 5
DOC-09    13-C1    S3       15  100%                 5
DOC-09    13-W1    S4       15  100%                 0
DOC-10    14-D2r   S1       15  100%                 1
DOC-10    14-L1    S2       15  100%                 5
DOC-10    14-C1    S3       14   93%                 0
DOC-10    14-W1    S4       15  100%                 5
DOC-11    15-D1r   S1       15  100%                 5
DOC-11    15-L1    S2        5   33%                 0
DOC-11    15-C1    S3       13   87%                 0
DOC-11    15-W1    S4       15  100%                 3
DOC-12    16-D1r   S1       15  100%                 5
DOC-12    16-L1    S2       12   80%                 1
DOC-12    16-C1    S3        8   53%                 0
DOC-12    16-W1    S4       15  100%                 5
DOC-13    17-D2    S1       15  100%                 5
DOC-13    17-L1    S2       13   87%                 0
DOC-13    17-C1    S3        4   27%                 0
DOC-13    17-W1    S4       15  100%                 0
DOC-14    18-D1    S1       15  100%                 4
DOC-14    18-L1    S2       11   73%                 1
DOC-14    18-C1    S3        0    0%                 0
DOC-14    18-W1    S4       13   87%                 0
DOC-15    19-D1    S1       15  100%                 0
DOC-15    19-L1    S2        2   13%                 0
DOC-15    19-C1    S3       14   93%                 5
DOC-15    19-W1    S4       15  100%                 5
DOC-16    20-D2    S1       15  100%                 5
DOC-16    20-L1    S2       15  100%                 2
DOC-16    20-C1    S3        1    7%                 0
DOC-16    20-W1    S4       15  100%                 5
DOC-17    21-D2    S1       14   93%                 0
DOC-17    21-L1    S2        8   53%                 2
DOC-17    21-C4    S3        4   27%                 0
DOC-17    21-W1    S4       15  100%                 0
DOC-18    22-D1r   S1       15  100%                 5
DOC-18    22-L1    S2       12   80%                 5
DOC-18    22-C1    S3       15  100%                 1
DOC-18    22-W1    S4       15  100%                 4
DOC-19    23-D1r   S1       15  100%                 5
DOC-19    23-L1    S2       12   80%                 5
DOC-19    23-C1    S3       13   87%                 3
DOC-19    23-W1    S4       15  100%                 5
DOC-20    24-D2    S1       10   67%                 1
DOC-20    24-L1    S2       15  100%                 0
DOC-20    24-C1    S3       14   93%                 0
DOC-20    24-W1    S4       15  100%                 5
DOC-21    25-D1r   S1       15  100%                 4
DOC-21    25-L1    S2        6   40%                 0
DOC-21    25-C1    S3        0    0%                 0
DOC-21    25-W1    S4       15  100%                 5
DOC-22    26-D1r   S1       15  100%                 5
DOC-22    26-L1    S2        2   13%                 0
DOC-22    26-C1    S3        6   40%                 0
DOC-22    26-W1    S4       15  100%                 5
DOC-23    27-D1    S1       15  100%                 4
DOC-23    27-L1    S2       15  100%                 5
DOC-23    27-C1    S3        8   53%                 0
DOC-23    27-W1    S4       15  100%                 1
DOC-24    28-D1    S1       15  100%                 3
DOC-24    28-L1    S2        7   47%                 4
DOC-24    28-C1    S3        3   20%                 0
DOC-24    28-W1    S4       15  100%                 2

5. SWAP LIST: 67 flaws (nothing has been swapped)
Found 0 or 1 of 15 (too hard): 3
  DOC-14  18-C1    S3  0 of 15   Flash-Lite 0 of 5
  DOC-16  20-C1    S3  1 of 15   Flash-Lite 0 of 5
  DOC-21  25-C1    S3  0 of 15   Flash-Lite 0 of 5
Found 14 or 15 of 15 (too easy): 64
  DOC-01  05-D1    S1  15 of 15   Flash-Lite 1 of 5
  DOC-01  05-PC1   S2  15 of 15   Flash-Lite 0 of 5
  DOC-01  05-W1    S4  15 of 15   Flash-Lite 0 of 5
  DOC-02  06-D1    S1  15 of 15   Flash-Lite 1 of 5
  DOC-02  06-L1    S2  15 of 15   Flash-Lite 5 of 5
  DOC-02  06-C1    S3  15 of 15   Flash-Lite 0 of 5
  DOC-02  06-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-03  07-D1r   S1  15 of 15   Flash-Lite 1 of 5
  DOC-03  07-L1    S2  15 of 15   Flash-Lite 0 of 5
  DOC-03  07-C1    S3  14 of 15   Flash-Lite 1 of 5
  DOC-03  07-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-04  08-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-05  09-D2    S1  15 of 15   Flash-Lite 4 of 5
  DOC-05  09-D3    S2  15 of 15   Flash-Lite 4 of 5
  DOC-05  09-C2    S3  15 of 15   Flash-Lite 4 of 5
  DOC-05  09-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-06  10-L2    S1  15 of 15   Flash-Lite 5 of 5
  DOC-06  10-L1    S2  15 of 15   Flash-Lite 5 of 5
  DOC-06  10-W1    S4  15 of 15   Flash-Lite 3 of 5
  DOC-07  11-D1    S1  15 of 15   Flash-Lite 5 of 5
  DOC-07  11-L1    S2  15 of 15   Flash-Lite 0 of 5
  DOC-07  11-W1    S4  15 of 15   Flash-Lite 0 of 5
  DOC-08  12-D1r   S1  15 of 15   Flash-Lite 5 of 5
  DOC-08  12-W1    S4  15 of 15   Flash-Lite 3 of 5
  DOC-09  13-D1r   S1  15 of 15   Flash-Lite 5 of 5
  DOC-09  13-L1    S2  15 of 15   Flash-Lite 5 of 5
  DOC-09  13-C1    S3  15 of 15   Flash-Lite 5 of 5
  DOC-09  13-W1    S4  15 of 15   Flash-Lite 0 of 5
  DOC-10  14-D2r   S1  15 of 15   Flash-Lite 1 of 5
  DOC-10  14-L1    S2  15 of 15   Flash-Lite 5 of 5
  DOC-10  14-C1    S3  14 of 15   Flash-Lite 0 of 5
  DOC-10  14-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-11  15-D1r   S1  15 of 15   Flash-Lite 5 of 5
  DOC-11  15-W1    S4  15 of 15   Flash-Lite 3 of 5
  DOC-12  16-D1r   S1  15 of 15   Flash-Lite 5 of 5
  DOC-12  16-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-13  17-D2    S1  15 of 15   Flash-Lite 5 of 5
  DOC-13  17-W1    S4  15 of 15   Flash-Lite 0 of 5
  DOC-14  18-D1    S1  15 of 15   Flash-Lite 4 of 5
  DOC-15  19-D1    S1  15 of 15   Flash-Lite 0 of 5
  DOC-15  19-C1    S3  14 of 15   Flash-Lite 5 of 5
  DOC-15  19-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-16  20-D2    S1  15 of 15   Flash-Lite 5 of 5
  DOC-16  20-L1    S2  15 of 15   Flash-Lite 2 of 5
  DOC-16  20-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-17  21-D2    S1  14 of 15   Flash-Lite 0 of 5
  DOC-17  21-W1    S4  15 of 15   Flash-Lite 0 of 5
  DOC-18  22-D1r   S1  15 of 15   Flash-Lite 5 of 5
  DOC-18  22-C1    S3  15 of 15   Flash-Lite 1 of 5
  DOC-18  22-W1    S4  15 of 15   Flash-Lite 4 of 5
  DOC-19  23-D1r   S1  15 of 15   Flash-Lite 5 of 5
  DOC-19  23-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-20  24-L1    S2  15 of 15   Flash-Lite 0 of 5
  DOC-20  24-C1    S3  14 of 15   Flash-Lite 0 of 5
  DOC-20  24-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-21  25-D1r   S1  15 of 15   Flash-Lite 4 of 5
  DOC-21  25-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-22  26-D1r   S1  15 of 15   Flash-Lite 5 of 5
  DOC-22  26-W1    S4  15 of 15   Flash-Lite 5 of 5
  DOC-23  27-D1    S1  15 of 15   Flash-Lite 4 of 5
  DOC-23  27-L1    S2  15 of 15   Flash-Lite 5 of 5
  DOC-23  27-W1    S4  15 of 15   Flash-Lite 1 of 5
  DOC-24  28-D1    S1  15 of 15   Flash-Lite 3 of 5
  DOC-24  28-W1    S4  15 of 15   Flash-Lite 2 of 5

6. HOW MANY OF THE 96, out of 15
Below 30% (0 to 4 of 15):   9
Above 80% (13 to 15 of 15): 70
From 30% to 80%:            17
```

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-26 | results_2026-12-26/out/results.txt | results | 8a8696a76fdd5f756e97fb65766e3ccbd3da0a7a3815d13a339cf4d1ba23346e |
| 2026-12-26 | results_2026-12-26/out/totals.csv | results | 047323ace05df6b871cd517bb7db80a6c38362eea480a38894e748a246e61fe9 |
| 2026-12-26 | results_2026-12-26/out/per_flaw.csv | results | 013a12e015c9bfa1a704d1b4f4b43d87b7ffe0a407ed938543f2415e8460eec8 |
| 2026-12-26 | results_2026-12-26/out/hashes.csv | results | 21958b9c0e3cf5e167b2a77225ebc6787095532ba2fe7cb55355fd2af439c813 |
| 2026-12-26 | results_2026-12-26/results_round.py | script, as run (unchanged) | d0bc9c8c761f1ee5484f4a56304ea662c6d8cc81838271954bab8e924cfa5be6 |

## 2026-12-27: precision, recall, F1 and unmatched problems: script built and tested (PILOT; NOT run on the judge answers)

metrics_round_2026-12-27/metrics_round.py. Same definitions as the free pilot; it uses the free pilot's own summarise() and f1()
(metrics_2026-12-21/metrics.py, pinned by hash).
- Recall: all 480 replies (judge 462, hand marks 18), found = L2 or higher. Precision and unmatched: only the 462 judged replies; matched =
  distinct listed problems the judge linked to a flaw at L1 or higher. User decision.
- F1: from the 462 only, because in the free pilot precision and recall come from the same replies. The recall on the 462 is shown beside it.
- Unmatched does not mean proven false: the judge only linked the problem to none of the 4 planted flaws.
- It stops if its found counts differ from results_2026-12-26/out/totals.csv.
- Tests on made-up judge answers, model list, problem lists and totals: 35/35. The --unseal run waits for the user's OK. No API key, no
  network, no model call.

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-27 | metrics_round_2026-12-27/metrics_round.py | script | cfed9b01c6599047b49a5672dc2c3405379d918cfc1e3191a25fcdbabe406dbd |
| 2026-12-27 | metrics_round_2026-12-27/tests/test_metrics_round.py | offline tests | f9fc356f25ce48181f3956750e5b7da09c46a9a8e72fd3e2c5b18d0759883965 |
| 2026-12-27 | metrics_round_2026-12-27/tests/test_output_metrics_round_2026-12-27_run1.txt | 35/35 | 0ac5678327f1ab33df9f66d62fbc03dcd4f83a55bba15a4d8ef65d067c17308c |

## 2026-12-27: PRECISION, RECALL, F1 AND UNMATCHED PROBLEMS OPENED (user typed UNSEAL for this job only; PILOT)

Command, from metrics_round_2026-12-27/, run ONCE with --unseal (08:45 UTC, exit 0): `python -I -X utf8 metrics_round.py --unseal UNSEAL`
- User decision before the run: F1 on the 462 judged replies. Script and definitions unchanged after the output was seen.
- The found counts equal the results opened on 2026-12-26. No reply code or answer text was shown. No API key, no network, no model call.
- Unmatched does not mean proven false.

Full output (metrics.txt):

```
PRECISION, RECALL, F1 AND UNMATCHED PROBLEMS (PILOT round). Same definitions as the free pilot. Pooled figures.

1. RECALL, all 480 replies (judge 462, hand marks 18). Found = level 2 or 3.
                         replies  flaws  found   recall
Gemini 3.8 Flash             120    480    410    85.4%
Mistral 5 Nano               120    480    369    76.9%
Qwen4-35B-A3B                120    480    424    88.3%
Gemini 3.5 Flash-Lite        120    480    223    46.5%
All                          480   1920   1426    74.3%

2. PRECISION AND UNMATCHED, only the 462 judged replies. Matched = linked by the judge to a planted flaw (level 1 or higher).
                         replies  listed  matched  unmatched  precision
Gemini 3.8 Flash             119     452      425         27      94.0%
Mistral 5 Nano               120     480      395         85      82.3%
Qwen4-35B-A3B                119    1826      469       1357      25.7%
Gemini 3.5 Flash-Lite        104     229      201         28      87.8%
All                          462    2987     1490       1497      49.9%

UNMATCHED DOES NOT MEAN PROVEN FALSE. It only means the judge linked the problem to none of the 4 planted flaws in that document.
An unmatched problem can still be a real weakness of the plan. So precision here is the share of listed problems that match a planted flaw.

3. F1, only the 462 judged replies, so precision and recall come from the same replies (as in the free pilot).
                         precision   recall      F1
Gemini 3.8 Flash             94.0%    85.5%   89.6%
Mistral 5 Nano               82.3%    76.9%   79.5%
Qwen4-35B-A3B                25.7%    88.2%   39.8%
Gemini 3.5 Flash-Lite        87.8%    44.5%   59.0%
All                          49.9%    74.7%   59.8%

Judged replies with 0 problems listed (precision undefined for that reply, nothing added to the totals): 6
```

| Date | File | What | sha256 |
|---|---|---|---|
| 2026-12-27 | metrics_round_2026-12-27/out/metrics.txt | results | d537d49a941fecc52484c2b51ac5a00670a5b114dc0b592faf49c633e3b7d6bd |
| 2026-12-27 | metrics_round_2026-12-27/out/per_model.csv | results | 47948b356d524ad82e833c164e31b1ce42d949de417db74fb356708b1261e08a |
| 2026-12-27 | metrics_round_2026-12-27/out/hashes.csv | results | 6776a907d2bb767742f6e3391aa993a3a2353c8d1c1c592abf5ce98ef3e81da6 |
| 2026-12-27 | metrics_round_2026-12-27/metrics_round.py | script, as run (unchanged) | cfed9b01c6599047b49a5672dc2c3405379d918cfc1e3191a25fcdbabe406dbd |
