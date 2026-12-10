"""Tests for FFmpeg loudness measurement, mastering and QA gates."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

AUDIOBOOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIOBOOK))

import qa  # noqa: E402


FFPROBE_JSON = json.dumps(
    {
        "streams": [
            {"codec_name": "pcm_s24le", "sample_rate": "24000", "channels": 1}
        ],
        "format": {"duration": "12.345"},
    }
)


def _loudness_json(integrated: str, true_peak: str) -> str:
    return (
        '{\n  "input_i": "'
        + integrated
        + '",\n  "input_tp": "'
        + true_peak
        + '",\n  "input_lra": "7.00",\n  "input_thresh": "-30.00",\n'
        '  "output_i": "-14.00",\n  "output_tp": "-1.00",\n'
        '  "output_lra": "7.00",\n  "output_thresh": "-30.00",\n'
        '  "normalization_type": "linear",\n  "target_offset": "0.00"\n}'
    )


def _fake_run(integrated: str = "-20.00", true_peak: str = "-3.00"):
    def run(command, **kwargs):
        if Path(command[0]).name == "ffprobe":
            return SimpleNamespace(returncode=0, stdout=FFPROBE_JSON, stderr="")
        return SimpleNamespace(
            returncode=0,
            stdout="",
            stderr="ffmpeg log\n" + _loudness_json(integrated, true_peak),
        )

    return run


def test_measure_audio_parses_loudness_and_peak(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    audio = tmp_path / "sample.wav"
    audio.write_bytes(b"fixture")
    monkeypatch.setattr(qa.subprocess, "run", _fake_run())
    result = qa.measure_audio(audio)
    assert result["duration_seconds"] == pytest.approx(12.345)
    assert result["sample_rate"] == 24000
    assert result["channels"] == 1
    assert result["integrated_lufs"] == pytest.approx(-20.0)
    assert result["true_peak_dbtp"] == pytest.approx(-3.0)
    assert result["decode_ok"] is True


def test_qa_fails_when_true_peak_exceeds_minus_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    audio = tmp_path / "sample.wav"
    audio.write_bytes(b"fixture")
    monkeypatch.setattr(qa.subprocess, "run", _fake_run("-14.0", "-0.5"))
    result = qa.qa_audio(audio)
    assert result["pass"] is False
    assert any("true peak" in reason for reason in result["failures"])


def test_qa_fails_when_integrated_loudness_outside_tolerance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    audio = tmp_path / "sample.wav"
    audio.write_bytes(b"fixture")
    monkeypatch.setattr(qa.subprocess, "run", _fake_run("-12.0", "-2.0"))
    result = qa.qa_audio(audio)
    assert result["pass"] is False
    assert any("integrated loudness" in reason for reason in result["failures"])


def test_master_audio_targets_two_pass_loudnorm(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "source.wav"
    output = tmp_path / "master.wav"
    source.write_bytes(b"fixture")
    commands: list[list[str]] = []

    def run(command, **kwargs):
        commands.append(command)
        if "pcm_s24le" in command:
            Path(command[-1]).write_bytes(b"master")
        return _fake_run()(command, **kwargs)

    monkeypatch.setattr(qa.subprocess, "run", run)
    qa.master_audio(source, output)
    assert output.is_file()
    render_command = next(command for command in commands if "pcm_s24le" in command)
    render = " ".join(str(part) for part in render_command)
    assert "loudnorm=" in render
    assert "measured_I=-20.0" in render
    assert "measured_TP=-3.0" in render
    assert "I=-14.0" in render and "TP=-1.0" in render
    assert "48000" in render and "pcm_s24le" in render


def test_missing_file_fails_clearly(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="missing audio file"):
        qa.measure_audio(tmp_path / "missing.wav")
