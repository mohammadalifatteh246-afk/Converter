"""Tests for the directed timeline used to assemble pre-rendered clips."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

AUDIOBOOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIOBOOK))

import assemble  # noqa: E402
import director  # noqa: E402

LINES = [
    {"index": 1, "speaker_id": "narrator", "emotion": "Calm", "duration_seconds": 2.0,
     "audio_file": "a.wav"},
    {"index": 2, "speaker_id": "narrator", "emotion": "Calm", "duration_seconds": 1.0,
     "audio_file": "b.wav"},
    {"index": 3, "speaker_id": "fortune-teller", "emotion": "Hushed", "duration_seconds": 1.0,
     "audio_file": "c.wav"},
    {"index": 4, "speaker_id": "zhou-mingrui", "emotion": "Smug", "duration_seconds": 1.0,
     "inner_thought": True, "audio_file": "d.wav"},
]


def test_first_line_starts_at_zero_and_speaker_changes_get_longer_gaps() -> None:
    planned = assemble.plan_timeline(LINES)
    assert planned[0]["lead_gap_seconds"] == 0.0
    assert planned[0]["start_seconds"] == 0.0
    assert planned[1]["lead_gap_seconds"] == pytest.approx(
        director.SAME_SPEAKER_GAP + director.emotion_shape("Calm")[2]
    )
    assert planned[2]["lead_gap_seconds"] > planned[1]["lead_gap_seconds"]


def test_start_times_accumulate_gaps_and_durations() -> None:
    planned = assemble.plan_timeline(LINES)
    expected = 0.0
    for line in planned:
        expected += line["lead_gap_seconds"]
        assert line["start_seconds"] == pytest.approx(expected, abs=0.002)
        expected += line["duration_seconds"]


def test_only_inner_thought_lines_are_attenuated() -> None:
    planned = assemble.plan_timeline(LINES)
    assert [line["gain_db"] for line in planned[:3]] == [0.0, 0.0, 0.0]
    assert planned[3]["gain_db"] == director.INNER_THOUGHT_GAIN_DB


def test_missing_duration_is_rejected() -> None:
    with pytest.raises(KeyError, match="duration"):
        assemble.plan_timeline([{"index": 1, "speaker_id": "narrator"}])


def test_concat_inserts_exactly_the_directed_silence(tmp_path: Path) -> None:
    rate = 44100
    for name in ("a.wav", "b.wav"):
        sf.write(tmp_path / name, np.ones(rate, dtype=np.float32) * 0.5, rate)
    lines = assemble.plan_timeline(
        [
            {"index": 1, "speaker_id": "narrator", "emotion": "", "duration_seconds": 1.0,
             "audio_file": "a.wav"},
            {"index": 2, "speaker_id": "fortune-teller", "emotion": "", "duration_seconds": 1.0,
             "audio_file": "b.wav"},
        ]
    )
    report = assemble.concat_scene(lines, tmp_path, tmp_path / "scene.wav")
    expected = 1.0 + director.SPEAKER_CHANGE_GAP + 1.0
    assert report["duration_seconds"] == pytest.approx(expected, abs=0.01)
    assert report["sample_rate"] == rate


def test_master_chain_keeps_the_peak_ceiling_last() -> None:
    chain = assemble.master_chain(1.2)
    assert chain.endswith(assemble.MASTER_CEILING)
    assert "volume=+1.20dB" in chain
    assert chain.index("loudnorm") < chain.index("volume=")
    assert assemble.master_chain(0.0) == (
        f"{assemble.MASTER_PREFILTER},{assemble.MASTER_LOUDNESS},{assemble.MASTER_CEILING}"
    )


def test_scene_joins_can_override_the_default_gap() -> None:
    lines = [
        {"index": 1, "speaker_id": "narrator", "emotion": "", "duration_seconds": 1.0,
         "audio_file": "a.wav"},
        {"index": 2, "speaker_id": "narrator", "emotion": "Calm", "duration_seconds": 1.0,
         "audio_file": "b.wav", "lead_gap_override_seconds": 0.9},
    ]
    planned = assemble.plan_timeline(lines)
    assert planned[1]["lead_gap_seconds"] == 0.9
    assert planned[1]["start_seconds"] == pytest.approx(1.9)


def test_an_override_never_adds_silence_before_the_first_line() -> None:
    planned = assemble.plan_timeline(
        [{"index": 1, "speaker_id": "narrator", "emotion": "", "duration_seconds": 1.0,
          "audio_file": "a.wav", "lead_gap_override_seconds": 2.0}]
    )
    assert planned[0]["lead_gap_seconds"] == 0.0


def test_publish_delivery_copies_only_the_durable_files(tmp_path: Path) -> None:
    clips = tmp_path / "output"
    clips.mkdir()
    (clips / "ch99.mp3").write_bytes(b"mp3-bytes")
    (clips / "ch99-render.json").write_text("{}", encoding="utf-8")
    (clips / "ch99-master.wav").write_bytes(b"huge-master")
    (clips / "ch99-01-line.wav").write_bytes(b"per-line-clip")
    delivery = tmp_path / "delivery"

    record = assemble.publish_delivery("ch99", clips, delivery)

    copied = sorted(p.name for p in delivery.iterdir())
    assert copied == ["ch99-render.json", "ch99.mp3"]
    assert record["bytes"] == len(b"mp3-bytes")
    assert record["sha256"] == hashlib.sha256(b"mp3-bytes").hexdigest()
    assert record["delivered_files"] == copied


def test_publish_delivery_refuses_when_the_mp3_is_missing(tmp_path: Path) -> None:
    clips = tmp_path / "output"
    clips.mkdir()
    with pytest.raises(FileNotFoundError, match="ch99.mp3"):
        assemble.publish_delivery("ch99", clips, tmp_path / "delivery")
