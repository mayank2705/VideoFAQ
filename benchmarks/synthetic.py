"""Test doubles for measuring mechanics. No trained parameters."""

from hashlib import blake2s

from videofaq.text import content_words


class HashEmbedder:
    name = "synthetic-hash-64"

    def embed_query(self, text):
        vector = [0.0] * 64
        for term in content_words(text):
            vector[blake2s(term.encode(), digest_size=1).digest()[0] % 64] += 1
        vector[-1] += 0.01
        return vector

    def embed_documents(self, texts):
        return [self.embed_query(t) for t in texts]


class Overlap:
    def score(self, query, passages):
        terms = set(content_words(query))
        return [len(terms.intersection(content_words(t))) for t in passages]
