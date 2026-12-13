"""Arabic text normalization and tokenization.

Every step is a plain, testable function so retrieval experiments can switch
steps on or off and report a number for each choice.
"""

from __future__ import annotations

import re

# Harakat (U+064B..U+0652), dagger alef (U+0670) and Quranic marks (U+06D6..U+06ED).
_DIACRITICS = re.compile(r"[ً-ْٰۖ-ۭ]")
_TATWEEL = "ـ"
_ALEF_VARIANTS = re.compile(r"[آأإٱ]")  # آ أ إ ٱ -> ا
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_PUNCT = str.maketrans({"،": ",", "؛": ";", "؟": "?"})
_WS = re.compile(r"\s+")
_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)

# Clitic prefixes stripped from long tokens only, longest first.
_PREFIXES = ("وبال", "وال", "بال", "كال", "فال", "لل", "ال")
_MIN_STEM = 2

STOPWORDS = frozenset(
    {
        "في", "من", "علي", "الي", "عن", "مع", "هل", "ما", "ماذا", "او", "و", "ثم",
        "ان", "انا", "هو", "هي", "هذا", "هذه", "ذلك", "التي", "الذي", "لا", "لم",
        "كل", "اي", "قد", "كان", "يا", "عند", "بعد", "قبل", "اذا", "لو", "ده", "دي",
        "اللي", "ايش", "وش", "ايه", "انه", "لي", "ليا", "بس",
    }
)


def remove_diacritics(text: str) -> str:
    return _DIACRITICS.sub("", text)


def remove_tatweel(text: str) -> str:
    return text.replace(_TATWEEL, "")


def normalize_alef(text: str) -> str:
    return _ALEF_VARIANTS.sub("ا", text)


def normalize_yeh(text: str) -> str:
    """Alef maqsura -> yeh (ى -> ي)."""
    return text.replace("ى", "ي")


def normalize_teh_marbuta(text: str) -> str:
    """ة -> ه, so 'الضريبة' and 'الضريبه' match."""
    return text.replace("ة", "ه")


def normalize_hamza_seats(text: str) -> str:
    """ؤ -> و and ئ -> ي."""
    return text.replace("ؤ", "و").replace("ئ", "ي")


def normalize_digits(text: str) -> str:
    return text.translate(_DIGITS)


def normalize(text: str, *, hamza_seats: bool = True) -> str:
    """Full normalization pipeline used for indexing and querying."""
    text = remove_diacritics(text)
    text = remove_tatweel(text)
    text = normalize_alef(text)
    text = normalize_yeh(text)
    text = normalize_teh_marbuta(text)
    if hamza_seats:
        text = normalize_hamza_seats(text)
    text = normalize_digits(text)
    text = text.translate(_PUNCT)
    return _WS.sub(" ", text).strip().lower()


def strip_prefix(token: str) -> str:
    for p in _PREFIXES:
        if token.startswith(p) and len(token) - len(p) >= _MIN_STEM + 1:
            return token[len(p):]
    return token


def tokenize(text: str, *, stem: bool = True, drop_stopwords: bool = True) -> list[str]:
    tokens = _TOKEN.findall(normalize(text))
    out = []
    for t in tokens:
        if drop_stopwords and t in STOPWORDS:
            continue
        out.append(strip_prefix(t) if stem else t)
    return out
