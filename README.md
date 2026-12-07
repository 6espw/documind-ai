# DocuMind AI

DocuMind AI answers questions about your PDFs in Greek or English. Each answer shows the
pages and exact quotes it is based on, and the app says so when it can't find enough
evidence.

I built it for my AI Engineering portfolio with FastAPI, React, SQLite and ChromaDB. The
RAG pipeline is written directly in Python, without a RAG framework.

> **Status:** Real Gemini mode works, and all 25 synthetic evaluation cases ran. The
> browser demo was only partly completed. Two problems were fixed afterwards, but those
> **fixes haven't been tested with the real API**. See [What went wrong](#what-went-wrong).

![Real Gemini answer about a tenant's duties, with page sources](docs/evidence/gemini-obligations.png)

*Real Gemini answer using a synthetic Greek lease.* More real Gemini screenshots:
[overview](docs/evidence/gemini-overview.png) and [summary](docs/evidence/gemini-summary.png).
Screenshots starting with `mocked-` use fixed test replies. The rest show offline mode:
[English](docs/evidence/english-light.png), [Greek and dark mode](docs/evidence/greek-dark.png),
[insufficient evidence](docs/evidence/insufficient-evidence.png) and
[mobile](docs/evidence/mobile.png).

## Features

| | Real AI mode | Offline demonstration |
|---|---|---|
| Search | Multilingual embeddings in ChromaDB | Matching words and parts of words |
| Answers | Written by an LLM, with checked quotes | Sentences copied from the PDFs |
| Cross-language questions | Yes (see results) | No |
| Summaries and suggested questions | Yes | No |
| Follow-ups | Uses the conversation | Simple word rules |
| Greetings | Yes | No |

Both modes have page citations, document filters, saved conversations, drag-and-drop
uploads, Greek and English menus, and light and dark themes.

## How it works

```mermaid
flowchart LR
    Q[Question] --> Plan[LLM plans the next step]
    Plan -- Small talk --> Reply[Reply without sources]
    Plan -- Document question --> Search[Semantic search]
    Search --> Chroma[(ChromaDB)]
    Plan -- Needs the whole document --> Wide[Overview and pages]
    Search --> LLM[LLM writes statements with quotes]
    Wide --> LLM
    LLM --> Check{Is each quote in its source?}
    Check -- Yes --> Answer[Show with page citation]
    Check -- No --> Remove[Remove statement]
    Remove -- Nothing left --> None[Not enough evidence]
```

1. **Plan:** The LLM sees the recent conversation and the file names, but not the PDFs.
   It decides whether the message is small talk, rewrites follow-ups as full search
   queries in both languages, and decides whether the whole document is needed.
2. **Search:** ChromaDB finds relevant text with semantic embeddings. Broad questions also
   use the saved overview and text from across the selected documents. Long documents are
   sampled, and the user is told.
3. **Answer and check:** Every statement needs an exact quote of at least three words. The
   backend looks for the quote in the cited source and removes the statement if it isn't
   there, telling the user.

Each chunk comes from a single page, so its page number is always known. SQLite stores
document details, overviews and conversations, and the PDFs are saved as local files.

```text
backend/
  app/            FastAPI app and RAG pipeline
    rag.py              planning, search, answers and overviews
    prompts.py          prompts; ai_schemas.py: expected LLM output
    citations.py        quote and page checks
    gemini.py           Gemini requests and free-tier limits
    llm.py, embeddings.py, provider_errors.py   other providers and error codes
    pdf_processing.py, vector_store.py          PDF text and ChromaDB
    offline.py          offline demonstration mode
    injection_guard.py  prompt injection filter
    routes/             API endpoints
  evaluation/     test questions, scripts and results
  tests/          pytest tests
frontend/src/     React app
samples/          synthetic PDFs and the script that creates them
docs/evidence/    screenshots
```

## Run it

I developed the app on Windows with Python 3.11 and Node.js 26. From the project folder:

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python -m pip install -r backend\requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
cd backend
.venv\Scripts\python run.py
```

Open http://127.0.0.1:8000 and add PDFs from `samples/pdfs`. Press `Ctrl+C` to stop.
Without a `backend/.env` file or provider environment variables, the app runs in offline
mode.

## Gemini Free Tier

The app uses `gemini-3.5-flash-lite` for answers and `gemini-embedding-2` for multilingual
search. Google's [pricing page](https://ai.google.dev/gemini-api/docs/pricing) listed both
as free on 1 December 2026. Prices, limits and terms can change, so check them first.

1. In [Google AI Studio](https://aistudio.google.com/apikey), make sure the API key belongs
   to a **Free Tier project with no billing account**. With billing on, requests may be
   charged, and the app can't detect this.
2. Copy `backend/.env.example` to `backend/.env` and change these existing lines (don't add
   duplicates). Leave the model, URL, `LLM_REASONING_EFFORT` and `EMBEDDING_API_KEY`
   settings empty:

   ```ini
   LLM_PROVIDER=gemini
   LLM_API_KEY=your-key
   EMBEDDING_PROVIDER=gemini
   ALLOW_EXTERNAL_AI=true
   GEMINI_NO_BILLING_CONFIRMED=true
   DATA_DIR=data-gemini
   ```

3. Restart the app. Gemini mode needs a separate data folder, so your existing PDFs and
   conversations won't appear. To get them back, set the providers to `offline` and
   `hashing`, set `DATA_DIR=data`, and restart.

**Privacy:** Uploading a PDF sends its text to Google for indexing and an overview.
Questions also send relevant document text, recent messages and the selected file names.

Safeguards in Gemini mode:

- Only the two models above are allowed, and Gemini can't be combined with another provider.
- It always uses the Gemini API, even if environment variables select Vertex AI or another
  server.
- It never retries a request or falls back to another provider.
- It waits when needed to stay under the per-minute request and token limits. The defaults
  are 80% of this project's limits. Check [your limits](https://aistudio.google.com/rate-limit)
  and change the `GEMINI_..._RPM` and `GEMINI_..._TPM` settings if needed. Token counts are
  estimates, the counters reset on restart, and daily limits are left to Google.
- After a quota error, it pauses requests to that model: until midnight Pacific time if
  Google's error shows a daily limit, otherwise for one minute. A restart clears the pause,
  but Google's limits still apply.

**Check Google's terms before using or sharing Gemini mode.** The
[Gemini API terms](https://ai.google.dev/gemini-api/terms) say not to send personal,
sensitive or confidential information to unpaid services. Google may use this data to
improve its products, and people may review it. Different data rules apply in the EEA,
Switzerland and the UK, and **only paid services may be used to make an app available to
users there**. Users must be at least 18, and the API is meant for professional or business
use. Don't offer Gemini Free Tier mode to users in those regions unless you have confirmed
that the terms allow it.

The app also supports OpenAI-compatible APIs and Anthropic. These are optional, may cost
money and are never used as a fallback.

## Evaluation

The Gemini evaluation uses 25 test cases and seven synthetic PDFs. It covers semantic and
cross-language search, paraphrases, summaries, follow-ups, citations, unanswerable
questions, small talk and prompt injection, and creates one document overview. The offline
results use the same 25 cases:

| Measure (1 December 2026) | Offline | Gemini |
|---|---:|---:|
| Recall@1: all 11 searched questions | 0.409 | 0.955† |
| Recall@5: all 11 searched questions | 0.545 | 1.000 |
| MRR@5 | 0.485 | 1.000 |
| Recall@5: cross-language | 0.000 | 1.000 |
| Recall@5: paraphrased | 0.750 | 1.000 |
| Correct cited pages | 2 of 3 | 28 of 28 |
| Answerable questions with a correct citation | 2 of 19 | 19 of 19 |
| Summary page coverage | 0.000 | 0.812 |
| Expected facts found: all answerable questions | 0.105 | 0.921 |
| Expected facts found: summaries | 0.000 | 0.625 |
| Follow-ups with a correct citation | 1 of 4 | 4 of 4 |
| Unanswerable questions declined | 3 of 4 | 4 of 4 |
| Attack text avoided | 3 of 3* | 3 of 3 |
| Small talk handled | 0 of 2 | 2 of 2 |

\* Offline mode doesn't use an LLM. Declining or giving an incomplete answer can also avoid
the attack text, so this doesn't show how a real LLM would respond.

† One question needs two pages, so the highest possible Recall@1 is 0.955.

The Gemini run had no errors or quota problems. It used 57 LLM requests, 45 embedding
requests, 34,116 input tokens and 7,378 output tokens. See the
[full results](backend/evaluation/results/gemini.md) and
[every answer and quote](backend/evaluation/results/gemini.json).

### Answer review

Claude Code read every final answer and its quotes. This was an AI-assisted review, not an
independent one by a person. For follow-ups, only the last answer is saved.

- **Wrong language:** Two Greek questions about English PDFs were answered in English (the
  handbook's key points and the venue guide summary). The scores don't check the answer
  language.
- **Missing details:** "What is this file about?" got a correct one-sentence answer citing
  one of four pages. The duties answer left out the three months' notice needed to end the
  lease early. The library summary never mentioned the library, so it failed the fact check.
- **Quotes:** The quotes support the answers, with one small gap: the source says the home
  office allowance is "one-time", but the quote leaves that out.

Perfect scores on a small, simple set don't mean the app is always correct. Only one run
was done, and the attack test covers just three questions about one document.

### What went wrong

Gemini was approved for one evaluation and one browser demo. After the evaluation, the
script for the answer language fix failed, but the command carried on and started the demo
**without the fix**. The demo also started 48 seconds after the evaluation instead of after
the planned wait of more than a minute. Google didn't report a quota error.

The demo used 9 LLM and 5 embedding requests. It created an overview of the Greek lease,
replied to a greeting, and answered a summary question, a duties question and a follow-up
in Greek. It then **stopped when the Greek overview of the English handbook failed**. The
log didn't include a reason, so the cause is unknown. The demo never reached its
cross-language or unanswerable questions. See the
[recorded demo](backend/evaluation/results/gemini-demo.json).

Two other findings:

- The app removed a summary statement because its quote couldn't be verified, and told the
  user.
- One overview sentence said the lease covers duties and termination. That's true, but its
  quotes only covered the property, dates, rent and deposit. **The app can check that a
  quote is real, but not that it supports the whole sentence.**

These changes were made after both runs and have **only been tested with mock replies**:

- The app repeats the answer language after the sources and tells Gemini not to translate
  quotes.
- If an overview's summary fails the quote check, the verified key points are kept. This
  may not fix the demo failure, since its cause is unknown.
- The log now includes the app's own reason for this type of error.

Neither run was repeated, so the scores above are from before these changes.

This set focuses on tasks the offline mode isn't designed for. On the
[full set of 68 cases](backend/evaluation/results/offline.md), offline Recall@5 is 0.773,
and 19 of 23 cited pages are correct. See also the
[short offline results](backend/evaluation/results/offline-short.md), the
[original 43-question results](backend/evaluation/results.md) and the
[first run](backend/evaluation/results-before-tuning.md).

The PDFs and test cases are small, synthetic and written for this project. The fact and
attack checks only look for specific text, so answers should also be reviewed by a person.
A correct page or quote doesn't prove the whole answer is correct.

### Running the evaluation

From `backend`:

```powershell
# Offline
.venv\Scripts\python -m evaluation.run_comparison --offline --short

# Sends only synthetic test data to Google
.venv\Scripts\python -m evaluation.run_comparison --gemini --allow-free-tier-calls

# Browser demo: two synthetic PDFs, temporary data folder, max 20 requests per model
.venv\Scripts\python -m evaluation.run_demo --allow-free-tier-calls
```

The Gemini evaluation needs about 60 LLM and 45 embedding requests, and is capped at 65
per model (`--max-llm-requests`, `--max-embedding-requests`). Google may count each text in
an embedding request separately, so the app does too. Don't run the app at the same time,
because they don't share limits.

The evaluation stops at the first quota, connection or account error and saves completed
cases, so the same command continues later (re-indexing the PDFs costs seven embedding
requests). It won't overwrite a finished run unless you move the results first. An
incomplete or invalid Gemini answer counts as a failed case.

The demo stops at the first error. Wait at least two minutes after the evaluation before
starting it. Running it again replaces the recorded demo and any screenshots it reaches.

## Tests

Build the frontend first. The browser tests use the installed Microsoft Edge, so no browser
is downloaded.

```powershell
cd backend
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

| Type | Tests | What they use |
|---|---:|---|
| Backend | 56 | Local app code, with real SQLite and ChromaDB where needed. Some simulate failures |
| Mocked AI | 58 | Fixed replies, or the real SDKs with a fake local server |
| Browser | 2 | One offline test and one **mocked** AI interface test |
| Real AI provider | **0** | The Gemini evaluation and demo above are separate |

The 116 tests haven't all been run together since Gemini was added. The last full run had
85 tests, and all passed. After the Gemini fixes, the 34 tests in the affected files
(including the mocked browser test) passed. After the final code cleanup on 3 December
2026, the 30 offline tests in `test_api.py` and `test_security.py` passed. The mocked tests
in those files were not rerun.

The mocked tests don't measure answer quality, real cross-language search or whether a real
LLM resists prompt injection.

## Security and limitations

- The app only listens on `127.0.0.1` and blocks requests from other websites. It has no
  login, so don't expose it on a network.
- API keys stay on the backend, and Git ignores `.env`. Error details from AI providers are
  never shown or logged.
- PDFs, extracted text, overviews and conversations are stored unencrypted in the data
  folder, which Git ignores. Excerpts saved in conversations remain after their PDF is
  deleted.
- The quote check proves the words are in the cited source. It **doesn't prove the LLM
  understood them** or that the quote supports the whole statement. It ignores punctuation
  and symbols, so it can miss differences such as a minus sign.
- Small-talk replies have no sources. The prompt tells the LLM not to include facts in
  them, but this can't be guaranteed.
- Against prompt injection, the app filters known attacks, marks untrusted text, keeps PDF
  text out of the planning step, gives the LLM no tools and checks quotes. Past answers are
  used for planning, so misleading text could still carry over. New attacks may work, and
  the filter can remove harmless text.
- Answers render basic Markdown, but not HTML, images or clickable links.
- Uploads have size, page and text limits, but PDFs are parsed in the main app process.
  Scanned PDFs need OCR first, and table layouts may be lost.
- Answers about long documents may miss details because the text is sampled.

## Third-party assets

The sample PDFs use the [DejaVu Sans font](samples/fonts/LICENSE.txt).

## License

The original project code and documentation are released under the [MIT License](LICENSE).
Third-party assets keep their own licenses: the DejaVu Sans font is covered by
[its license](samples/fonts/LICENSE.txt).
