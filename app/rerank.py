"""Cross-encoder reranking on top of any first-stage retriever."""

from __future__ import annotations

import os

from app.dense import chunk_text
from app.retrieval import Hit


class Reranker:
    def __init__(self, model_name: str, max_length: int = 512):
        os.environ.setdefault("USE_TF", "0")
        from sentence_transformers import CrossEncoder

        self.model = CrossEncoder(model_name, device="cpu", max_length=max_length)

    def rerank(self, query: str, hits: list[Hit], k: int = 5) -> list[Hit]:
        if not hits:
            return []
        scores = self.model.predict([(query, chunk_text(h.chunk)) for h in hits], batch_size=8)
        return rerank_by_scores(hits, [float(s) for s in scores], k)


def rerank_by_scores(hits: list[Hit], scores: list[float], k: int) -> list[Hit]:
    order = sorted(range(len(hits)), key=lambda i: scores[i], reverse=True)[:k]
    return [Hit(hits[i].chunk, scores[i]) for i in order]


class RerankedRetriever:
    """First stage returns `depth` candidates; the cross-encoder reorders them."""

    def __init__(self, first_stage, reranker: Reranker, depth: int = 20):
        self.first, self.reranker, self.depth = first_stage, reranker, depth

    def search(self, query: str, k: int = 5) -> list[Hit]:
        return self.reranker.rerank(query, self.first.search(query, self.depth), k)
