# Freeze record: English pilot (Pilot 5)

Written 2026-12-15 by `make_record.py` in this folder. **This is a record only. The freeze has NOT been declared.**
No model calls or network were used and `.env` was not read. Every hash below was checked against the live files twice, before and after writing, and nothing changed.

## 1. Files

| What | SHA-256 | Size (bytes) | Full path |
|---|---|---|---|
| Prompt | `c1c9d8cca6365190c794bb91d85a74701698d6ecddccd750fba99b9308238110` | 2698 | `d:\Documents\UNI-Year 5\Research_Proj_Code\corpus_main\study_config\prompt_v2.txt` |
| Marking scheme | `70eed6ed253edf0b4068fdbbbaaff0264183de6d76c891338f295343d75a6ca8` | 1910 | `d:\Documents\UNI-Year 5\Research_Proj_Code\corpus_main\study_config\marking_scheme_v2.txt` |
| Answer key | `f20201b521c315b147d5b0509a962798627cc901802ae56c17faca8b4ec3d19a` | 75664 | `d:\Documents\UNI-Year 5\Research_Proj_Code\corpus_main\flaw_build\answer_key_study.json` |
| Answer key hash file | `bd0ea4f90a53bde509f633f7b9f5a44ffcc5c948404a6ce41d7b6d47f1100d32` | 66 | `d:\Documents\UNI-Year 5\Research_Proj_Code\corpus_main\flaw_build\answer_key_study.sha256` |
| Runner | `f4722ac72a1e764167fe136141a17b50cc2f928e74ccef3a662b217f4ef44d43` | 45752 | `d:\Documents\UNI-Year 5\Research_Proj_Code\pilot5_english_free\run_pilot.py` |
| Reply parser | `1a751f010c88be71ffb914d8d7e20022255989c683180f657cb7701ac71779fe` | 11878 | `d:\Documents\UNI-Year 5\Research_Proj_Code\pilot5_english_free\parse_reply.py` |
| Run settings | `07f9e17c83b0b7786748b4a30ec47279e1995d0e353e1f5c006366ca8e7b5534` | 2482 | `d:\Documents\UNI-Year 5\Research_Proj_Code\pilot5_english_free\run_config.json` |
| Gemini rate limits | `74182a923b4a03838b1f6cd68d8c0338920ef5f155ca92d4cd730f864fce7e04` | 527 | `d:\Documents\UNI-Year 5\Research_Proj_Code\pilot5_english_free\rate_limits.json` |
| Run order | `29c5438d102150513cdf5b5fa081ab2433e243076ee39815bb4dd6bc2bb3fdd7` | 38863 | `d:\Documents\UNI-Year 5\Research_Proj_Code\pilot5_english_free\run_order.json` |
| Prompt builder | `59eb6dc319bbefa68232c06d99edc8dd3695df9a547689782973b8d585313b80` | 3902 | `d:\Documents\UNI-Year 5\Research_Proj_Code\corpus_main\study_config\build_prompt.py` |
| Prompt checker (dated copy) | `172fb4f0fd778930d2cbdfd51d7ed66b089f4f6ca8a1a967491a7df92841fc91` | 3143 | `d:\Documents\UNI-Year 5\Research_Proj_Code\names_check_2026-12-15\check_prompts.py` |
| 24-prompt hash list | `cc2c5f7a9913d3eb31d5d6fab9dca72f7a63609b62a79847bc0067f527b34b99` | 6523 | `d:\Documents\UNI-Year 5\Research_Proj_Code\corpus_main\flaw_build\prompt_hashes_2026-12-15.csv` |
| Gemma screen script | `9570a47518ec3925433c4ff0836b0bec368236cb1a8ebf2dcfca1b2e6c8d7973` | 9101 | `d:\Documents\UNI-Year 5\Research_Proj_Code\gemma_screen_2026-12-14\screen.py` |
| Gemma screen: 11 rows | `fcd521d2ec2343522e702b5d5ae78e0ec060fe66f0c76358b229020ae8443dae` | 3564 | `d:\Documents\UNI-Year 5\Research_Proj_Code\gemma_screen_2026-12-14\screen_results.csv` |
| Gemma screen: 21-C4 checks | `9e148e65e7ca08fe165b84f8acf0a6e76cac74531f29be4c8cb7a4049268f906` | 622 | `d:\Documents\UNI-Year 5\Research_Proj_Code\gemma_screen_2026-12-14\doc17_s3_candidate_checks.csv` |
| Gemma screen: BUS-21 sentence counts | `2709f6fb832974dec11fbce17d23523a0fc6a7c1b6332769dc79bd1b727964d2` | 5306 | `d:\Documents\UNI-Year 5\Research_Proj_Code\gemma_screen_2026-12-14\bus21_sentence_flags.csv` |

## 2. The 24 flawed documents and their prompts

The prompt for each document is built at run time by build_prompt.py from prompt_v2.txt plus the document (CRLF turned into LF in the prompt only). The prompt hashes are the bytes build_prompt.py prints, and they are the same as `d:\Documents\UNI-Year 5\Research_Proj_Code\corpus_main\flaw_build\prompt_hashes_2026-12-15.csv`.

| Doc | Document SHA-256 | Prompt SHA-256 | Prompt bytes |
|---|---|---|---|
| DOC-01 | `ca32275e916667595ca2e6f7cbb5aa7bd0202f90f356bd114aaffd354ba67d5c` | `f490187ab8b445157726cd2cca5cea2de15469d311f5db88c3d0132eac813d7a` | 7827 |
| DOC-02 | `b1a8ab6c006d428c216a7d5a4f9d492eac5a1946e960c1bab4e204ca8970dd39` | `f1d49186a116b517b42d678d248889e6dd00397eff3d40a867f2cfb8fc88ae42` | 7489 |
| DOC-03 | `412acca8765926097458e30135ce8526cf3b094774fb0127a105890d0bda289e` | `cf5c15f93f6d076146c462348b9828cefdc0d55dc6c12b6c634c2ed0fd70ba14` | 7704 |
| DOC-04 | `946db7e045c67720e3249d3cdf3a649598441676147ac3c9e61a5b0cae21ba4d` | `a44dd8a86548b70ce8dbce944ae811a355db7f997c0f9ae742738a6265f68aed` | 7742 |
| DOC-05 | `42cbab90b05b421f646530c64f190340b87e2b6bc0d3d43aaaada386f9a2a06c` | `b4405adef0b4c03e2066f3fd9b6f7e5c983bce504f5b8339cddbb70fe0412c15` | 7655 |
| DOC-06 | `9c955f0cefe50503fc4f74a7106178bf4027a30fe9aa9151cfafdd4be1ed4841` | `70727337862680a65fa924d12d64009b6778085e499279eedd75f379bd5b720d` | 7742 |
| DOC-07 | `cb8c699727b02e9cb3d7b4421832c043cb7c0b5c14d3fa5e6814122a808afced` | `17d12115ff1783125522b22bce47459068d60ce52e9fc4a73833b4bb2cb78b3d` | 7683 |
| DOC-08 | `4d921c83ff48aa2c84562d3ec7646ab9f4ae396dbdb8dd371b794cba9785a586` | `42dff3ed867de3c543a13b0b57c503786bdbbc17179ea65d64b863f4b4f48c92` | 8036 |
| DOC-09 | `0b928036136cf004bbd167f8159d07c73345fa39e545e6f99ffeaba1b4f67e96` | `0b8fcafb42cddfcf5766badd8fed99a809074e7b6affd13305cc7b9eb18e24a2` | 7577 |
| DOC-10 | `1904ec4eb3c41ad5a70f034aa557db34cfd021b6a3dcf1d30b122c5b3938c14a` | `d877b1b11103a73861cf5e39dae4bb8597368ddf3426fe53642f05838829f1e8` | 7615 |
| DOC-11 | `560e47644900b0b581c12fe445d722328ddf618eb9100a04c7b4d808c7c666a9` | `a6277d7599b669830856ad694fdcc2fe0cf4653a9b88157e97b6383107ddaca0` | 7542 |
| DOC-12 | `b78c23d2369ffab856f34bf44d5c6073304642cdeb0663abffaa01a7332ef286` | `a7836213982e7c843757de9034c529638f580fc6148181a9d27d078f45218807` | 7600 |
| DOC-13 | `ae0eb1c56ab71f2a0ef36a02e7e033f16f99cf12cd6aa2a8f69d3e2ae31aa755` | `cae0e372e7cc2cf1db048227d324eb4c4e5f90b1d9dc662279620718bb2551fa` | 7630 |
| DOC-14 | `83a09790c6e459bc3524e9ef2b7829a70085dc9f0dc7b4fd7c29a072f6d68795` | `89103f1f56e8f7d9661ceb60838c664bbfbfe9463fc445bce1a1a2786f0c50af` | 7453 |
| DOC-15 | `b2d9051cdfed6d1f918b40bd3cc732129af21f33e69d49a6dcdfa1cffe73cb2e` | `7f1509090ff619392e2e6a5cd9d7518b9d34658fa692f798e9e32f060e7acaee` | 7822 |
| DOC-16 | `b5df3d33e097248a47517c9c416e013da04838e7ad775791857a0ecbbfac0722` | `4956fc124c1ad6496ae9869d892c154aeb2bf94aab137bcce5b6d55b2030f52e` | 7802 |
| DOC-17 | `e3930824f66794992bc018381197a5a284121cffd9c15c9aed4804496b9e242d` | `c665a7b457d1a29bcd0fe22334046a9c3c6fb539f0e78da2355d2c28c8895743` | 7650 |
| DOC-18 | `30ed43a2e0af309aef10a79bb0d7888680b2e9219374e6ff0cc7c6f64fe30838` | `f9406fc5af71d58e9eab93846fa8fa9e64b2ae9ec48031be96437f230f4a6657` | 7636 |
| DOC-19 | `5d0b53bd400f4106b98ba9eb6726990763a340bf1aa9fc605f3517a0277fd59b` | `b8d970ce2de8d130ff7d51455ab33acac404cf8fae31cc94f8db6c8f5de51469` | 7592 |
| DOC-20 | `f5af76b4e2e0a0fd47c0c08f688fd5810ebf67ca4362b78fc77d4d2765b70f8a` | `a92fde5a6e2a4929421915da4281ebac72827f4711895244034a7b8c7bc5d819` | 7770 |
| DOC-21 | `6b0077ba83df880415b9b3f70667d84d05335c54371ded7c336cb4e8622af83b` | `6f8dac9cf5a0096cccb1d91b87708ca0b349bda03936d81e01201a6dba66be8c` | 7854 |
| DOC-22 | `de2e7df2273bb40dc4091f090a7efbe49ac3ed2fe3750d99cd4e052ad218f8f4` | `e66803a418e78c78d9bb69c41bb52d0e1a1c0106340e70351bc77f1f5a710eb3` | 7524 |
| DOC-23 | `6fa432cce5823ff421d3bd9b325c06eec89dfb23632b62a8439e9d3ce44e8a15` | `6151772e000962063680f8306380da73655052d709996377c280cfb62258e1a3` | 7848 |
| DOC-24 | `f4de51e62292223b32c07ad41c8cac9dbdf93a88482873d6ba8a98a553204819` | `9a0659a2fcf2aac66c30d7777dfde37cc54a82f8b8bac62d42b5389230b684f9` | 7724 |

Document folder: `d:\Documents\UNI-Year 5\Research_Proj_Code\corpus_main\flaw_build\flawed\DOC-xx\document.txt`. DOC-17's prompt is `c665a7b457d1a29bcd0fe22334046a9c3c6fb539f0e78da2355d2c28c8895743`, built after 21-C4 was installed.

## 3. Models (from run_config.json)

| Model ID | Served by | Pinning | Max output tokens | Calls at once |
|---|---|---|---|---|
| `gemini-3.5-flash-lite` | Google AI Studio (Gemini API) | none (direct) | 65,536 | 1 |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | OpenRouter | provider order [nvidia] (Nvidia), allow_fallbacks false | 65,536 | 2 |
| `meta/muse-ember-1.1:free` | OpenRouter | provider order [meta] (Meta), allow_fallbacks false | 131,072 | 3 |

## 4. Run settings

- **Replies:** 5 per document and model.
- **Model settings:** defaults. The request sends only the prompt as one user message and the max output tokens, plus provider pinning on OpenRouter. No temperature, top-p, top-k, seed or thinking setting is sent.
- **Rate limits, Gemini:** 12 a minute and 450 a day (from rate_limits.json; AI Studio shows 15 and 500).
- **Rate limits, OpenRouter:** 18 a minute and 1,000 a day, for both OpenRouter models together. Every attempt counts, and a day means any rolling 24 hours.
- **Spend:** must stay 0. OpenRouter spend is read before the run, every 25 OpenRouter calls, and at the end. If it is above 0 or has gone up, everything stops for good (ALARM_STOP.json).
- **Answer key:** its hash is checked at the start and before every call against run_config.json. If it differs, everything stops for good.
- **Other runner settings (run_config.json):** request timeout 1800 s; retry pause 20 s; at most 8 rate-limit waits per call; a model is stopped after 3 failed calls in a row.

## 5. Call plan

- **360 calls:** 24 documents × 3 models × 5 replies.
- **Order:** fixed in run_order.json. Seed **4097292053**, made 2026-12-14T14:02:56+00:00, method: random.Random(seed).shuffle over doc x model x replica (docs, models in run_config order, replicas 1..5). I recomputed the order from the seed and it matches the file.
- **First call:** DOC-14, nvidia/nemotron-3-ultra-550b-a55b:free, reply 3.

## 6. Gemma screen (no calls; 5 saved gemma-4-31b-it clean reviews; 2+/5 fails)

- **10 S1 rewrites:** site 0/5 and anchor 0/5 for each. They are 07-D1r, 12-D1r, 13-D1r, 14-D2r, 15-D1r, 16-D1r, 22-D1r, 23-D1r, 25-D1r and 26-D1r.
- **21-C4 (DOC-17, S3; replaces 21-C3, which failed with its site at 4/5):** site 0/5 and anchor 0/5, and all 14 checks pass.
- **Files:** `d:\Documents\UNI-Year 5\Research_Proj_Code\gemma_screen_2026-12-14` (hashes in section 1).
