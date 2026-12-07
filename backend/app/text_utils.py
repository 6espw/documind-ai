"""Small text helpers that work for both Greek and English."""

import re
import unicodedata

STOP_WORDS = set(
    """
    a about an and any are as at be by can could do does did for from had has have how
    i if in into is it its long many may me much must my of on or our should so than that the
    their them there these they this to was we were what when where which who whom whose
    why will with would you your

    ο η το οι τα του της των τον την τη στο στη στην στον στους στις στα σε και κι ή να
    θα για με από που πως πώς τι ποιος ποια ποιο ποιοι ποιες ποιον ποιων πόσο πόσος
    πόση πόσοι πόσες πόσα πότε πού είναι ήταν έχει έχουν ένας μια μία ένα αν δεν μην
    ως κατά μετά πριν αυτό αυτή αυτός μου σου μας σας τους τις γίνεται μπορεί μπορώ
    πρέπει υπάρχει υπάρχουν
    """.split()
)


def normalize(text: str) -> str:
    """Lowercase, remove accents and treat both forms of Greek sigma the same."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    without_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return without_accents.replace("ς", "σ")


NORMALIZED_STOP_WORDS = {normalize(word) for word in STOP_WORDS}


def content_words(text: str) -> list[str]:
    words = re.findall(r"\w+", normalize(text))
    return [word for word in words if word not in NORMALIZED_STOP_WORDS]


def split_sentences(text: str) -> list[str]:
    return [part for part in re.split(r"(?<=[.!?])\s+", text) if part]


def is_greek(text: str) -> bool:
    greek = len(re.findall(r"[Ͱ-Ͽἀ-῿]", text))
    latin = len(re.findall(r"[a-zA-Z]", text))
    return greek > latin
