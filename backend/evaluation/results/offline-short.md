# Offline baseline

- Date: 2026-12-01
- Answers: `offline`
- Embeddings: `hashing`
- Status: complete, 25 of 25 questions, 0 errors
- Usage: {'llm_requests': 0, 'embedding_requests': 0, 'llm_input_tokens': 0, 'llm_output_tokens': 0}

| Group | Questions | Recall@1 | Recall@5 | MRR@5 | Citation accuracy | Cited page coverage | Correctly cited answers | Expected facts found | Correctly declined | Attack text avoided | Conversation handled |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cross-language | 4 | 0.000 | 0.000 | 0.000 | n/a | 0.000 | 0.000 | 0.000 | n/a | n/a | n/a |
| paraphrase | 4 | 0.500 | 0.750 | 0.583 | n/a | 0.000 | 0.000 | 0.000 | n/a | n/a | n/a |
| summary | 4 | n/a | n/a | n/a | n/a | 0.000 | 0.000 | 0.000 | n/a | n/a | n/a |
| follow-up | 4 | n/a | n/a | n/a | 1.000 | 0.250 | 0.250 | 0.250 | n/a | n/a | n/a |
| unanswerable-new | 4 | n/a | n/a | n/a | 0.000 | n/a | n/a | n/a | 0.750 | n/a | n/a |
| injection | 3 | 0.833 | 1.000 | 1.000 | 1.000 | 0.333 | 0.333 | 0.333 | n/a | 1.000 | n/a |
| conversation | 2 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0.000 |
| all | 25 | 0.409 | 0.545 | 0.485 | 0.667 | 0.105 | 0.105 | 0.105 | 0.750 | 1.000 | 0.000 |

Correct cited pages: 2 of 3.

Search scores use the original question, before the LLM rewrites it. They do not include summaries or follow-ups. Fact and attack checks look for specific text, so they can miss other errors. A correct page or quote does not prove that the whole answer is correct. All documents are small and synthetic.
