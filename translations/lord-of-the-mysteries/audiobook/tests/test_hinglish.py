"""Tests for deterministic Roman-Hinglish to Devanagari preprocessing."""

from __future__ import annotations

import sys
from pathlib import Path

AUDIOBOOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIOBOOK))

from hinglish import to_devanagari  # noqa: E402


class StubXlit:
    def translit_word(self, word: str) -> str:
        return {
            "kya": "क्या",
            "kaise": "कैसे",
            "hai": "है",
            "pehla": "पहला",
            "qadam": "कदम",
            "liye": "लिए",
            "chant": "चैंट",
            "kiya": "किया",
        }.get(word.lower(), word)


def test_hinglish_transliterates_roman_hindi() -> None:
    result = to_devanagari(
        "kya kaise hai",
        model_dir=Path("unused"),
        engine=StubXlit(),
    )
    assert result == "क्या कैसे है"


def test_hinglish_preserves_english_mantra_phrase() -> None:
    mantra = "The Immortal Lord of Heaven and Earth for Blessings"
    result = to_devanagari(
        f"pehla qadam liye chant kiya, “{mantra}.”",
        model_dir=Path("unused"),
        engine=StubXlit(),
        preserve_phrases=[mantra],
    )
    assert mantra in result
    assert "पहला कदम लिए चैंट किया" in result


def test_hinglish_is_idempotent_for_devanagari() -> None:
    text = "क्या कैसे है"
    assert to_devanagari(text, model_dir=Path("unused"), engine=StubXlit()) == text


def test_hinglish_applies_high_confidence_function_word_overrides() -> None:
    result = to_devanagari(
        "main woh palta",
        model_dir=Path("unused"),
        engine=StubXlit(),
    )
    assert result == "मैं वो पलटा"
