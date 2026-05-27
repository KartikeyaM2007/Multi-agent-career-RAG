from __future__ import annotations

from sklearn.feature_extraction.text import HashingVectorizer


class LightweightEmbedder:
    """Small, dependency-light embedding facade for MVP demos.

    This does not require downloading a model. It gives deterministic vector features
    that are good enough for local prototype retrieval. Swap this for
    sentence-transformers or OpenAI embeddings when you move past MVP.
    """

    def __init__(self, n_features: int = 2048) -> None:
        self.vectorizer = HashingVectorizer(n_features=n_features, alternate_sign=False, norm="l2")

    def encode(self, texts: list[str]):
        return self.vectorizer.transform(texts)
