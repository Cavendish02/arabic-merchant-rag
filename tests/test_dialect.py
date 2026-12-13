from app.dialect import LEXICON, RewritingRetriever, expand


def test_expand_adds_msa_and_keeps_original():
    q = "فتحت البرفان ومعجبنيش، ينفع أرجّعه؟"
    out = expand(q)
    assert out.startswith(q)
    for word in ("العطر", "يمكن", "إرجاع"):
        assert word in out


def test_expand_handles_gulf():
    out = expand("أبي أقسط على تابي، كم دفعة؟")
    assert "أريد" in out and "تقسيط" in out


def test_expand_strips_waw_prefix():
    assert "لم يعجبني" in expand("ومعجبنيش")


def test_msa_query_unchanged():
    q = "ما الحد الأدنى للطلب للحصول على شحن مجاني؟"
    assert expand(q) == q


def test_empty_expansions_are_skipped():
    assert LEXICON["بتاعتي"] == ""
    assert expand("الشركة بتاعتي") == "الشركة بتاعتي"


def test_rewriting_retriever_passes_rewritten_query():
    seen = []

    class Spy:
        def search(self, q, k=5):
            seen.append(q)
            return []

    RewritingRetriever(Spy()).search("عايز أرجّع الأوردر")
    assert "الطلب" in seen[0] and "أريد" in seen[0]
