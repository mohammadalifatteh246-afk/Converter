"""Deterministic Roman-Hinglish preprocessing for the local Kokoro renderer.

The neural transliterator is AI4Bharat IndicXlit (MIT), exported to INT8 ONNX by
``parikshitpanchal/language_transliteration`` at commit
``34972985155e0b2028da0dc431abaa7d030bf572``. The small greedy decoder below is
an independent adaptation of the published export contract. Canonical source
text is never modified; this module only produces spoken-text input.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Protocol

_TOKEN_RE = re.compile(r"([A-Za-z]+|[ऀ-ॿ]+|\d+|\s+|.)")
_DEVANAGARI_RANGE = (0x0900, 0x097F)

# High-confidence corrections for frequent Hinglish spellings that the base
# transliterator renders ambiguously. Source-specific pronunciation decisions
# still belong in the pronunciation ledger, not in this table.
_FUNCTION_WORD_OVERRIDES = {
    "aa": "आ",
    "hu": "हूँ",
    "mai": "मैं",
    "main": "मैं",
    "tu": "तू",
    "woh": "वो",
    "wo": "वो",
    "palta": "पलटा",
    "me": "में",
    "mein": "में",
    "ko": "को",
    "ki": "की",
    "ka": "का",
    "ke": "के",
    "se": "से",
    "ne": "ने",
    "par": "पर",
    "aur": "और",
    "ya": "या",
    "to": "तो",
    "toh": "तो",
    "yeh": "यह",
    "yah": "यह",
    "is": "इस",
    "us": "उस",
    "jo": "जो",
    "bhi": "भी",
    "hi": "ही",
    "hai": "है",
    "hain": "हैं",
    "ho": "हो",
    "tha": "था",
    "thi": "थी",
    "the": "थे",
    "raha": "रहा",
    "rahi": "रही",
    "rahe": "रहे",
    "gayi": "गई",
    "gaye": "गए",
    "hui": "हुई",
    "hue": "हुए",
    "padi": "पड़ी",
    "pade": "पड़े",
    "kuch": "कुछ",
    "bhar": "भर",
    "minute": "मिनट",
    "minutes": "मिनट",
    "chant": "चैंट",
    "mann": "मन",
    "bhasha": "भाषा",
    "halchal": "हलचल",
    "syahi": "स्याही",
    "kamra": "कमरा",
    "kamre": "कमरे",
    "suee": "सुई",
    "murabbe": "मुरब्बा",
}


class Transliterator(Protocol):
    def translit_word(self, word: str) -> str: ...


class OnnxIndicXlit:
    """Minimal CPU-only greedy decoder for the pinned Hindi ONNX export."""

    def __init__(self, model_dir: Path):
        import numpy as np
        import onnxruntime as ort

        self.np = np
        model_dir = Path(model_dir)
        required = [
            "encoder.int8.onnx",
            "decoder.int8.onnx",
            "model_config.json",
            "src_vocab.json",
            "tgt_vocab.json",
        ]
        missing = [name for name in required if not (model_dir / name).is_file()]
        if missing:
            raise FileNotFoundError(
                f"missing IndicXlit files in {model_dir}: {missing}; "
                "run setup_local_engine.py first"
            )

        self.cfg = json.loads((model_dir / "model_config.json").read_text(encoding="utf-8"))
        self.src_vocab = json.loads((model_dir / "src_vocab.json").read_text(encoding="utf-8"))
        self.tgt_vocab = json.loads((model_dir / "tgt_vocab.json").read_text(encoding="utf-8"))
        self.s2i = {token: index for index, token in enumerate(self.src_vocab)}
        self._cache: dict[str, str] = {}

        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.enc_sess = ort.InferenceSession(
            str(model_dir / "encoder.int8.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self.dec_sess = ort.InferenceSession(
            str(model_dir / "decoder.int8.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

    def translit_word(self, word: str) -> str:
        key = word.lower()
        if key in self._cache:
            return self._cache[key]
        if not key:
            return word

        np = self.np
        ids = [self.cfg["src_lang_token_idx"]] + [
            self.s2i[char] for char in key if char in self.s2i
        ] + [self.cfg["src_eos_idx"]]
        if len(ids) == 2:
            return word

        encoder_out, encoder_mask = self.enc_sess.run(
            None, {"src_tokens": np.array([ids], dtype=np.int64)}
        )
        previous = np.array([[self.cfg["decoder_start_token_idx"]]], dtype=np.int64)
        emitted: list[int] = []
        for _ in range(48):
            logits, = self.dec_sess.run(
                None,
                {
                    "prev_output_tokens": previous,
                    "encoder_out": encoder_out,
                    "encoder_padding_mask": encoder_mask,
                },
            )
            scores = logits[0].copy()
            scores[self.cfg["tgt_pad_idx"]] = -np.inf
            scores[self.cfg["tgt_unk_idx"]] = -np.inf
            next_token = int(scores.argmax())
            if next_token == self.cfg["tgt_eos_idx"]:
                break
            emitted.append(next_token)
            previous = np.concatenate([previous, [[next_token]]], axis=1)

        result = "".join(
            self.tgt_vocab[index]
            for index in emitted
            if not self.tgt_vocab[index].startswith("<")
            and not self.tgt_vocab[index].startswith("__")
        )
        result = result or word
        self._cache[key] = result
        return result


def _is_devanagari_token(token: str) -> bool:
    has_devanagari = any(
        _DEVANAGARI_RANGE[0] <= ord(char) <= _DEVANAGARI_RANGE[1] for char in token
    )
    has_ascii_alpha = any(char.isascii() and char.isalpha() for char in token)
    return has_devanagari and not has_ascii_alpha


def _is_ascii_alpha_token(token: str) -> bool:
    return bool(token) and all(
        char.isascii() and (char.isalpha() or char == "'") for char in token
    )


def _protect_phrases(text: str, phrases: list[str] | None) -> tuple[str, dict[str, str]]:
    if not phrases:
        return text, {}
    protected: dict[str, str] = {}
    for phrase in sorted(set(phrases), key=len, reverse=True):
        if not phrase:
            continue
        placeholder = f"\ue000{len(protected)}\ue001"
        text = text.replace(phrase, placeholder)
        protected[placeholder] = phrase
    return text, protected


def to_devanagari(
    text: str,
    model_dir: Path,
    *,
    engine: Transliterator | None = None,
    preserve_phrases: list[str] | None = None,
) -> str:
    """Convert Roman Hinglish to Devanagari while preserving listed phrases."""

    if not text:
        return text
    if engine is None:
        engine = OnnxIndicXlit(Path(model_dir))

    working, protected = _protect_phrases(text, preserve_phrases)
    output: list[str] = []
    for match in _TOKEN_RE.finditer(working):
        token = match.group(0)
        if token.isspace() or _is_devanagari_token(token):
            output.append(token)
        elif _is_ascii_alpha_token(token):
            key = token.lower().strip("'")
            if key in _FUNCTION_WORD_OVERRIDES:
                output.append(_FUNCTION_WORD_OVERRIDES[key])
            else:
                output.append(engine.translit_word(key))
        else:
            output.append(token)

    result = "".join(output)
    for placeholder, phrase in protected.items():
        result = result.replace(placeholder, phrase)
    return result
