from __future__ import annotations

from dataclasses import dataclass

from app.bm25 import BM25
from app.corpus import Chunk
from app.normalize import tokenize


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class BM25Retriever:
    """Baseline retriever. Title is indexed with the body."""

    def __init__(self, chunks: list[Chunk], *, stem: bool = True):
        self.chunks, self.stem = chunks, stem
        self.index = BM25([tokenize(f"{c.title} {c.text}", stem=stem) for c in chunks])

    def search(self, query: str, k: int = 5) -> list[Hit]:
        q = tokenize(query, stem=self.stem)
        return [Hit(self.chunks[i], s) for i, s in self.index.top_k(q, k)]
