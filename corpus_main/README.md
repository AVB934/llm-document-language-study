# corpus_main: the documents and the planted flaws

BUS-05 to BUS-28 are the clean documents. With flaws planted, they are called DOC-01 to DOC-24, in the same order.
BUS-01 to BUS-04 are older pilot documents and are not among the 24.

## Start with these

| Place | What it holds |
|---|---|
| `manual/` | The 24 clean documents, one folder each, with facts, hooks and audit |
| `flaw_build/flawed/` | The 24 documents with 4 planted flaws each. The study models read these |
| `flaw_build/answer_key_study.json` | The answer key: all 96 flaws |
| `flaw_build/doc_name_map.csv` | Which DOC name belongs to which BUS name |
| `study_config/` | Prompt v2 and marking scheme |

## Records of how the clean documents were made

| Place | What it holds |
|---|---|
| `raw/`, `provenance.csv` | The parts of the company filings that were used, and where they come from |
| `drafts/`, `facts/`, `hooks/` | Saved drafts, their figures, and the places where a flaw could be planted ("hooks") |
| `audit/`, `existing/`, `clean_audit.csv`, `clean_review.csv` | Checks of the clean documents, and weak points they already had |
| `writer_log.jsonl` | One line per saved version. It names the model that wrote it |
| `tools/` | Small helper scripts, flaw candidates and decisions |

## Older pilot material

`answer_key_main.*`, `candidates/`, `calibration_*.json`, `final/`, `final_sets.json` and `verification*.csv` come from the older flaw
steps in `document_builder.ipynb`. They are not the answer key of the 24 documents. `calls/` holds saved model replies from the
building and checking steps.
