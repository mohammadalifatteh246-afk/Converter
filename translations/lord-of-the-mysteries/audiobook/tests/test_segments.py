"""Tests for scene coverage, prosody profiles and pronunciation lineage."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

AUDIOBOOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIOBOOK))

from scene_manifest import (  # noqa: E402
    EMOTION_PROFILES,
    build_scenes,
    load_pronunciation,
    validate_scene_coverage,
)
from source import build_block_ledger, load_payload  # noqa: E402

BOOK = AUDIOBOOK.parent / "book"
PAYLOAD_PATH = BOOK / "docs-payload.json"
EXPECTED_SHA256 = "2360dde71d31a7583bf65d18cefac979c64adcef36af4ef6cc7251d6df3e7364"


def _ledger():
    return build_block_ledger(load_payload(PAYLOAD_PATH))


def test_scene_coverage_is_exact() -> None:
    blocks = _ledger()
    scenes = build_scenes(blocks)
    result = validate_scene_coverage(blocks, scenes)
    assert result["valid"] is True
    assert result["missing"] == []
    assert result["duplicates"] == []
    assert result["out_of_order"] == []
    assert result["block_count"] == len(blocks)


def test_scene_target_length() -> None:
    scenes = build_scenes(_ledger())
    for scene in scenes:
        if not scene["narrate"] or scene["role"] == "endnote":
            continue
        seconds = scene["estimated_seconds"]
        if not 60 <= seconds <= 120:
            assert scene["coherence_exception"]


def test_emotion_profiles_are_allowed() -> None:
    for scene in build_scenes(_ledger()):
        assert scene["emotion"] in EMOTION_PROFILES
        assert scene["speed"] == EMOTION_PROFILES[scene["emotion"]]["speed"]


def test_pronunciation_preserves_source(tmp_path: Path) -> None:
    payload = load_payload(PAYLOAD_PATH)
    before = hashlib.sha256(payload["text"].encode("utf-8")).hexdigest()
    path = tmp_path / "pronunciation.json"
    path.write_text(
        json.dumps(
            {
                "overrides": [
                    {
                        "source_text": "mar jayenge",
                        "spoken_text": "mar jayenge",
                        "devanagari_override": "मर जाएंगे",
                        "block_id": 58,
                        "reason": "Prevent the transliterator from rendering mar as मार.",
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    pronunciation = load_pronunciation(path)
    override = pronunciation["overrides"][0]
    assert {"source_text", "spoken_text", "block_id", "reason"} <= set(override)
    assert override["source_text"] in payload["text"]
    after = hashlib.sha256(payload["text"].encode("utf-8")).hexdigest()
    assert after == before == EXPECTED_SHA256
