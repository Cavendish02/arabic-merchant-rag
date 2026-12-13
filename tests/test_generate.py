from app.corpus import Chunk
from app.generate import REFUSAL, answer, build_messages, check_citations
from app.retrieval import Hit


def _hit(cid: str, text: str = "نص") -> Hit:
    return Hit(Chunk(cid, cid.split("#")[0], 1, "عنوان", "doc", text), 1.0)


def test_prompt_wraps_passages_and_question():
    msgs = build_messages("كم مدة الإرجاع؟", [_hit("store/returns#1", "15 يومًا")])
    user = msgs[1]["content"]
    assert '<passage id="store/returns#1">' in user and "15 يومًا" in user
    assert user.endswith("سؤال العميل: كم مدة الإرجاع؟")


def test_valid_citation_kept():
    text, valid, dropped, refused = check_citations("خلال 15 يومًا [store/returns#1]", {"store/returns#1"})
    assert valid == ["store/returns#1"] and not dropped and not refused


def test_hallucinated_citation_dropped_and_refused():
    text, valid, dropped, refused = check_citations("نعم [store/fake#9]", {"store/returns#1"})
    assert refused and text == REFUSAL and dropped == ["store/fake#9"]


def test_answer_without_citation_is_refused():
    _, _, _, refused = check_citations("نعم ممكن", {"store/returns#1"})
    assert refused


def test_model_refusal_detected():
    _, valid, _, refused = check_citations(REFUSAL, {"store/returns#1"})
    assert refused and valid == []


def test_answer_uses_injected_chat_and_counts_tokens():
    def fake_chat(messages, max_tokens, timeout):
        return {"message": {"content": "200 ريال [store/shipping#3]"}, "prompt_eval_count": 50, "eval_count": 9}

    a = answer("كم الشحن؟", [_hit("store/shipping#3")], chat=fake_chat)
    assert a.citations == ["store/shipping#3"] and not a.refused
    assert (a.prompt_tokens, a.output_tokens) == (50, 9)


def test_no_hits_refuses_without_calling_model():
    def boom(*a, **k):
        raise AssertionError("should not be called")

    assert answer("سؤال", [], chat=boom).refused


def test_openai_request_shape(monkeypatch):
    import json

    from app import generate

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    req = generate.openai_request([{"role": "user", "content": "س"}], 50)
    body = json.loads(req.data)
    assert req.full_url.endswith("/chat/completions")
    assert req.get_header("Authorization") == "Bearer test-key"
    assert body["temperature"] == 0 and body["max_tokens"] >= 50


def test_openai_chat_retries_on_rate_limit():
    import io
    import json
    import urllib.error

    from app.generate import _openai_chat

    calls, waits = [], []
    ok = json.dumps({"choices": [{"message": {"content": "نعم [store/x#1]"}}],
                     "usage": {"prompt_tokens": 7, "completion_tokens": 3}}).encode()

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout):
        calls.append(req)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "rate", {"retry-after": "1.5"}, None)
        return Resp(ok)

    out = _openai_chat([], 10, 5, urlopen=fake_urlopen, sleep=waits.append)
    assert out == {"content": "نعم [store/x#1]", "prompt_tokens": 7, "output_tokens": 3}
    assert len(calls) == 2 and waits == [1.5]


def test_double_bracket_citation_normalized():
    text, valid, _, refused = check_citations("15 يومًا. [[store/returns#1]]", {"store/returns#1"})
    assert valid == ["store/returns#1"] and not refused and text == "15 يومًا. [store/returns#1]"
