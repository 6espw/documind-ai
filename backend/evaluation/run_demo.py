"""Record a browser demo with the real Gemini API and two synthetic PDFs.

Run from the backend folder: python -m evaluation.run_demo --allow-free-tier-calls

The demo uses a temporary data folder, so it cannot open existing PDFs or
conversations. It stops at the first error and saves the answers without editing them.
"""

import json
import sys
import tempfile
from datetime import date
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

from app.config import Settings
from app.main import create_app
from tests.test_browser import EVIDENCE, run_app, send_question

from .run_comparison import RESULTS_DIR, SAMPLES_DIR, WORK_DIR

MAX_REQUESTS = 20  # For each model
LEASE = SAMPLES_DIR / "evaluation" / "misthotirio-grafeiou.pdf"
HANDBOOK = SAMPLES_DIR / "pdfs" / "northwind-handbook.pdf"


class DemoStopped(RuntimeError):
    pass


def wait_for(page: Page, selector: str):
    """Wait for a result, but stop if the app shows an error."""
    page.locator(f"{selector}, [role=alert]").first.wait_for(timeout=180_000)
    alert = page.get_by_role("alert")
    if alert.count():
        raise DemoStopped(alert.inner_text())


def upload(page: Page, path: Path, expected_overviews: int):
    page.locator("input[type=file]").set_input_files(path)
    wait_for(page, f":nth-match(aside li .text-success, {expected_overviews})")


def ask(page: Page, question: str, answer_number: int, screenshot: str | None = None):
    send_question(page, question)
    wait_for(page, f":nth-match(article, {answer_number})")
    answer = page.get_by_role("article").last
    if screenshot:
        answer.scroll_into_view_if_needed()
        page.screenshot(path=EVIDENCE / screenshot)
    print(f"\nQ: {question}\n{answer.inner_text()}")


def record_demo(page: Page):
    upload(page, LEASE, 1)
    page.get_by_role("button", name=f"Εμφάνιση επισκόπησης: {LEASE.name}").click()
    page.screenshot(path=EVIDENCE / "gemini-overview.png")

    # Only the Greek lease has been uploaded and selected at this point.
    ask(page, "Γεια σου!", 1)
    ask(page, "Με τι έχει να κάνει αυτό το αρχείο;", 2, "gemini-summary.png")
    ask(page, "Τι υποχρεώσεις έχω σύμφωνα με το έγγραφο;", 3, "gemini-obligations.png")
    ask(page, "Και ποιο είναι το ποσό που πληρώνω κάθε μήνα;", 4)

    # Ask in Greek about the English handbook, then ask something it doesn't cover.
    page.get_by_role("button", name="Κλείσιμο επισκόπησης").click()
    upload(page, HANDBOOK, 2)
    page.get_by_role("button", name="Νέα συνομιλία").click()
    ask(
        page,
        "Πόσες ημέρες ετήσιας άδειας παίρνουν οι εργαζόμενοι;",
        1,
        "gemini-cross-language.png",
    )
    # In the evaluation, Gemini answered this question in English. Ask it again with
    # only the English handbook selected to check the fix.
    page.get_by_role("checkbox", name=LEASE.name).uncheck()
    ask(page, "Ποια είναι τα σημαντικότερα σημεία;", 2, "gemini-key-points.png")
    page.get_by_role("button", name="Switch to English").click()
    page.get_by_role("button", name="Switch to dark mode").click()
    ask(page, "Does the handbook include a pension plan?", 3, "gemini-dark.png")


def save_transcript(app, stopped_by: str | None) -> dict:
    db = app.state.db
    report = {
        "date": date.today().isoformat(),
        "llm": app.state.llm.model,
        "embeddings": app.state.embedder.model,
        "stopped_by": stopped_by,
        "llm_requests": app.state.llm.requests.count,
        "embedding_requests": app.state.embedder.requests.count,
        "overviews": {doc["filename"]: doc["overview"] for doc in db.list_documents()},
        "conversations": [
            db.list_messages(conversation["id"])
            for conversation in reversed(db.list_conversations())
        ],
    }
    path = RESULTS_DIR / "gemini-demo.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main():
    if "--allow-free-tier-calls" not in sys.argv:
        raise SystemExit("Add --allow-free-tier-calls to send the synthetic data to Google.")
    settings = Settings()
    if (settings.llm_provider, settings.embedding_provider) != ("gemini", "gemini"):
        raise SystemExit("Set both providers to gemini in .env first.")

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    # Chroma keeps its files open on Windows, so cleanup can fail.
    with tempfile.TemporaryDirectory(dir=WORK_DIR, ignore_cleanup_errors=True) as data_dir:
        app = create_app(settings.model_copy(update={"data_dir": Path(data_dir)}))
        app.state.llm.requests.max_count = MAX_REQUESTS
        app.state.embedder.requests.max_count = MAX_REQUESTS

        stopped_by = None
        with run_app(app) as app_url, sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page(
                viewport={"width": 1440, "height": 900},
                color_scheme="light",
                reduced_motion="reduce",
            )
            page.add_init_script(
                "if (!localStorage.language) localStorage.setItem('language', 'el')"
            )
            try:
                page.goto(app_url)
                record_demo(page)
            except Exception as error:
                stopped_by = str(error) or type(error).__name__
            finally:
                browser.close()
        report = save_transcript(app, stopped_by)

    print(f"\nStopped by: {stopped_by or 'nothing, the demo is complete'}")
    print(f"Requests: {report['llm_requests']} LLM, {report['embedding_requests']} embedding")


if __name__ == "__main__":
    main()
