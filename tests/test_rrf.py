from app.corpus import Chunk
from app.dense import rrf
from app.retrieval import Hit


def _h(cid: str) -> Hit:
    return Hit(Chunk(cid, "d", 1, "", "", ""), 0.0)


def test_rrf_rewards_agreement():
    a = [_h("x"), _h("y"), _h("z")]
    b = [_h("y"), _h("w"), _h("x")]
    ids = [h.chunk.id for h in rrf([a, b], k=4)]
    assert ids[:2] == ["y", "x"]  # in both lists, near the top
    assert set(ids) == {"x", "y", "z", "w"}


def test_rerank_by_scores_reorders_and_cuts():
    from app.rerank import rerank_by_scores

    hits = [_h("a"), _h("b"), _h("c")]
    out = rerank_by_scores(hits, [0.1, 0.9, 0.5], k=2)
    assert [h.chunk.id for h in out] == ["b", "c"]
    assert out[0].score == 0.9


def test_rrf_respects_k():
    assert len(rrf([[_h(str(i)) for i in range(10)]], k=3)) == 3
