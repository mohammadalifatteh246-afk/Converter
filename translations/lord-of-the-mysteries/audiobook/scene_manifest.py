"""Scene construction, prosody profiles and pronunciation-ledger validation."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

EMOTION_PROFILES: dict[str, dict[str, float]] = {
    "baseline": {"speed": 0.95},
    "suspense": {"speed": 0.88},
    "pain": {"speed": 0.92},
    "anger": {"speed": 1.00},
    "sadness": {"speed": 0.85},
    "excitement": {"speed": 1.08},
    "reveal": {"speed": 0.82},
    "whisper": {"speed": 0.80},
}

# Ordered emotional arcs from the approved design. ``until`` is the relative
# scene position at which the next profile begins.
CHAPTER_RULES: dict[int, dict[str, Any]] = {
    1: {
        "arc": [
            {"emotion": "pain", "until": 0.25},
            {"emotion": "suspense", "until": 0.55},
            {"emotion": "reveal", "until": 0.75},
            {"emotion": "suspense", "until": 1.01},
        ]
    },
    2: {
        "arc": [
            {"emotion": "pain", "until": 0.20},
            {"emotion": "baseline", "until": 0.70},
            {"emotion": "excitement", "until": 0.90},
            {"emotion": "baseline", "until": 1.01},
        ]
    },
    3: {
        "arc": [
            {"emotion": "baseline", "until": 0.40},
            {"emotion": "sadness", "until": 0.70},
            {"emotion": "baseline", "until": 1.01},
        ]
    },
    4: {
        "arc": [
            {"emotion": "baseline", "until": 0.40},
            {"emotion": "excitement", "until": 0.65},
            {"emotion": "suspense", "until": 1.01},
        ]
    },
    5: {
        "arc": [
            {"emotion": "baseline", "until": 0.30},
            {"emotion": "whisper", "until": 0.60},
            {"emotion": "reveal", "until": 0.80},
            {"emotion": "suspense", "until": 1.01},
        ]
    },
}

_WORD_RE = re.compile(r"\b[\w’'-]+\b", re.UNICODE)
_TARGET_MIN_WORDS = 130  # about 60 seconds at 130 WPM
_TARGET_MAX_WORDS = 260  # about 120 seconds at 130 WPM
_WORDS_PER_SECOND = 130 / 60


def _word_count(text: str) -> int:
    return len(_WORD_RE.findall(text))


def _emotion_for_position(chapter: int, position: float, rules: dict) -> str:
    for step in rules[chapter]["arc"]:
        if position < step["until"]:
            return step["emotion"]
    return rules[chapter]["arc"][-1]["emotion"]


def _scene_record(
    scene_id: str,
    blocks: list[dict],
    *,
    chapter: int,
    role: str,
    narrate: bool,
    emotion: str,
    coherence_exception: str | None = None,
) -> dict:
    canonical_text = "".join(block["text"] for block in blocks)
    words = _word_count(canonical_text)
    return {
        "scene_id": scene_id,
        "chapter": chapter,
        "role": role,
        "narrate": narrate,
        "block_ids": [block["block_id"] for block in blocks],
        "text": canonical_text.strip(),
        "source_text_sha256": hashlib.sha256(canonical_text.encode("utf-8")).hexdigest(),
        "emotion": emotion,
        "speed": EMOTION_PROFILES[emotion]["speed"],
        "word_count": words,
        "estimated_seconds": round(words / _WORDS_PER_SECOND, 2),
        "coherence_exception": coherence_exception,
    }


def build_scenes(blocks: list[dict], chapter_rules: dict | None = None) -> list[dict]:
    """Group canonical blocks into coherent, source-ordered scenes."""

    rules = chapter_rules or CHAPTER_RULES
    scenes: list[dict] = []

    front = [block for block in blocks if block["chapter"] == 0]
    if front:
        scenes.append(
            _scene_record(
                "front-s01",
                front,
                chapter=0,
                role="front_matter",
                narrate=False,
                emotion="baseline",
                coherence_exception="front matter is retained for coverage but not narrated",
            )
        )

    for chapter in sorted({block["chapter"] for block in blocks if block["chapter"] > 0}):
        chapter_blocks = [
            block
            for block in blocks
            if block["chapter"] == chapter and not block["footnote"]
        ]
        groups: list[list[dict]] = []
        current: list[dict] = []
        current_words = 0

        for block in chapter_blocks:
            block_words = _word_count(block["text"])
            if current and current_words >= _TARGET_MIN_WORDS:
                if current_words + block_words > _TARGET_MAX_WORDS:
                    groups.append(current)
                    current = []
                    current_words = 0
            if not current and block_words > _TARGET_MAX_WORDS:
                groups.append([block])
                continue
            current.append(block)
            current_words += block_words
            if current_words >= _TARGET_MAX_WORDS:
                groups.append(current)
                current = []
                current_words = 0
        if current:
            groups.append(current)

        chapter_scenes: list[dict] = []
        for index, group in enumerate(groups, start=1):
            position = (index - 1) / max(len(groups), 1)
            emotion = _emotion_for_position(chapter, position, rules)
            words = _word_count("".join(block["text"] for block in group))
            seconds = words / _WORDS_PER_SECOND
            exception = None
            if seconds < 60:
                exception = "short coherent scene or chapter remainder"
            elif seconds > 120:
                exception = "oversized canonical paragraph or coherent remainder"
            chapter_scenes.append(
                _scene_record(
                    f"ch{chapter:02d}-s{index:02d}",
                    group,
                    chapter=chapter,
                    role="body",
                    narrate=True,
                    emotion=emotion,
                    coherence_exception=exception,
                )
            )
        scenes.extend(chapter_scenes)

        footnotes = [block for block in blocks if block["chapter"] == chapter and block["footnote"]]
        if footnotes:
            scenes.append(
                _scene_record(
                    f"ch{chapter:02d}-endnote",
                    footnotes,
                    chapter=chapter,
                    role="endnote",
                    narrate=True,
                    emotion="baseline",
                    coherence_exception="endnote retained as a separate source block",
                )
            )

    return scenes


def validate_scene_coverage(blocks: list[dict], scenes: list[dict]) -> dict:
    """Verify that every canonical block appears exactly once and in order."""

    expected = [block["block_id"] for block in blocks]
    observed = [block_id for scene in scenes for block_id in scene["block_ids"]]
    expected_set = set(expected)
    counts: dict[int, int] = {}
    for block_id in observed:
        counts[block_id] = counts.get(block_id, 0) + 1
    missing = sorted(expected_set - set(observed))
    duplicates = sorted(block_id for block_id, count in counts.items() if count > 1)
    out_of_order = [
        {"previous": previous, "next": current}
        for previous, current in zip(observed, observed[1:])
        if current < previous
    ]
    return {
        "valid": not missing and not duplicates and not out_of_order and len(observed) == len(expected),
        "block_count": len(expected),
        "scene_count": len(scenes),
        "observed_block_count": len(observed),
        "missing": missing,
        "duplicates": duplicates,
        "out_of_order": out_of_order,
    }


def load_pronunciation(path: Path) -> dict:
    """Load and validate source-scoped pronunciation overrides."""

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("overrides"), list):
        raise ValueError(f"{path} must contain an overrides list")
    required = {"source_text", "spoken_text", "block_id", "reason"}
    for index, override in enumerate(data["overrides"]):
        if not isinstance(override, dict) or not required <= set(override):
            raise ValueError(f"invalid pronunciation override at index {index}")
        if not isinstance(override["block_id"], int):
            raise ValueError(f"block_id must be an integer at index {index}")
        if not override["source_text"] or not override["spoken_text"]:
            raise ValueError(f"empty pronunciation text at index {index}")
    return data


def write_scene_manifest(payload: dict, output_path: Path) -> list[dict]:
    """Build and save scenes.json from a canonical payload."""

    from source import build_block_ledger

    scenes = build_scenes(build_block_ledger(payload))
    output_path = Path(output_path)
    output_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "source_text_sha256": hashlib.sha256(
                    payload["text"].encode("utf-8")
                ).hexdigest(),
                "emotion_profiles": EMOTION_PROFILES,
                "scenes": scenes,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return scenes
