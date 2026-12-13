import pytest

from app.normalize import normalize, strip_prefix, tokenize


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("مُحَمَّدٌ", "محمد"),               # diacritics
        ("الضريـــبة", "الضريبه"),           # tatweel + teh marbuta
        ("أإآٱ", "اااا"),                   # alef variants
        ("مستشفى", "مستشفي"),               # alef maqsura
        ("مسؤول شاطئ", "مسوول شاطي"),       # hamza seats
        ("١٥ يوماً", "15 يوما"),             # Arabic-Indic digits + tanween
        ("۲۰۰", "200"),                     # Persian digits
        ("كيف؟  نعم،  لا", "كيف? نعم, لا"),  # punctuation + spaces
        ("Apple Pay", "apple pay"),
    ],
)
def test_normalize(raw, expected):
    assert normalize(raw) == expected


def test_hamza_seats_can_be_disabled():
    assert normalize("مسؤول", hamza_seats=False) == "مسؤول"


def test_strip_prefix_keeps_short_words():
    assert strip_prefix("الشحن") == "شحن"
    assert strip_prefix("والفاتوره") == "فاتوره"
    assert strip_prefix("الي") == "الي"  # too short to strip


def test_tokenize_drops_stopwords_and_matches_variants():
    assert tokenize("هل يمكن إرجاع المنتج؟") == ["يمكن", "ارجاع", "منتج"]
    assert tokenize("الفاتورة") == tokenize("فاتوره")


def test_tokenize_without_stemming():
    assert tokenize("الشحن مجاني", stem=False) == ["الشحن", "مجاني"]
