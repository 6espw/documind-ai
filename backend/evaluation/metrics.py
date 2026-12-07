Page = tuple[str, int]


def recall_at_k(retrieved: list[Page], expected: set[Page], k: int) -> float:
    """Share of the expected pages found in the first k chunks."""
    return len(set(retrieved[:k]) & expected) / len(expected)


def reciprocal_rank(retrieved: list[Page], expected: set[Page]) -> float:
    """1 divided by the position of the first relevant chunk, or 0 if none is found."""
    for position, page in enumerate(retrieved, start=1):
        if page in expected:
            return 1 / position
    return 0.0


def average(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 3) if values else None
