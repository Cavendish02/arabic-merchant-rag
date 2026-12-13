from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["chunks"] > 0


def test_search_returns_citations():
    r = client.post("/search", json={"query": "رسوم الشحن", "k": 3})
    assert r.status_code == 200
    hits = r.json()["hits"]
    assert 0 < len(hits) <= 3
    assert hits[0]["citation"] == "store/shipping#3"


def test_hybrid_falls_back_to_bm25_when_model_fails(monkeypatch):
    import app.main as m

    monkeypatch.setattr(m, "RETRIEVER", "hybrid")
    monkeypatch.setattr(m, "EMBED_MODEL", "this/model-does-not-exist")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    m.retriever.cache_clear()
    try:
        assert client.get("/health").json()["retriever"] == "BM25Retriever"
    finally:
        m.retriever.cache_clear()


def test_ask_returns_only_cited_sources(monkeypatch):
    import app.generate as g

    def fake_chat(messages, max_tokens, timeout):
        return {"message": {"content": "الشحن مجاني فوق 200 ريال [store/shipping#3]"},
                "prompt_eval_count": 120, "eval_count": 12}

    monkeypatch.setattr(g, "_ollama_chat", fake_chat)
    orig = g.answer
    monkeypatch.setattr(g, "answer", lambda q, hits, **kw: orig(q, hits, chat=fake_chat))
    r = client.post("/ask", json={"question": "رسوم الشحن كم؟"}).json()
    assert r["citations"] == ["store/shipping#3"] and not r["refused"]
    assert [s["citation"] for s in r["sources"]] == ["store/shipping#3"]
    assert r["cost_usd"] == 0.0


def test_search_validates_input():
    assert client.post("/search", json={"query": ""}).status_code == 422
