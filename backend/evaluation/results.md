# Evaluation results

- Date: 2026-12-01
- Answers: `offline`
- Embeddings: `hashing`
- Data: 5 synthetic PDFs and 43 questions

| Group | Questions | Recall@1 | Recall@3 | Recall@5 | MRR@5 | Citation accuracy | Correctly cited answers | Correctly declined |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 11 | 0.955 | 1.000 | 1.000 | 1.000 | 1.000 | 0.545 | n/a |
| greek | 8 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.750 | n/a |
| paraphrase | 3 | 0.667 | 0.667 | 0.667 | 0.667 | n/a | 0.000 | n/a |
| cross-language | 4 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | n/a |
| unanswerable | 6 | n/a | n/a | n/a | n/a | n/a | n/a | 1.000 |
| held-out | 11 | 1.000 | 1.000 | 1.000 | 1.000 | 0.625 | 0.714 | 0.250 |
| all | 43 | 0.833 | 0.848 | 0.848 | 0.848 | 0.850 | 0.515 | 0.700 |

Correct page citations: 17 of 20.

- Recall and MRR use the pages of the top five chunks, before the similarity limit. Unanswerable questions are not included.
- Citation accuracy is the share of cited pages that match the labels. It includes wrong citations for unanswerable questions, but it does not check every claim in an answer.
- Correctly cited answers is the share of answerable questions with at least one correct page citation. Unlike citation accuracy, it counts missed answers.

The offline word-match limit was changed after the first run. The held-out questions were added afterwards and were not used for tuning. See results-before-tuning.md for the first run.

This is a small dataset written for this project. The results do not show how the app would perform on real documents.
