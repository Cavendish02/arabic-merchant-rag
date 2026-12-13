from pathlib import Path

import pytest

from app.bm25 import BM25
from app.corpus import load_dir, split_markdown
from app.retrieval import BM25Retriever

CORPUS = Path(__file__).resolve().parent.parent / "data" / "corpus"

DOC = """# سياسة تجريبية
مقدمة لا تدخل في أي مادة.
## مادة 1: الشحن
الشحن مجاني فوق 200 ريال.
## مادة 2: الإرجاع
الإرجاع خلال 15 يومًا.
"""


def test_split_markdown_by_article():
    chunks = split_markdown("store/x", DOC)
    assert [c.id for c in chunks] == ["store/x#1", "store/x#2"]
    assert chunks[0].title == "الشحن"
    assert chunks[1].doc_title == "سياسة تجريبية"
    assert "مقدمة" not in chunks[0].text


def test_bm25_ranks_matching_doc_first():
    bm = BM25([["شحن", "مجاني"], ["ارجاع", "يوم"], ["شحن", "سريع", "شحن"]])
    top = bm.top_k(["ارجاع"], k=3)
    assert top[0][0] == 1
    assert len(top) == 1  # zero-score docs are dropped


def test_bm25_rejects_empty_corpus():
    with pytest.raises(ValueError):
        BM25([])


def test_store_corpus_loads_with_unique_ids():
    chunks = load_dir(CORPUS)
    ids = [c.id for c in chunks]
    assert len(ids) == len(set(ids)) >= 20


def test_retriever_finds_return_policy():
    r = BM25Retriever(load_dir(CORPUS))
    hits = r.search("مدة إرجاع المنتج", k=5)
    assert "store/returns#1" in [h.chunk.id for h in hits]
