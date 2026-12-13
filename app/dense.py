"""Dense retrieval (sentence-transformers) and Reciprocal Rank Fusion.

Heavy imports are lazy so the API and CI work without torch installed.
Embeddings are cached on disk per (model, corpus hash).
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from app.corpus import Chunk
from app.normalize import normalize
from app.retrieval import Hit

CACHE = Path(os.getenv("EMB_CACHE", Path(__file__).resolve().parent.parent / "data" / "cache"))


def chunk_text(c: Chunk) -> str:
    return f"{c.title}\n{c.text}"


class DenseRetriever:
    def __init__(self, chunks: list[Chunk], model_name: str, *, normalize_text: bool = False,
                 query_prefix: str = "", doc_prefix: str = ""):
        os.environ.setdefault("USE_TF", "0")
        import numpy as np
        from sentence_transformers import SentenceTransformer

        self.np, self.chunks = np, chunks
        self.prep = normalize if normalize_text else (lambda s: s)
        self.qp, self.dp = query_prefix, doc_prefix
        self.model = SentenceTransformer(model_name, device="cpu")
        texts = [self.dp + self.prep(chunk_text(c)) for c in chunks]
        key = hashlib.sha256(("\x00".join([model_name, *texts])).encode()).hexdigest()[:16]
        path = CACHE / f"{model_name.replace('/', '__')}-{key}.npy"
        if path.exists():
            self.emb = np.load(path)
        else:
            self.emb = self.model.encode(texts, normalize_embeddings=True, batch_size=8)
            CACHE.mkdir(parents=True, exist_ok=True)
            np.save(path, self.emb)

    def search(self, query: str, k: int = 5) -> list[Hit]:
        q = self.model.encode([self.qp + self.prep(query)], normalize_embeddings=True)[0]
        sims = self.emb @ q
        order = self.np.argsort(-sims)[:k]
        return [Hit(self.chunks[i], float(sims[i])) for i in order]


def rrf(rankings: list[list[Hit]], k: int = 10, c: int = 60) -> list[Hit]:
    """Reciprocal Rank Fusion: score = sum 1/(c + rank). c=60 is the usual default."""
    scores: dict[str, float] = {}
    by_id: dict[str, Chunk] = {}
    for hits in rankings:
        for rank, h in enumerate(hits, 1):
            scores[h.chunk.id] = scores.get(h.chunk.id, 0.0) + 1.0 / (c + rank)
            by_id[h.chunk.id] = h.chunk
    best = sorted(scores, key=scores.get, reverse=True)[:k]
    return [Hit(by_id[i], scores[i]) for i in best]


class HybridRetriever:
    def __init__(self, retrievers: list, depth: int = 20):
        self.retrievers, self.depth = retrievers, depth

    def search(self, query: str, k: int = 5) -> list[Hit]:
        return rrf([r.search(query, self.depth) for r in self.retrievers], k=k)
