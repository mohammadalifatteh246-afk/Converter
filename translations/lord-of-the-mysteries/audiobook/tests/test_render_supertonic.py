"""Tests for the native-Hindi Supertonic pilot renderer."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

AUDIOBOOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIOBOOK))

import render_supertonic  # noqa: E402
from scene_manifest import build_scenes  # noqa: E402
from source import build_block_ledger, load_payload  # noqa: E402


class FakeTTS:
    sample_rate = 44100

    def __init__(self, peak: float = 0.5):
        self.calls: list[dict] = []
        self.peak = peak

    def get_voice_style(self, voice: str):
        return voice

    def synthesize(self, text: str, **kwargs):
        self.calls.append({"text": text, **kwargs})
        samples = np.full((1, 4410), self.peak, dtype=np.float32)
        return samples, np.array([0.1], dtype=np.float32)


def _scenes() -> list[dict]:
    payload = load_payload(AUDIOBOOK.parent / "book" / "docs-payload.json")
    return build_scenes(build_block_ledger(payload))


def _patch_engine(monkeypatch: pytest.MonkeyPatch, engine: FakeTTS) -> None:
    monkeypatch.setattr(render_supertonic, "get_engine", lambda: engine)


def test_manifest_keeps_canonical_source_and_candidate_spoken_text() -> None:
    manifest = render_supertonic.build_pilot_manifest(_scenes())
    assert [entry["excerpt_id"] for entry in manifest] == ["pain", "reveal", "ritual"]
    assert manifest[0]["text"].startswith("Dard!\nKitna dard!")
    assert "Zhou Mingrui" in manifest[0]["text"]
    assert "झोउ मिंगरुई" in manifest[0]["spoken_segments"][0]["text"]
    assert manifest[2]["spoken_segments"][-1] == {
        "lang": "en",
        "text": "The Immortal Lord of Heaven and Earth for Blessings.",
    }
    for entry in manifest:
        assert entry["pronunciation_status"] == "candidate; requires user listening approval"
        assert entry["source_text_sha256"]
        assert entry["spoken_text_sha256"]


def test_renderer_uses_only_supported_supertonic_parameters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = FakeTTS()
    _patch_engine(monkeypatch, engine)
    record = render_supertonic.render_segment(
        "दर्द! <breath>",
        lang="hi",
        voice="M1",
        speed=0.92,
        output_path=tmp_path / "segment.wav",
        record_path=tmp_path / "segment.json",
    )
    assert len(engine.calls) == 1
    call = engine.calls[0]
    assert call["lang"] == "hi"
    assert call["speed"] == 0.92
    assert call["total_steps"] == 12
    assert call["silence_duration"] == 0.25
    assert not {"ssml", "emotion", "pitch", "volume"} & set(call)
    assert record["direct_emotion_control"] is False
    assert record["word_boundary_timestamps"] is False
    assert json.loads((tmp_path / "segment.json").read_text(encoding="utf-8")) == record


def test_renderer_prevents_clipping(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = FakeTTS(peak=2.0)
    _patch_engine(monkeypatch, engine)
    record = render_supertonic.render_segment(
        "दर्द!", lang="hi", voice="M2", speed=0.9,
        output_path=tmp_path / "segment.wav", record_path=tmp_path / "segment.json",
    )
    samples, sample_rate = render_supertonic.sf.read(tmp_path / "segment.wav", dtype="float32")
    assert sample_rate == 44100
    assert float(np.max(np.abs(samples))) <= 0.841
    assert record["raw_peak"] == 2.0
    assert record["peak"] <= 0.841


def test_render_excerpt_preserves_language_segment_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = FakeTTS()
    _patch_engine(monkeypatch, engine)
    entry = render_supertonic.build_pilot_manifest(_scenes())[2]
    record = render_supertonic.render_excerpt(
        entry, "M3", tmp_path, total_steps=12
    )
    assert [call["lang"] for call in engine.calls] == ["hi", "en"]
    assert engine.calls[-1]["text"] == "The Immortal Lord of Heaven and Earth for Blessings."
    assert len(record["segments"]) == 2
    assert record["duration_seconds"] >= 0.2
    assert (tmp_path / f"{entry['filename_base']}-M3.wav").is_file()


def test_comparison_has_audible_option_labels(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = FakeTTS()
    _patch_engine(monkeypatch, engine)
    clip = tmp_path / "voice-M1.wav"
    render_supertonic._atomic_write_wav(np.zeros(4410, dtype=np.float32), 44100, clip)
    report = render_supertonic.build_comparison(
        ["M1"], {"M1": clip}, tmp_path / "comparison.wav", tmp_path / "comparison.json"
    )
    assert engine.calls[0]["text"] == "Option M one."
    assert engine.calls[0]["lang"] == "en"
    assert report["options"][0]["voice"] == "M1"
    assert report["options"][0]["start_seconds"] == pytest.approx(0.7)
    assert (tmp_path / "comparison.wav").is_file()
