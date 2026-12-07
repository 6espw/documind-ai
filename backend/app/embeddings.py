import hashlib
import math
from collections import Counter

from openai import OpenAI

from .config import Settings
from .gemini import GeminiEmbedder
from .text_utils import content_words


class HashingEmbedder:
    """Offline baseline based on shared words and parts of words.

    It handles Greek and English word endings, but it does not understand
    synonyms or translate between languages like a trained embedding model.
    """

    identifier = "hashing-v1"
    default_min_similarity = 0.12
    dimensions = 2048

    def embed(self, texts: list[str], is_query: bool = False) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        features = Counter()
        for word in content_words(text):
            features[word] += 1
            padded = f"<{word}>"
            parts = [padded[i : i + 4] for i in range(len(padded) - 3)]
            for part in parts:
                features[f"part:{part}"] += 1 / len(parts)

        vector = [0.0] * self.dimensions
        for feature, count in features.items():
            digest = hashlib.blake2b(feature.encode(), digest_size=8).digest()
            position = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1 if digest[4] % 2 else -1
            vector[position] += sign * math.sqrt(count)

        length = math.sqrt(sum(value * value for value in vector))
        return [value / length for value in vector] if length else vector


class OpenAIEmbedder:
    """Uses OpenAI or another API with the same format, such as Ollama."""

    # Useful matches between languages can have low scores, so do not add a limit.
    default_min_similarity = 0.0

    def __init__(self, settings: Settings):
        self.model = settings.embedding_model
        self.input_tokens = 0
        self.identifier = f"openai:{settings.embedding_base_url}:{self.model}"
        self.client = OpenAI(
            api_key=settings.embedding_api_key.get_secret_value() or "not-needed",
            base_url=settings.embedding_base_url,
            timeout=60,
            max_retries=1,
        )

    def embed(self, texts: list[str], is_query: bool = False) -> list[list[float]]:
        vectors = []
        for start in range(0, len(texts), 64):
            response = self.client.embeddings.create(
                model=self.model, input=texts[start : start + 64]
            )
            if response.usage:
                self.input_tokens += response.usage.prompt_tokens
            vectors.extend(item.embedding for item in response.data)
        return vectors


def create_embedder(settings: Settings):
    if settings.embedding_provider == "gemini":
        return GeminiEmbedder(settings)
    if settings.embedding_provider == "openai":
        return OpenAIEmbedder(settings)
    return HashingEmbedder()
