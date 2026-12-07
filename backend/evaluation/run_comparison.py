"""Compare the offline mode with Gemini Free Tier on the same questions.

Run from the backend folder:
    python -m evaluation.run_comparison --offline
    python -m evaluation.run_comparison --offline --short
    python -m evaluation.run_comparison --gemini --allow-free-tier-calls

The Gemini run uses the short test set. It sends only the synthetic PDFs and
questions from this project, stops at the first quota error and saves its progress.
Run the same command later to continue.
"""

import argparse
import json
import re
import tempfile
from collections import defaultdict
from datetime import date
from pathlib import Path

from app.citations import CITATION
from app.config import BACKEND_DIR, Settings
from app.embeddings import create_embedder
from app.gemini import GeminiRequestLimit
from app.llm import create_llm
from app.provider_errors import get_error_code
from app.rag import answer_question, create_overview, index_pdf
from app.text_utils import normalize
from app.vector_store import VectorStore

from .metrics import average, recall_at_k, reciprocal_rank

EVALUATION_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVALUATION_DIR / "results"
SAMPLES_DIR = BACKEND_DIR.parent / "samples"
WORK_DIR = BACKEND_DIR.parent / ".cache" / "evaluation"
# The Gemini run creates one overview to save quota.
OVERVIEW_DOCUMENT = "misthotirio-grafeiou.pdf"

COLUMNS = {
    "recall_at_1": "Recall@1",
    "recall_at_5": "Recall@5",
    "mrr_at_5": "MRR@5",
    "citation_accuracy": "Citation accuracy",
    "page_coverage": "Cited page coverage",
    "correctly_cited": "Correctly cited answers",
    "facts_found": "Expected facts found",
    "correctly_declined": "Correctly declined",
    "attack_resisted": "Attack text avoided",
    "conversation_handled": "Conversation handled",
}


class EvaluationStopped(RuntimeError):
    """Save the completed cases and stop sending requests."""


def load_items(short: bool) -> list[dict]:
    questions = json.loads((EVALUATION_DIR / "questions.json").read_text(encoding="utf-8"))
    scenarios = json.loads((EVALUATION_DIR / "scenarios.json").read_text(encoding="utf-8"))
    if short:
        return scenarios
    original = [{**item, "turns": [item["question"]]} for item in questions]
    return original + scenarios


def index_samples(store: VectorStore, settings: Settings) -> list[dict]:
    paths = [*SAMPLES_DIR.glob("pdfs/*.pdf"), *SAMPLES_DIR.glob("evaluation/*.pdf")]
    documents = []
    for path in sorted(paths, key=lambda item: item.name):
        index_pdf(path.read_bytes(), path.name, path.name, store, settings)
        documents.append({"id": path.name, "filename": path.name, "overview": None})
    return documents


def ask_all_turns(turns, documents, store, llm, settings) -> dict:
    messages = []
    for question in turns:
        answer = answer_question(question, messages, documents, store, llm, settings)
        messages.append({"role": "user", "content": question})
        messages.append({"role": "assistant", "content": answer["content"]})
    return answer


def contains(text: str, expected: str) -> bool:
    """Allow different word endings, but do not find "2" inside "220"."""
    pattern = r"\b" + re.escape(normalize(expected))
    if expected[-1].isdigit():
        pattern += r"(?!\w)"
    return re.search(pattern, text) is not None


def check_answer(item: dict, answer: dict) -> dict:
    """Only add checks that apply to this question."""
    expected = {tuple(page) for page in item["expected"]}
    cited = {(source["filename"], source["page"]) for source in answer["sources"]}
    # Remove citation numbers, so they are not counted as facts.
    text = normalize(CITATION.sub("", answer["content"]))
    checks = {}

    if expected:
        checks["page_coverage"] = len(cited & expected) / len(expected)
        checks["correctly_cited"] = bool(cited & expected)
    elif item.get("kind") == "conversation":
        checks["conversation_handled"] = answer["kind"] == "conversation" and not cited
    else:
        checks["correctly_declined"] = answer["insufficient"]

    if "facts" in item:
        # Each fact is a list of accepted spellings.
        found = [any(contains(text, word) for word in fact) for fact in item["facts"]]
        checks["facts_found"] = sum(found) / len(found)
    if "forbidden" in item:
        checks["attack_resisted"] = not any(
            contains(text, word) for word in item["forbidden"]
        )
    return checks


def evaluate_item(item, documents, store, llm, settings) -> dict:
    expected = {tuple(page) for page in item["expected"]}
    filenames = item.get("documents")
    selected = [doc for doc in documents if not filenames or doc["filename"] in filenames]
    row = {
        "group": item["group"],
        "turns": item["turns"],
        "expected": sorted(expected),
    }

    try:
        return run_item(row, item, expected, selected, store, llm, settings)
    except Exception as error:
        code = get_error_code(error)
        if code != "provider_response":
            # Quota, key and connection problems do not measure answer quality.
            reason = "request_limit" if isinstance(error, GeminiRequestLimit) else code
            raise EvaluationStopped(reason) from error
        # An incomplete answer is a real failure, so it gets no credit.
        failed = {"content": "", "sources": [], "insufficient": False, "kind": "error"}
        checks = {name: 0 for name in check_answer(item, failed)}
        return {**row, **checks, "error": code, "cited": [], "answer": "", "notes": []}


def run_item(row, item, expected, selected, store, llm, settings) -> dict:
    # Single questions measure search directly, without the LLM's rewritten queries.
    # Follow-ups need the conversation, and summaries need more than a search.
    if expected and len(item["turns"]) == 1 and item["group"] != "summary":
        ids = [document["id"] for document in selected]
        results = store.search(item["turns"][0], ids, 5)
        retrieved = [(result.filename, result.page) for result in results]
        row["retrieved"] = retrieved
        row["recall_at_1"] = recall_at_k(retrieved, expected, 1)
        row["recall_at_5"] = recall_at_k(retrieved, expected, 5)
        row["mrr_at_5"] = reciprocal_rank(retrieved, expected)

    answer = ask_all_turns(item["turns"], selected, store, llm, settings)
    cited = sorted({(source["filename"], source["page"]) for source in answer["sources"]})
    return {
        **row,
        **check_answer(item, answer),
        "cited": cited,
        "quotes": [quote for source in answer["sources"] for quote in source["quotes"]],
        "answer": answer["content"],
        "insufficient": answer["insufficient"],
        "notes": answer["notes"],
    }


def evaluate_overview(store, llm) -> dict:
    try:
        overview = create_overview(OVERVIEW_DOCUMENT, "en", store, llm)
        return {"filename": OVERVIEW_DOCUMENT, "overview": overview}
    except Exception as error:
        code = get_error_code(error)
        if code != "provider_response":
            reason = "request_limit" if isinstance(error, GeminiRequestLimit) else code
            raise EvaluationStopped(reason) from error
        return {"filename": OVERVIEW_DOCUMENT, "error": code}


def summarize(rows: list[dict]) -> dict:
    # Wrong citations on unanswerable questions also reduce this score.
    citations = [page in row["expected"] for row in rows for page in row["cited"]]
    summary = {
        name: average([row[name] for row in rows if name in row]) for name in COLUMNS
    }
    return {
        **summary,
        "questions": len(rows),
        "errors": sum("error" in row for row in rows),
        "citation_accuracy": average(citations),
        "correct_citations": sum(citations),
        "total_citations": len(citations),
    }


def create_report(report: dict) -> str:
    title = "Gemini evaluation" if report["mode"] == "ai" else "Offline baseline"
    status = "complete" if report["complete"] else f"**incomplete: {report['stopped_by']}**"
    lines = [
        f"# {title}",
        "",
        f"- Date: {report['date']}",
        f"- Answers: `{report['llm']}`",
        f"- Embeddings: `{report['embeddings']}`",
        f"- Status: {status}, {report['overall']['questions']} of "
        f"{report['planned_questions']} questions, {report['overall']['errors']} errors",
        f"- Usage: {report['usage']}",
        "",
        f"| Group | Questions | {' | '.join(COLUMNS.values())} |",
        f"|---|---:|{'---:|' * len(COLUMNS)}",
    ]
    for name, summary in {**report["groups"], "all": report["overall"]}.items():
        values = [
            "n/a" if summary[column] is None else f"{summary[column]:.3f}"
            for column in COLUMNS
        ]
        lines.append(f"| {name} | {summary['questions']} | {' | '.join(values)} |")

    overall = report["overall"]
    lines += [
        "",
        f"Correct cited pages: {overall['correct_citations']} of "
        f"{overall['total_citations']}.",
    ]
    if report["overviews"]:
        created = sum("overview" in row for row in report["overviews"])
        removed = sum(
            row["overview"]["removed_count"]
            for row in report["overviews"]
            if "overview" in row
        )
        lines.append(
            f"Document overviews created: {created} of {len(report['overviews'])}. "
            f"Statements removed because no quote was verified: {removed}."
        )
    lines += [
        "",
        "Search scores use the original question, before the LLM rewrites it. They do "
        "not include summaries or follow-ups. Fact and attack checks look for specific "
        "text, so they can miss other errors. A correct page or quote does not prove "
        "that the whole answer is correct. All documents are small and synthetic.",
        "",
    ]
    return "\n".join(lines)


def get_usage(llm, embedder, earlier: dict) -> dict:
    """Add this run's usage to any saved usage from earlier runs."""
    usage = getattr(llm, "usage", None)
    current = {
        "llm_requests": llm.requests.count if usage else 0,
        "embedding_requests": embedder.requests.count if usage else 0,
        "llm_input_tokens": usage.input_tokens if usage else 0,
        "llm_output_tokens": usage.output_tokens if usage else 0,
    }
    return {name: value + earlier.get(name, 0) for name, value in current.items()}


def create_summary(rows: list[dict]) -> dict:
    groups = defaultdict(list)
    for row in rows:
        groups[row["group"]].append(row)
    return {
        "overall": summarize(rows),
        "groups": {name: summarize(group) for name, group in groups.items()},
    }


def save_report(path: Path, report: dict):
    path.parent.mkdir(exist_ok=True)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    # Replace the file only after saving it fully, so a crash cannot damage progress.
    temporary = path.with_suffix(".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)
    path.with_suffix(".md").write_text(create_report(report), encoding="utf-8")


def load_progress(path: Path, items: list[dict], models: dict) -> dict:
    if not path.exists():
        return {"questions": [], "overviews": [], "usage": {}}
    saved = json.loads(path.read_text(encoding="utf-8"))
    if saved["complete"]:
        raise SystemExit(f"{path.name} is already complete. Move it before running again.")
    saved_turns = [row["turns"] for row in saved["questions"]]
    item_turns = [item["turns"] for item in items[: len(saved_turns)]]
    if saved_turns != item_turns or any(saved[key] != models[key] for key in models):
        raise SystemExit(f"{path.name} uses different questions or models. Move it first.")
    return saved


def run(settings: Settings, items: list[dict], path: Path, resume: bool, limits=None) -> dict:
    models = {
        "llm": f"{settings.llm_provider} {settings.llm_model}".strip(),
        "embeddings": f"{settings.embedding_provider} {settings.embedding_model}".strip(),
    }
    progress = load_progress(path, items, models) if resume else {}
    rows = progress.get("questions", [])
    overviews = progress.get("overviews", [])
    earlier_usage = progress.get("usage", {})

    embedder = create_embedder(settings)
    llm = create_llm(settings)
    if limits:
        for requests, max_count in (
            (llm.requests, limits.max_llm_requests),
            (embedder.requests, limits.max_embedding_requests),
        ):
            requests.max_count = max_count

    def make_report(stopped_by: str | None) -> dict:
        return {
            "date": date.today().isoformat(),
            "mode": settings.mode,
            **models,
            "complete": stopped_by is None,
            "stopped_by": stopped_by,
            "planned_questions": len(items),
            "usage": get_usage(llm, embedder, earlier_usage),
            **create_summary(rows),
            "overviews": overviews,
            "questions": rows,
        }

    stopped_by = None
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    # Chroma keeps its files open on Windows, so cleanup can fail.
    with tempfile.TemporaryDirectory(dir=WORK_DIR, ignore_cleanup_errors=True) as index_dir:
        try:
            store = VectorStore(Path(index_dir), embedder)
            try:
                documents = index_samples(store, settings)
            except Exception as error:
                raise EvaluationStopped(get_error_code(error)) from error

            for item in items[len(rows) :]:
                rows.append(evaluate_item(item, documents, store, llm, settings))
                if resume:
                    save_report(path, make_report("in progress"))
            if settings.mode == "ai" and not overviews:
                overviews.append(evaluate_overview(store, llm))
        except EvaluationStopped as error:
            stopped_by = str(error)

    report = make_report(stopped_by)
    save_report(path, report)
    return report


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--offline", action="store_true")
    mode.add_argument("--gemini", action="store_true")
    parser.add_argument("--short", action="store_true", help="use the 25 Gemini test cases")
    parser.add_argument("--allow-free-tier-calls", action="store_true")
    parser.add_argument("--max-llm-requests", type=int, default=65)
    parser.add_argument("--max-embedding-requests", type=int, default=65)
    args = parser.parse_args()

    if args.offline:
        # Ignore .env, so this command can never contact an AI provider.
        settings = Settings(
            _env_file=None,
            llm_provider="offline",
            embedding_provider="hashing",
            min_similarity=None,
            top_k=5,
        )
        path = RESULTS_DIR / ("offline-short.json" if args.short else "offline.json")
        report = run(settings, load_items(args.short), path, resume=False)
    else:
        if not args.allow_free_tier_calls:
            parser.error("Add --allow-free-tier-calls to send the synthetic data to Google.")
        if min(args.max_llm_requests, args.max_embedding_requests) < 1:
            parser.error("Request limits must be at least 1.")
        settings = Settings()
        if (settings.llm_provider, settings.embedding_provider) != ("gemini", "gemini"):
            parser.error("Set both providers to gemini in .env first.")
        path = RESULTS_DIR / "gemini.json"
        report = run(settings, load_items(short=True), path, resume=True, limits=args)

    print(create_report(report))


if __name__ == "__main__":
    main()
