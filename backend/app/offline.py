"""Offline demonstration mode. It matches words and does not use an LLM."""

import re

from .citations import CITATION
from .config import Settings
from .injection_guard import REMOVED_TEXT
from .text_utils import content_words, normalize, split_sentences
from .vector_store import SearchResult, VectorStore

NO_EVIDENCE = "INSUFFICIENT_EVIDENCE"
# The offline mode prefers no answer over a related but wrong sentence.
MIN_WORD_MATCH = 2 / 3
FOLLOW_UP_START = re.compile(r"^(and|also|what about|how about|και|κι|τι γινεται με)\b")
FOLLOW_UP_WORD = re.compile(r"\b(it|that|they|them|those|αυτο|αυτη|αυτοσ|αυτα|αυτεσ)\b")


class OfflineAnswerer:
    """Copies the best matching sentences."""

    name = "offline"

    def answer(self, question: str, sources: list[SearchResult]) -> str:
        question_words = self._word_starts(question)
        if not question_words:
            return NO_EVIDENCE

        candidates = []
        for number, source in enumerate(sources, start=1):
            for sentence in split_sentences(source.text):
                if REMOVED_TEXT in sentence:
                    continue
                shared_words = question_words & self._word_starts(sentence)
                candidates.append((len(shared_words) / len(question_words), number, sentence))

        best_score = max((score for score, _, _ in candidates), default=0)
        if best_score < MIN_WORD_MATCH:
            return NO_EVIDENCE

        # Return a second sentence only when it matches just as well as the first.
        answers = {}
        for score, number, sentence in candidates:
            if score == best_score and len(answers) < 2:
                answers.setdefault(sentence, number)
        return " ".join(
            f"{self._replace_brackets(sentence)} [{number}]"
            for sentence, number in answers.items()
        )

    @staticmethod
    def _word_starts(text: str) -> set[str]:
        # The first five letters are enough to match most word endings.
        return {word[:5] for word in content_words(text)}

    @staticmethod
    def _replace_brackets(sentence: str) -> str:
        # Brackets in the document could be mistaken for our own citations.
        return sentence.replace("[", "(").replace("]", ")")


def create_search_query(question: str, history: list[dict]) -> str:
    """Add the previous question to follow-ups such as 'What about weekends?'"""
    normalized = normalize(question.strip())
    is_short = len(normalized.split()) <= 8
    is_follow_up = FOLLOW_UP_START.search(normalized) or (
        is_short and FOLLOW_UP_WORD.search(normalized)
    )
    if is_follow_up:
        for message in reversed(history):
            if message["role"] == "user":
                return f"{message['content']} {question}"
    return question


def resolve_citations(
    answer: str, results: list[SearchResult]
) -> tuple[str, list[dict]]:
    """Keep valid citations, number them from 1 and return their sources."""
    cited_indexes = []

    def replace(match: re.Match) -> str:
        markers = []
        for number in map(int, match.group(1).split(",")):
            index = number - 1
            if not 0 <= index < len(results):
                continue
            if index not in cited_indexes:
                cited_indexes.append(index)
            markers.append(f"[{cited_indexes.index(index) + 1}]")
        return f" {''.join(markers)}" if markers else ""

    content = CITATION.sub(replace, answer).strip()
    sources = [
        {
            "number": number,
            "document_id": results[index].document_id,
            "filename": results[index].filename,
            "page": results[index].page,
            "text": results[index].text,
            "quotes": [],
        }
        for number, index in enumerate(cited_indexes, start=1)
    ]
    return content, sources


def answer_offline(
    question: str,
    messages: list[dict],
    document_ids: list[str],
    store: VectorStore,
    answerer: OfflineAnswerer,
    settings: Settings,
) -> tuple[str, list[dict]]:
    """Return the answer and its sources, or an empty answer without evidence."""
    query = create_search_query(question, messages)
    minimum = settings.min_similarity
    if minimum is None:
        minimum = store.embedder.default_min_similarity
    results = [
        result
        for result in store.search(query, document_ids, settings.top_k)
        if result.similarity >= minimum
    ]
    raw_answer = answerer.answer(question, results)
    if raw_answer == NO_EVIDENCE:
        return "", []
    return resolve_citations(raw_answer, results)
