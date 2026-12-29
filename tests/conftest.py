import math

import pytest

from videofaq.text import content_words

CONCEPTS = [
    {"payment", "checkout", "purchase", "refund"},
    {"outage", "down", "broken", "failure", "pause"},
    {"launch", "rollout", "release"},
    {"password", "login", "credentials"},
]


class ToyEmbedder:
    """Give words about the same concept the same direction. Runs without a model."""

    name = "toy"

    def __init__(self):
        self.documents = 0

    def embed_documents(self, texts):
        self.documents += len(texts)
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text):
        found = content_words(text)
        vector = [float(sum(w in c for w in found)) for c in CONCEPTS] + [0.1]
        return [v / math.hypot(*vector) for v in vector]


@pytest.fixture
def embedder():
    return ToyEmbedder()
