"""Tests for the local Kokoro renderer and pilot manifest."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

AUDIOBOOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIOBOOK))

import render_kokoro  # noqa: E402
from scene_manifest import build_scenes  # noqa: E402
from source import build_block_ledger, load_payload  # noqa: E402

# The rejected Kokoro renderer still hashes its pinned ONNX weights for
# provenance, and those weights live under the ignored, non-persistent
# output/ directory. Skip rather than fail when the download is absent.
pytestmark = pytest.mark.skipif(
    not render_kokoro.MODEL_PATH.is_file(),
    reason=f"pinned Kokoro model is not present at {render_kokoro.MODEL_PATH}",
)


class FakeKokoro:
    def __init__(self, failures: int = 0):
        self.calls: list[dict] = []
        self.failures = failures

    def create(self, text: str, **kwargs):
        self.calls.append({"text": text, **kwargs})
        if len(self.calls) <= self.failures:
            raise RuntimeError("transient render failure")
        return np.zeros(2400, dtype=np.float32), 24000


def _scene() -> dict:
    return {
        "scene_id": "test-s01",
        "text": "Dard! Kitna dard!",
        "source_text_sha256": "source-hash",
        "block_ids": [4],
        "speed": 0.92,
        "emotion": "pain",
    }


def _patch_engine(monkeypatch: pytest.MonkeyPatch, engine: FakeKokoro) -> None:
    monkeypatch.setattr(render_kokoro, "get_engine", lambda: engine)
    monkeypatch.setattr(
        render_kokoro,
        "to_devanagari",
        lambda text, model_dir, preserve_phrases=None: text,
    )


def test_renderer_uses_only_supported_parameters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = FakeKokoro()
    _patch_engine(monkeypatch, engine)
    render_kokoro.render_scene(
        _scene(),
        "hm_omega",
        tmp_path / "scene.wav",
        tmp_path / "scene.json",
        pronunciation={"overrides": [], "preserve_phrases": []},
    )
    assert len(engine.calls) == 1
    assert engine.calls[0]["voice"] == "hm_omega"
    assert engine.calls[0]["speed"] == 0.92
    assert engine.calls[0]["lang"] == "hi"
    assert not {"ssml", "emotion", "pitch", "volume"} & set(engine.calls[0])


def test_renderer_writes_audio_and_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = FakeKokoro()
    _patch_engine(monkeypatch, engine)
    audio_path = tmp_path / "scene.wav"
    record_path = tmp_path / "scene.json"
    record = render_kokoro.render_scene(
        _scene(),
        "hm_psi",
        audio_path,
        record_path,
        pronunciation={"overrides": [], "preserve_phrases": []},
    )
    assert audio_path.is_file() and audio_path.stat().st_size > 44
    assert json.loads(record_path.read_text(encoding="utf-8")) == record
    assert record["voice"] == "hm_psi"
    assert record["attempts"] == 1
    assert record["sample_rate"] == 24000
    assert record["duration_seconds"] == pytest.approx(0.1)
    assert record["source_text_sha256"] == "source-hash"
    assert record["word_boundary_timestamps"] is False


def test_renderer_retries_transient_failure_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = FakeKokoro(failures=1)
    _patch_engine(monkeypatch, engine)
    audio_path = tmp_path / "scene.wav"
    record = render_kokoro.render_scene(
        _scene(),
        "hm_omega",
        audio_path,
        tmp_path / "scene.json",
        pronunciation={"overrides": [], "preserve_phrases": []},
    )
    assert len(engine.calls) == 2
    assert record["attempts"] == 2
    assert audio_path.is_file()
    assert list(tmp_path.glob("*.tmp")) == []


def test_renderer_prevents_clipping(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = FakeKokoro()
    monkeypatch.setattr(
        engine,
        "create",
        lambda text, **kwargs: (np.full(2400, 2.0, dtype=np.float32), 24000),
    )
    _patch_engine(monkeypatch, engine)
    audio_path = tmp_path / "scene.wav"
    record = render_kokoro.render_scene(
        _scene(),
        "hm_omega",
        audio_path,
        tmp_path / "scene.json",
        pronunciation={"overrides": [], "preserve_phrases": []},
    )
    samples, sample_rate = render_kokoro.sf.read(audio_path, dtype="float32")
    assert sample_rate == 24000
    assert float(np.max(np.abs(samples))) <= 0.841
    assert record["raw_peak"] > 1.0
    assert record["peak"] <= 0.841


def test_pilot_manifest_has_three_excerpts_two_voices() -> None:
    payload = load_payload(AUDIOBOOK.parent / "book" / "docs-payload.json")
    scenes = build_scenes(build_block_ledger(payload))
    manifest = render_kokoro.build_pilot_manifest(scenes, ["hm_omega", "hm_psi"])
    assert len(manifest) == 6
    assert {entry["voice"] for entry in manifest} == {"hm_omega", "hm_psi"}
    assert len({entry["excerpt_id"] for entry in manifest}) == 3
    assert len({entry["pilot_id"] for entry in manifest}) == 6
    for entry in manifest:
        assert 15 <= entry["word_count"] <= 85
        assert entry["source_text_sha256"]
