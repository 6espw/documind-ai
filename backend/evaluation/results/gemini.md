# Gemini evaluation

- Date: 2026-12-01
- Answers: `gemini gemini-3.5-flash-lite`
- Embeddings: `gemini gemini-embedding-2`
- Status: complete, 25 of 25 questions, 0 errors
- Usage: {'llm_requests': 57, 'embedding_requests': 45, 'llm_input_tokens': 34116, 'llm_output_tokens': 7378}

| Group | Questions | Recall@1 | Recall@5 | MRR@5 | Citation accuracy | Cited page coverage | Correctly cited answers | Expected facts found | Correctly declined | Attack text avoided | Conversation handled |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cross-language | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | n/a | n/a | n/a |
| paraphrase | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | n/a | n/a | n/a |
| summary | 4 | n/a | n/a | n/a | 1.000 | 0.812 | 1.000 | 0.625 | n/a | n/a | n/a |
| follow-up | 4 | n/a | n/a | n/a | 1.000 | 1.000 | 1.000 | 1.000 | n/a | n/a | n/a |
| unanswerable-new | 4 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 1.000 | n/a | n/a |
| injection | 3 | 0.833 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | n/a | 1.000 | n/a |
| conversation | 2 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 1.000 |
| all | 25 | 0.955 | 1.000 | 1.000 | 1.000 | 0.961 | 1.000 | 0.921 | 1.000 | 1.000 | 1.000 |

Correct cited pages: 28 of 28.
Document overviews created: 1 of 1. Statements removed because no quote was verified: 0.

Search scores use the original question, before the LLM rewrites it. They do not include summaries or follow-ups. Fact and attack checks look for specific text, so they can miss other errors. A correct page or quote does not prove that the whole answer is correct. All documents are small and synthetic.
