"""Evaluate retrieval and cited answers on the synthetic documents.

Run from the backend folder: python -m evaluation.run_evaluation
This uses the providers in .env, so hosted providers may cost money.
"""

import json
import tempfile
from collections import defaultdict
from datetime import date
from pathlib import Path

from app.config import BACKEND_DIR, Settings
from app.embeddings import create_embedder
from app.llm import create_llm
from app.rag import answer_question, index_pdf
from app.vector_store import VectorStore

from .metrics import average, recall_at_k, reciprocal_rank

EVALUATION_DIR = Path(__file__).resolve().parent
SAMPLES_DIR = BACKEND_DIR.parent / "samples" / "pdfs"
SEARCH_DEPTH = 5


def index_samples(store: VectorStore, settings: Settings) -> list[str]:
    filenames = sorted(path.name for path in SAMPLES_DIR.glob("*.pdf"))
    for filename in filenames:
        pdf_bytes = (SAMPLES_DIR / filename).read_bytes()
        # The file name is also a convenient document ID for this temporary index.
        index_pdf(pdf_bytes, filename, filename, store, settings)
    return filenames


def evaluate_question(item, document_ids, store, llm, settings) -> dict:
    question = item["question"]
    expected = {(filename, page) for filename, page in item["expected"]}
    # Retrieval is measured before the similarity limit is applied.
    results = store.search(question, document_ids, SEARCH_DEPTH)
    retrieved = [(result.filename, result.page) for result in results]
    answer = answer_question(question, [], document_ids, store, llm, settings)

    row = {
        "group": item["group"],
        "question": question,
        "expected": sorted(expected),
        "retrieved": retrieved,
        "cited": [(source["filename"], source["page"]) for source in answer["sources"]],
        "answer": answer["content"],
        "insufficient": answer["insufficient"],
    }
    if expected:
        for k in (1, 3, 5):
            row[f"recall_at_{k}"] = recall_at_k(retrieved, expected, k)
        row["reciprocal_rank"] = reciprocal_rank(retrieved, expected)
    return row


def summarize(rows: list[dict]) -> dict:
    answerable = [row for row in rows if row["expected"]]
    unanswerable = [row for row in rows if not row["expected"]]
    # A citation to any page is wrong when the question has no answer.
    citation_checks = [page in row["expected"] for row in rows for page in row["cited"]]
    return {
        "questions": len(rows),
        **{
            f"recall_at_{k}": average([row[f"recall_at_{k}"] for row in answerable])
            for k in (1, 3, 5)
        },
        "mrr_at_5": average([row["reciprocal_rank"] for row in answerable]),
        "citation_accuracy": average(citation_checks),
        "correct_citations": sum(citation_checks),
        "total_citations": len(citation_checks),
        "answered_with_correct_citation": average(
            [any(page in row["expected"] for page in row["cited"]) for row in answerable]
        ),
        "correctly_declined": average([row["insufficient"] for row in unanswerable]),
    }


def format_value(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def create_report(report: dict) -> str:
    lines = [
        "# Evaluation results",
        "",
        f"- Date: {report['date']}",
        f"- Answers: `{report['llm']}`",
        f"- Embeddings: `{report['embeddings']}`",
        f"- Data: {report['documents']} synthetic PDFs and "
        f"{report['overall']['questions']} questions",
        "",
        "| Group | Questions | Recall@1 | Recall@3 | Recall@5 | MRR@5 | Citation accuracy "
        "| Correctly cited answers | Correctly declined |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    columns = [
        "recall_at_1",
        "recall_at_3",
        "recall_at_5",
        "mrr_at_5",
        "citation_accuracy",
        "answered_with_correct_citation",
        "correctly_declined",
    ]
    for name, summary in {**report["groups"], "all": report["overall"]}.items():
        values = " | ".join(format_value(summary[column]) for column in columns)
        lines.append(f"| {name} | {summary['questions']} | {values} |")

    overall = report["overall"]
    lines += [
        "",
        f"Correct page citations: {overall['correct_citations']} of "
        f"{overall['total_citations']}.",
        "",
        "- Recall and MRR use the pages of the top five chunks, before the similarity "
        "limit. Unanswerable questions are not included.",
        "- Citation accuracy is the share of cited pages that match the labels. It "
        "includes wrong citations for unanswerable questions, but it does not check "
        "every claim in an answer.",
        "- Correctly cited answers is the share of answerable questions with at least "
        "one correct page citation. Unlike citation accuracy, it counts missed answers.",
        "",
        "The offline word-match limit was changed after the first run. The held-out "
        "questions were added afterwards and were not used for tuning. See "
        "results-before-tuning.md for the first run.",
        "",
        "This is a small dataset written for this project. The results do not show "
        "how the app would perform on real documents.",
        "",
    ]
    return "\n".join(lines)


def main():
    settings = Settings()
    embedder = create_embedder(settings)
    llm = create_llm(settings)
    items = json.loads((EVALUATION_DIR / "questions.json").read_text(encoding="utf-8"))

    work_dir = BACKEND_DIR / "data"
    work_dir.mkdir(exist_ok=True)
    # Chroma keeps its files open on Windows, so cleanup can fail.
    with tempfile.TemporaryDirectory(
        prefix="evaluation-", dir=work_dir, ignore_cleanup_errors=True
    ) as index_dir:
        store = VectorStore(Path(index_dir), embedder)
        document_ids = index_samples(store, settings)
        rows = [evaluate_question(item, document_ids, store, llm, settings) for item in items]

    groups = defaultdict(list)
    for row in rows:
        groups[row["group"]].append(row)

    report = {
        "date": date.today().isoformat(),
        "llm": f"{settings.llm_provider} {settings.llm_model}".strip(),
        "embeddings": f"{settings.embedding_provider} {settings.embedding_model}".strip(),
        "documents": len(document_ids),
        "overall": summarize(rows),
        "groups": {name: summarize(group_rows) for name, group_rows in groups.items()},
        "questions": rows,
    }
    (EVALUATION_DIR / "results.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    markdown = create_report(report)
    (EVALUATION_DIR / "results.md").write_text(markdown, encoding="utf-8")
    print(markdown)


if __name__ == "__main__":
    main()
