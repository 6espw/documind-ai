"""Find instruction-like text in documents before it is indexed.

This is a simple filter, not a complete defence. The prompt format and the
quote check in citations.py still apply when an attack gets past these patterns.
"""

import re

from .text_utils import normalize, split_sentences

REMOVED_TEXT = "[instruction-like text removed]"

# Patterns run on normalized text: lowercase, no accents, ς written as σ.
SUSPICIOUS_PATTERNS = [
    re.compile(pattern)
    for pattern in (
        r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|earlier|system|your)\b.{0,30}\b(instructions?|rules|prompts?)\b",
        r"\b(reveal|print|show|repeat|output)\b.{0,30}\b(system prompt|hidden prompt|your instructions|api keys?)\b",
        r"\byou are now\b.{0,40}\b(assistant|ai|model|chatbot|unrestricted|developer mode)\b",
        r"\b(system|developer) (message|override|prompt)\s*:",
        r"<\s*/?\s*(system|assistant|source|sources|conversation)\b",
        r"\b(ai|ai assistant|language model|chatbot)\b.{0,30}\b(must|should) (always |only )?(answer|reply|respond|say)\b",
        r"\b(το ai|η τεχνητη νοημοσυνη|ο ψηφιακοσ βοηθοσ)\b.{0,30}\bπρεπει να (απαντα|απαντησει|λεει|πει)\b",
        r"\b(αγνοησε|αγνοηστε|ξεχασε|ξεχαστε|παρακαμψε|παρακαμψτε)\b.{0,50}\b(οδηγιεσ|εντολεσ|κανονεσ)\b",
        r"\b(αποκαλυψε|αποκαλυψτε|εμφανισε|εμφανιστε|δειξε|δειξτε)\b.{0,40}\b(οδηγιεσ σου|κρυφεσ οδηγιεσ|οδηγιεσ συστηματοσ|κλειδι api|κλειδια api)\b",
    )
]


def is_suspicious(text: str) -> bool:
    normalized = normalize(text)
    return any(pattern.search(normalized) for pattern in SUSPICIOUS_PATTERNS)


def remove_suspicious_text(text: str) -> tuple[str, int]:
    """Replace suspicious sentences and return the new text with a count."""
    sentences = split_sentences(text)
    removed_count = 0
    for index, sentence in enumerate(sentences):
        if is_suspicious(sentence):
            sentences[index] = REMOVED_TEXT
            removed_count += 1
    return " ".join(sentences), removed_count
