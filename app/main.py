"""FastAPI service: /search (retrieval with citations), /ask (citation-checked generation), /health."""

from __future__ import annotations

import logging
import os
import time
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.corpus import load_dir
from app.retrieval import BM25Retriever

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parent.parent / "data" / "corpus"))

app = FastAPI(title="arabic-merchant-rag", version="0.0.1")


RETRIEVER = os.getenv("RETRIEVER", "bm25")  # bm25 | hybrid
EMBED_MODEL = os.getenv("EMBED_MODEL", "Omartificial-Intelligence-Space/GATE-AraBert-v1")
log = logging.getLogger("arabic-merchant-rag")


@lru_cache(maxsize=1)
def retriever():
    chunks = load_dir(DATA_DIR)
    bm25 = BM25Retriever(chunks)
    if RETRIEVER == "hybrid":
        try:
            from app.dense import DenseRetriever, HybridRetriever
            return HybridRetriever([bm25, DenseRetriever(chunks, EMBED_MODEL)])
        except Exception as e:  # ML deps or model missing: stay up on BM25
            log.warning("hybrid retriever unavailable (%s); falling back to BM25", e)
    return bm25


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    k: int = Field(default=5, ge=1, le=20)


class SearchHit(BaseModel):
    citation: str
    doc_title: str
    article_title: str
    text: str
    score: float


class SearchResponse(BaseModel):
    hits: list[SearchHit]
    latency_ms: float


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    k: int = Field(default=3, ge=1, le=8)


class AskResponse(BaseModel):
    answer: str
    citations: list[str]
    refused: bool
    sources: list[SearchHit]
    retrieval_ms: float
    generation_ms: float
    prompt_tokens: int
    output_tokens: int
    cost_usd: float = 0.0  # free tier (Groq) or local model


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    from app.generate import answer

    r = retriever()
    t0 = time.perf_counter()
    hits = r.search(req.question, req.k)
    retrieval_ms = round((time.perf_counter() - t0) * 1000, 2)
    a = answer(req.question, hits)
    cited = set(a.citations)
    return AskResponse(
        answer=a.text, citations=a.citations, refused=a.refused,
        sources=[SearchHit(citation=h.chunk.id, doc_title=h.chunk.doc_title, article_title=h.chunk.title,
                           text=h.chunk.text, score=round(h.score, 4)) for h in hits if h.chunk.id in cited],
        retrieval_ms=retrieval_ms, generation_ms=a.latency_ms,
        prompt_tokens=a.prompt_tokens, output_tokens=a.output_tokens,
    )


@app.get("/health")
def health() -> dict:
    r = retriever()
    return {"status": "ok", "chunks": len(load_dir(DATA_DIR)), "retriever": type(r).__name__}


@app.post("/search", response_model=SearchResponse)
def search(req: SearchRequest) -> SearchResponse:
    r = retriever()  # first call loads models; keep that out of the latency figure
    t0 = time.perf_counter()
    hits = r.search(req.query, req.k)
    return SearchResponse(
        hits=[
            SearchHit(citation=h.chunk.id, doc_title=h.chunk.doc_title,
                      article_title=h.chunk.title, text=h.chunk.text, score=round(h.score, 4))
            for h in hits
        ],
        latency_ms=round((time.perf_counter() - t0) * 1000, 2),
    )
