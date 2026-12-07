from .ai_schemas import Answer, Overview, QuestionPlan
from .citations import CITATION, verify_statements
from .config import Settings
from .injection_guard import is_suspicious
from .offline import OfflineAnswerer, answer_offline
from .pdf_processing import create_chunks, extract_pages
from .prompts import (
    ANSWER_PROMPT,
    OVERVIEW_PROMPT,
    PLAN_PROMPT,
    build_answer_prompt,
    build_overview_prompt,
    build_plan_prompt,
)
from .text_utils import is_greek
from .usage import LLMError
from .vector_store import SearchResult, VectorStore

# Character limits keep prompts, and therefore costs, predictable.
MAX_ANSWER_CONTEXT = 40_000
MAX_OVERVIEW_CONTEXT = 60_000
MIN_CONTEXT_PER_DOCUMENT = 2_000
MAX_QUERIES = 4

NO_EVIDENCE_MESSAGES = {
    "en": "I could not find enough evidence in the selected documents to answer this question.",
    "el": "Δεν βρήκα επαρκή στοιχεία στα επιλεγμένα έγγραφα για να απαντήσω σε αυτή την ερώτηση.",
}


def index_pdf(
    pdf_bytes: bytes,
    document_id: str,
    filename: str,
    store: VectorStore,
    settings: Settings,
) -> dict:
    pages, page_count, removed_count = extract_pages(pdf_bytes, settings.max_pages)
    chunks = create_chunks(pages, settings.chunk_size, settings.chunk_overlap)
    store.add_document(document_id, filename, chunks)
    return {
        "page_count": page_count,
        "chunk_count": len(chunks),
        "removed_count": removed_count,
        "embedding_id": store.embedder.identifier,
    }


def make_answer(
    content: str,
    sources: list[dict] | None = None,
    kind: str = "documents",
    notes: list[str] | None = None,
) -> dict:
    return {
        "content": content,
        "sources": sources or [],
        "insufficient": False,
        "kind": kind,
        "notes": notes or [],
    }


def insufficient_answer(question: str, notes: list[str] | None = None) -> dict:
    language = "el" if is_greek(question) else "en"
    answer = make_answer(NO_EVIDENCE_MESSAGES[language], notes=notes)
    return {**answer, "insufficient": True}


def select_chunks(
    chunks: list[SearchResult], max_length: int, important_texts: set[str] = frozenset()
) -> list[SearchResult]:
    """Keep all chunks if they fit. Otherwise choose them from across the document."""
    if sum(len(chunk.text) for chunk in chunks) <= max_length:
        return chunks

    important = [chunk for chunk in chunks if chunk.text in important_texts]
    others = [chunk for chunk in chunks if chunk.text not in important_texts]
    average_length = sum(len(chunk.text) for chunk in chunks) / len(chunks)
    count = max(1, int(max_length / average_length))
    step = max(1, len(others) / count)
    spread = [others[int(index * step)] for index in range(min(count, len(others)))]

    selected = []
    length = 0
    for chunk in important[: count // 2] + spread:
        if length + len(chunk.text) <= max_length:
            selected.append(chunk)
            length += len(chunk.text)
    return selected


def search_queries(
    queries: list[str], document_ids: list[str], store: VectorStore, settings: Settings
) -> list[SearchResult]:
    """Combine the best results from each query without duplicates."""
    result_lists = store.search_many(queries, document_ids, settings.top_k)
    minimum = settings.min_similarity or 0
    combined = {}
    for position in range(settings.top_k):
        for results in result_lists:
            if position < len(results) and results[position].similarity >= minimum:
                result = results[position]
                combined.setdefault((result.document_id, result.page, result.text), result)
    return list(combined.values())


def add_whole_document_sources(
    results: list[SearchResult], documents: list[dict], store: VectorStore
) -> tuple[list[SearchResult], bool]:
    """Add text from across each document. Also return whether any was left out."""
    max_documents = MAX_ANSWER_CONTEXT // MIN_CONTEXT_PER_DOCUMENT
    included = documents[:max_documents]
    length_per_document = MAX_ANSWER_CONTEXT // max(1, len(included))
    combined = {(item.document_id, item.page, item.text): item for item in results}
    is_partial = len(included) < len(documents)

    for document in included:
        chunks = store.get_chunks(document["id"])
        overview = document["overview"] or {"sources": []}
        important_texts = {source["text"] for source in overview["sources"]}
        selected = select_chunks(chunks, length_per_document, important_texts)
        is_partial = is_partial or len(selected) < len(chunks)
        for chunk in selected:
            combined.setdefault((chunk.document_id, chunk.page, chunk.text), chunk)
    return list(combined.values()), is_partial


def answer_with_ai(
    question: str,
    messages: list[dict],
    documents: list[dict],
    store: VectorStore,
    llm,
    settings: Settings,
) -> dict:
    plan_prompt = build_plan_prompt(question, messages, documents)
    plan = llm.generate(PLAN_PROMPT, plan_prompt, QuestionPlan)
    if plan.kind == "conversation":
        reply = CITATION.sub("", plan.reply).strip()
        if not reply:
            raise LLMError("The conversation reply was empty")
        return make_answer(reply, kind="conversation")

    chosen = [
        document
        for number, document in enumerate(documents, start=1)
        if number in plan.document_numbers
    ] or documents
    queries = [query.strip() for query in plan.queries if query.strip()][:MAX_QUERIES]
    document_ids = [document["id"] for document in chosen]
    results = search_queries(queries or [question], document_ids, store, settings)

    notes = []
    overviews = []
    if plan.whole_document:
        results, is_partial = add_whole_document_sources(results, chosen, store)
        if is_partial:
            notes.append("partial_context")
        overviews = [item["overview"]["summary"] for item in chosen if item["overview"]]
    if not results:
        return insufficient_answer(question)

    answer_prompt = build_answer_prompt(question, messages, results, overviews)
    answer = llm.generate(ANSWER_PROMPT, answer_prompt, Answer)
    if answer.evidence == "none":
        return insufficient_answer(question, notes)

    sources = []
    statements, removed_count = verify_statements(answer.statements, results, sources)
    if removed_count:
        notes.append("unverified_removed")
    if not statements:
        return insufficient_answer(question, notes)
    if answer.evidence == "partial":
        notes.append("partial_answer")
    return make_answer("\n\n".join(statements), sources, notes=notes)


def answer_question(
    question: str,
    messages: list[dict],
    documents: list[dict],
    store: VectorStore,
    llm,
    settings: Settings,
) -> dict:
    if isinstance(llm, OfflineAnswerer):
        document_ids = [document["id"] for document in documents]
        content, sources = answer_offline(
            question, messages, document_ids, store, llm, settings
        )
        return make_answer(content, sources) if sources else insufficient_answer(question)
    return answer_with_ai(question, messages, documents, store, llm, settings)


def create_overview(document_id: str, language: str, store: VectorStore, llm) -> dict:
    chunks = store.get_chunks(document_id)
    selected = select_chunks(chunks, MAX_OVERVIEW_CONTEXT)
    prompt = build_overview_prompt(selected, language)
    overview = llm.generate(OVERVIEW_PROMPT, prompt, Overview)

    sources = []
    summary, removed_from_summary = verify_statements(overview.summary, selected, sources)
    key_points, removed_from_points = verify_statements(
        overview.key_points, selected, sources
    )
    # Key points are still useful when the summary has no verified quotes.
    if not summary and not key_points:
        raise LLMError("The overview had no verified statements")

    questions = [
        question.strip()
        for question in overview.suggested_questions
        if 0 < len(question.strip()) <= 200 and not is_suspicious(question)
    ]
    return {
        "language": language,
        "summary": "\n\n".join(summary),
        "key_points": key_points,
        "suggested_questions": questions[:4],
        "sources": sources,
        "is_partial": len(selected) < len(chunks),
        "removed_count": removed_from_summary + removed_from_points,
    }
