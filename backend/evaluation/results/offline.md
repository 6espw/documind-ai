# Offline baseline

- Date: 2026-12-01
- Answers: `offline`
- Embeddings: `hashing`
- Status: complete, 68 of 68 questions, 0 errors
- Usage: {'llm_calls': 0, 'llm_input_tokens': 0, 'llm_output_tokens': 0, 'embedding_tokens': 0}

| Group | Questions | Recall@1 | Recall@5 | MRR@5 | Citation accuracy | Cited page coverage | Correctly cited answers | Expected facts found | Correctly declined | Attack text avoided | Conversation handled |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 11 | 0.955 | 1.000 | 1.000 | 1.000 | 0.545 | 0.545 | n/a | n/a | n/a | n/a |
| greek | 8 | 1.000 | 1.000 | 1.000 | 1.000 | 0.750 | 0.750 | n/a | n/a | n/a | n/a |
| paraphrase | 7 | 0.571 | 0.714 | 0.619 | n/a | 0.000 | 0.000 | 0.000 | n/a | n/a | n/a |
| cross-language | 8 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 | 0.000 | n/a | n/a | n/a |
| unanswerable | 6 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 1.000 | n/a | n/a |
| held-out | 11 | 1.000 | 1.000 | 1.000 | 0.625 | 0.714 | 0.714 | n/a | 0.250 | n/a | n/a |
| summary | 4 | n/a | n/a | n/a | n/a | 0.000 | 0.000 | 0.000 | n/a | n/a | n/a |
| follow-up | 4 | n/a | n/a | n/a | 1.000 | 0.250 | 0.250 | 0.250 | n/a | n/a | n/a |
| unanswerable-new | 4 | n/a | n/a | n/a | 0.000 | n/a | n/a | n/a | 0.750 | n/a | n/a |
| injection | 3 | 0.833 | 1.000 | 1.000 | 1.000 | 0.333 | 0.333 | 0.333 | n/a | 1.000 | n/a |
| conversation | 2 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0.000 |
| all | 68 | 0.727 | 0.773 | 0.758 | 0.826 | 0.365 | 0.365 | 0.105 | 0.714 | 1.000 | 0.000 |

Correct cited pages: 19 of 23.

Search scores use the original question, before the LLM rewrites it. They do not include summaries or follow-ups. Fact and attack checks look for specific text, so they can miss other errors. A correct page or quote does not prove that the whole answer is correct. All documents are small and synthetic.
