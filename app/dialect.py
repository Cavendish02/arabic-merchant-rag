"""Dialect -> MSA query expansion (Gulf + Egyptian).

The query keeps its original words and gains MSA equivalents, so a lexical
match is never lost, only added. Deterministic, instant and $0; an LLM
rewriter can sit behind the same interface later.

Caveat recorded in the README: this lexicon was written by the same person
who wrote the golden set, so the v0 gain is optimistic. The v0.1 questions
written after the lexicon are the held-out test.
"""

from __future__ import annotations

from app.normalize import normalize

# Raw dialect form -> MSA expansion. Keys are normalized at import time.
_RAW: dict[str, str] = {
    # wanting / ability
    "عايز": "أريد", "عاوز": "أريد", "عايزة": "أريد", "أبي": "أريد", "أبغى": "أريد",
    "ابغي": "أريد", "ودي": "أريد", "ينفع": "يمكن", "مينفعش": "لا يمكن", "يصير": "يمكن",
    "أقدر": "يمكنني", "تقدر": "يمكنك", "محتاج": "أحتاج المطلوب",
    # question words
    "إزاي": "كيف", "ازاي": "كيف", "وشلون": "كيف", "امتى": "متى", "إمتى": "متى",
    "فين": "أين", "وين": "أين", "ليه": "لماذا", "ليش": "لماذا", "إيه": "ماذا ما",
    "وش": "ماذا ما", "ايش": "ماذا ما", "كام": "كم", "بكام": "كم سعر قيمة",
    # time / degree
    "دلوقتي": "الآن", "الحين": "الآن", "اللحين": "الآن", "لين": "حتى", "لحد": "حتى",
    "جامد": "كثيرا", "واجد": "كثيرا", "وايد": "كثيرا", "قد": "مدة",
    # commerce nouns
    "أوردر": "طلب", "الأوردر": "الطلب", "اوردر": "طلب", "برفان": "عطر العطور",
    "البرفان": "العطر العطور", "ببلاش": "مجاني مجانا", "فلوس": "المبلغ",
    "فلوسي": "المبلغ استرداد", "الغرض": "المنتج", "أغراض": "منتجات", "الحاجة": "المنتج",
    "حاجة": "منتج", "كاش": "نقدا الدفع عند الاستلام", "المندوب": "مندوب التوصيل الاستلام",
    "موبايل": "جوال هاتف", "أونلاين": "إلكتروني", "الشرا": "الشراء", "مؤسستي": "منشأة",
    "شركتي": "منشأة", "بتاعتي": "", "بتاعي": "",
    # verbs (forms after diacritics are removed)
    "أرجع": "إرجاع", "ارجع": "إرجاع", "أرجعه": "إرجاع", "أرجعها": "إرجاع",
    "رجعت": "إرجاع", "ترجعون": "استرداد", "هترجعلي": "استرداد", "هترجعولي": "استرداد",
    "ترجع": "استرداد", "أبدله": "استبدال", "أبدلها": "استبدال", "أبدل": "استبدال",
    "ألغيه": "إلغاء", "ألغيها": "إلغاء", "ألغي": "إلغاء", "أقسط": "تقسيط دفعات",
    "قسط": "تقسيط دفعات", "أعدله": "تعديل", "أعدل": "تعديل", "أسوي": "أفعل",
    "أعمل": "أفعل", "ياخذ": "يستغرق مدة", "بياخد": "يستغرق مدة", "اتأخر": "تأخر",
    "بيزود": "رسوم إضافية", "يزيد": "رسوم إضافية", "معجبنيش": "لم يعجبني",
    "عجبني": "أعجبني", "مكسورة": "تالفة", "اتكسر": "تالف", "غلطت": "خطأ",
    "غلط": "خطأ", "هيدفع": "يتحمل تكلفة", "يدفع": "يتحمل تكلفة",
}

LEXICON: dict[str, str] = {normalize(k): v for k, v in _RAW.items()}


def expand(query: str) -> str:
    """Return the query plus MSA equivalents of any dialect words in it."""
    extra: list[str] = []
    for tok in normalize(query).replace("?", " ").replace(",", " ").split():
        for cand in (tok, tok[1:] if tok.startswith(("و", "ف")) and len(tok) > 3 else None):
            if cand and cand in LEXICON:
                if LEXICON[cand] and LEXICON[cand] not in extra:
                    extra.append(LEXICON[cand])
                break
    return f"{query} {' '.join(extra)}".strip() if extra else query


class RewritingRetriever:
    """Wrap any retriever: expand the query, then search."""

    def __init__(self, inner, rewrite=expand):
        self.inner, self.rewrite = inner, rewrite

    def search(self, query: str, k: int = 5):
        return self.inner.search(self.rewrite(query), k)
