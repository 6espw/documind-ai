from app.offline import OfflineAnswerer, answer_offline, create_search_query, resolve_citations
from app.vector_store import SearchResult

from .conftest import make_settings


def make_result(page, text="Text"):
    return SearchResult("doc", "file.pdf", page, text, 0.9)


def test_invalid_citations_are_removed_and_valid_ones_are_renumbered():
    results = [make_result(1), make_result(7), make_result(9)]

    content, sources = resolve_citations("First [3]. Both [3, 1]. Bad [8] [0].", results)

    assert content == "First [1]. Both [1][2]. Bad."
    assert [(source["number"], source["page"]) for source in sources] == [(1, 9), (2, 1)]


def test_only_follow_up_questions_use_the_previous_question():
    history = [{"role": "user", "content": "Πόσες μέρες άδειας υπάρχουν;"}]
    assert create_search_query("Και για νέους;", history).startswith("Πόσες")
    assert create_search_query("What is the capital?", history) == "What is the capital?"


def test_offline_mode_returns_nothing_for_an_unrelated_question(store, tmp_path):
    question = "What is the capital of Australia?"
    result = answer_offline(
        question, [], ["en"], store, OfflineAnswerer(), make_settings(tmp_path)
    )
    assert result == ("", [])
