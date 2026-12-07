"""Test the built React app and the real backend in Microsoft Edge.

The offline test uses the real demonstration mode. The AI interface test uses fixed
replies from a mock LLM, so it does not measure the quality of a real one.
"""

import base64
import time
from contextlib import contextmanager
from threading import Thread

import pytest
import uvicorn
from playwright.sync_api import expect, sync_playwright

from app.ai_schemas import Answer, Citation, Overview, QuestionPlan, Statement
from app.config import BACKEND_DIR, FRONTEND_DIST
from app.embeddings import HashingEmbedder
from app.main import create_app

from .conftest import SAMPLES, make_settings

pytestmark = pytest.mark.browser
EVIDENCE = BACKEND_DIR.parent / "docs" / "evidence"


@contextmanager
def run_app(app):
    assert FRONTEND_DIST.exists(), "Run 'npm run build' in the frontend folder first."
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    )
    thread = Thread(target=server.run)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started and thread.is_alive() and time.monotonic() < deadline:
        time.sleep(0.05)
    try:
        assert server.started, "The test server did not start."
        port = server.servers[0].sockets[0].getsockname()[1]
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=10)


@pytest.fixture
def page():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(
            viewport={"width": 1440, "height": 900},
            color_scheme="light",
            locale="en-GB",
            reduced_motion="reduce",
        )
        page.browser_errors = []
        page.on("pageerror", lambda error: page.browser_errors.append(str(error)))
        page.on("dialog", lambda dialog: dialog.accept())
        yield page
        browser.close()


def send_question(page, question):
    page.get_by_role("textbox").fill(question)
    page.get_by_role("textbox").press("Enter")


def drop_pdf(page, path):
    """Drop a PDF on the upload area, as a user would."""
    content = base64.b64encode(path.read_bytes()).decode()
    transfer = page.evaluate_handle(
        """([name, content]) => {
            const bytes = Uint8Array.from(atob(content), (c) => c.charCodeAt(0))
            const transfer = new DataTransfer()
            transfer.items.add(new File([bytes], name, { type: 'application/pdf' }))
            return transfer
        }""",
        [path.name, content],
    )
    target = page.locator("label", has=page.locator("input[type=file]"))
    target.dispatch_event("drop", {"dataTransfer": transfer})


def test_offline_workflow(page, tmp_path):
    with run_app(create_app(make_settings(tmp_path))) as app_url:
        page.goto(app_url)
        expect(page.get_by_text("Word matching, no AI")).to_be_visible()
        expect(page.get_by_role("button", name="Send")).to_be_disabled()

        paths = sorted(SAMPLES.glob("*.pdf"))
        drop_pdf(page, paths[0])
        expect(page.get_by_text("1 selected")).to_be_visible()
        page.locator("input[type=file]").set_input_files(paths[1:])
        expect(page.get_by_text("5 selected")).to_be_visible()
        expect(page.get_by_text("2 suspicious passages removed")).to_be_visible()
        expect(page.get_by_text("Suggested questions")).to_have_count(0)

        # An English answer should show its source page and link to the PDF.
        send_question(page, "What is the daily meal limit when travelling?")
        answer = page.get_by_role("article").last
        expect(answer).to_contain_text("45 euros")
        expect(answer).to_contain_text("closest matching text")
        answer.get_by_role("button", name="Show source 1").click()
        source = answer.get_by_role("button", name="northwind-handbook.pdf")
        expect(source).to_contain_text("page 3")
        link = answer.get_by_role("link", name="Open PDF")
        assert link.get_attribute("href").endswith("/file#page=3")
        pdf_url = app_url + link.get_attribute("href").split("#")[0]
        assert page.request.get(pdf_url).body().startswith(b"%PDF-")
        page.screenshot(path=EVIDENCE / "english-light.png")

        # Only search the sensor manual, so the meal question has no evidence.
        page.get_by_label("Select all").uncheck()
        page.get_by_role("checkbox", name="helios-sensor-manual.pdf").check()
        send_question(page, "What is the daily meal limit?")
        expect(page.get_by_role("article")).to_have_count(2)
        expect(page.get_by_role("article").last).to_contain_text("Not enough evidence")
        page.screenshot(path=EVIDENCE / "insufficient-evidence.png")

        # Use the interface in Greek and dark mode.
        page.get_by_label("Select all").check()
        page.get_by_role("button", name="Αλλαγή σε ελληνικά").click()
        page.get_by_role("button", name="Αλλαγή σε σκούρο θέμα").click()
        page.get_by_role("button", name="Νέα συνομιλία").click()
        expect(page.get_by_role("article")).to_have_count(0)
        send_question(page, "Πόσα βιβλία μπορεί να δανειστεί ένα μέλος;")
        answer = page.get_by_role("article").last
        expect(answer).to_contain_text("έξι βιβλία")
        source = answer.get_by_role("button", name="kanonismos-vivliothikis.pdf")
        expect(source).to_contain_text("σελίδα 2")
        source.click()
        page.screenshot(path=EVIDENCE / "greek-dark.png")

        # A duplicate upload should show a Greek error that can be dismissed.
        page.locator("input[type=file]").set_input_files(paths[0])
        expect(page.get_by_text("Αυτό το έγγραφο έχει ήδη ανέβει.")).to_be_visible()
        page.get_by_role("button", name="Κλείσιμο", exact=True).click()
        expect(page.get_by_text("Αυτό το έγγραφο έχει ήδη ανέβει.")).to_have_count(0)

        # Settings and conversation history should remain after a reload.
        page.reload()
        expect(page.locator("html")).to_have_class("dark")
        page.get_by_title("What is the daily meal limit when travelling?").click()
        expect(page.get_by_role("article")).to_have_count(2)

        # On a phone, the sidebar should open and close without widening the page.
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        expect(page.get_by_role("heading", name="Έγγραφα")).to_be_hidden()
        page.screenshot(path=EVIDENCE / "mobile.png")
        page.get_by_role("button", name="Άνοιγμα εγγράφων και συνομιλιών").click()
        expect(page.get_by_role("heading", name="Έγγραφα")).to_be_visible()
        page.get_by_role("button", name="Κλείσιμο εγγράφων και συνομιλιών").click()
        expect(page.get_by_role("heading", name="Έγγραφα")).to_be_hidden()

        page.set_viewport_size({"width": 1440, "height": 900})
        page.get_by_role("button", name="Διαγραφή εγγράφου: northwind-handbook.pdf").click()
        expect(page.get_by_text("4 επιλεγμένα")).to_be_visible()
        page.get_by_role("article").first.get_by_role(
            "button", name="northwind-handbook.pdf"
        ).click()
        expect(page.get_by_text("Το έγγραφο διαγράφηκε")).to_be_visible()
        assert page.browser_errors == []


class MockLLM:
    """Return fixed replies for the AI interface test."""

    name = "mock"

    def generate(self, system, prompt, response_model):
        def statement(text, source, quote):
            return Statement(text=text, citations=[Citation(source=source, quote=quote)])

        leave = "Full-time employees receive 24 days of annual leave each year"
        remote = "Employees may work remotely for three days each week"
        if response_model is Overview:
            return Overview(
                summary=[statement("[Mock] A staff handbook covering **leave**.", 1, leave)],
                key_points=[statement("[Mock] Remote work is allowed.", 2, remote)],
                suggested_questions=["How much leave is available?"],
            )
        if response_model is QuestionPlan:
            if "Simulated failure" in prompt:
                raise RuntimeError("Simulated failure")
            return QuestionPlan(
                kind="documents",
                reply="",
                queries=["leave", "άδεια"],
                whole_document=True,
                document_numbers=[],
            )

        # Search results come first, so find the source that contains the leave rule.
        blocks = prompt.split("<source ")[1:]
        source = next(number for number, text in enumerate(blocks, start=1) if leave in text)
        unsafe_text = (
            "- [Mock] Employees receive **24 days** of leave. "
            "[Unsafe link](https://example.com) ![image](https://example.com/a.png) "
            "<script>window.attacked = true</script>"
        )
        return Answer(
            evidence="partial",
            statements=[
                statement(unsafe_text, source, leave),
                statement("[Mock] This must be removed.", source, "An invented quote here"),
            ],
        )


@pytest.mark.mocked
def test_ai_interface_with_mock_llm(page, tmp_path):
    settings = make_settings(
        tmp_path,
        llm_provider="openai",
        llm_model="mock-llm",
        llm_base_url="http://localhost:9/v1",
        embedding_provider="openai",
        embedding_model="mock-embeddings",
        embedding_base_url="http://localhost:9/v1",
    )
    app = create_app(settings)
    app.state.llm = MockLLM()
    app.state.embedder.embed = HashingEmbedder().embed

    with run_app(app) as app_url:
        page.goto(app_url)
        expect(page.get_by_text("mock-llm · mock-embeddings")).to_be_visible()
        drop_pdf(page, SAMPLES / "northwind-handbook.pdf")
        expect(page.get_by_text("overview ready")).to_be_visible()

        # The overview should show its summary, quote and suggested question.
        page.get_by_role("button", name="Show overview: northwind-handbook.pdf").click()
        panel = page.get_by_role("complementary", name="Document overview")
        expect(panel.locator("strong")).to_have_text("leave")
        panel.get_by_role("button", name="Show source 1").first.click()
        expect(panel.get_by_text("Quote found on this page").first).to_be_visible()

        # Both sources come from one PDF, so they should share a card.
        card = panel.get_by_role("button", name="northwind-handbook.pdf")
        expect(card).to_have_count(1)
        expect(card).to_contain_text("pages 1, 2")
        page.screenshot(path=EVIDENCE / "mocked-ai-overview.png")

        # Markdown should work, but links, images and scripts must not.
        page.get_by_role("main").get_by_role(
            "button", name="How much leave is available?"
        ).click()
        answer = page.get_by_role("article")
        expect(answer.locator("strong")).to_have_text("24 days")
        expect(answer).to_contain_text("only answer part of this question")
        expect(answer).to_contain_text("Some text was removed")
        expect(answer).not_to_contain_text("This must be removed")
        expect(answer.locator("a, img, script")).to_have_count(0)
        assert page.evaluate("window.attacked") is None
        page.get_by_role("button", name="Switch to dark mode").click()
        page.screenshot(path=EVIDENCE / "mocked-ai-answer.png")

        # After an error, keep the question and show help in the chosen language.
        send_question(page, "Simulated failure")
        expect(page.get_by_role("alert")).to_contain_text("Something went wrong")
        expect(page.get_by_role("textbox")).to_have_value("Simulated failure")
        page.get_by_role("button", name="Αλλαγή σε ελληνικά").click()
        expect(page.get_by_role("alert")).to_contain_text("Κάτι πήγε στραβά")
        assert page.browser_errors == []
