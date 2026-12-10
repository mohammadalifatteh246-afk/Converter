"""FFmpeg loudness measurement, two-pass WAV mastering and delivery QA."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from ffmpeg import FFMPEG_PATH, FFPROBE_PATH

_LOUDNESS_JSON_RE = re.compile(r"\{\s*\"input_i\".*?\}", re.DOTALL)
_MASTER_PREFILTER = (
    "acompressor=threshold=0.1:ratio=3:attack=5:release=80:makeup=4"
)


def _run(command: list[str]) -> subprocess.CompletedProcess:
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(
            f"command failed with exit code {result.returncode}: {' '.join(command)}\n"
            f"{result.stderr.strip()}"
        )
    return result


def _parse_loudness(stderr: str) -> dict:
    matches = _LOUDNESS_JSON_RE.findall(stderr)
    if not matches:
        raise RuntimeError("FFmpeg loudnorm output did not contain a JSON report")
    raw = json.loads(matches[-1])
    return {
        "integrated_lufs": float(raw["input_i"]),
        "true_peak_dbtp": float(raw["input_tp"]),
        "loudness_range_lu": float(raw["input_lra"]),
        "threshold_lufs": float(raw["input_thresh"]),
        "target_offset": float(raw["target_offset"]),
        "normalization_type": raw["normalization_type"],
        "raw": raw,
    }


def measure_audio(path: Path) -> dict:
    """Decode a file and measure duration, format, LUFS and true peak."""

    return _measure_audio(Path(path))


def _measure_audio(path: Path, prefilter: str | None = None) -> dict:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"missing audio file: {path}")

    probe = _run(
        [
            FFPROBE_PATH,
            "-v",
            "error",
            "-show_entries",
            "stream=codec_name,sample_rate,channels:format=duration",
            "-of",
            "json",
            str(path),
        ]
    )
    probe_data = json.loads(probe.stdout)
    if not probe_data.get("streams"):
        raise RuntimeError(f"no audio stream found in {path}")
    stream = probe_data["streams"][0]

    loudness_filter = "loudnorm=I=-14:TP=-1:LRA=11:print_format=json"
    if prefilter:
        loudness_filter = f"{prefilter},{loudness_filter}"
    measured = _run(
        [
            FFMPEG_PATH,
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-af",
            loudness_filter,
            "-f",
            "null",
            "-",
        ]
    )
    loudness = _parse_loudness(measured.stderr)
    return {
        "path": str(path),
        "duration_seconds": float(probe_data["format"]["duration"]),
        "codec": stream["codec_name"],
        "sample_rate": int(stream["sample_rate"]),
        "channels": int(stream["channels"]),
        "decode_ok": True,
        **{key: value for key, value in loudness.items() if key != "raw"},
    }


def _atomic_output(output_path: Path) -> tuple[Path, Path]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(
        prefix=f".{output_path.name}.",
        suffix=output_path.suffix,
        dir=output_path.parent,
    )
    os.close(fd)
    temporary = Path(name)
    temporary.touch()
    return temporary, output_path


def master_audio(
    input_path: Path,
    output_path: Path,
    target_lufs: float = -14.0,
    true_peak: float = -1.0,
    post_gain_db: float = 0.0,
) -> dict:
    """Two-pass loudness normalization to a 48 kHz/24-bit mono WAV."""

    input_path = Path(input_path)
    output_path = Path(output_path)
    measured = _measure_audio(input_path, _MASTER_PREFILTER)
    loudnorm = (
        f"{_MASTER_PREFILTER},"
        f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:"
        f"measured_I={measured['integrated_lufs']}:"
        f"measured_TP={measured['true_peak_dbtp']}:"
        f"measured_LRA={measured['loudness_range_lu']}:"
        f"measured_thresh={measured['threshold_lufs']}:"
        f"offset={measured['target_offset']}:linear=true:print_format=summary"
    )
    if post_gain_db:
        loudnorm += f",volume={post_gain_db}dB"
    temporary, final_path = _atomic_output(output_path)
    try:
        _run(
            [
                FFMPEG_PATH,
                "-hide_banner",
                "-nostats",
                "-y",
                "-i",
                str(input_path),
                "-af",
                loudnorm,
                "-ar",
                "48000",
                "-ac",
                "1",
                "-c:a",
                "pcm_s24le",
                str(temporary),
            ]
        )
        if temporary.stat().st_size == 0:
            raise RuntimeError(f"FFmpeg produced an empty master: {output_path}")
        os.replace(temporary, final_path)
    finally:
        temporary.unlink(missing_ok=True)

    return {
        "input": str(input_path),
        "output": str(output_path),
        "target_lufs": target_lufs,
        "target_true_peak_dbtp": true_peak,
        "post_gain_db": post_gain_db,
        "sample_rate": 48000,
        "channels": 1,
        "bit_depth": 24,
        "measurement": measure_audio(output_path),
    }


def encode_mp3(input_path: Path, output_path: Path) -> dict:
    """Encode a 192 kbps mono MP3 and measure the actual encoded file."""

    input_path = Path(input_path)
    output_path = Path(output_path)
    if not input_path.is_file():
        raise FileNotFoundError(f"missing audio file: {input_path}")
    temporary, final_path = _atomic_output(output_path)
    try:
        _run(
            [
                FFMPEG_PATH,
                "-hide_banner",
                "-nostats",
                "-y",
                "-i",
                str(input_path),
                "-ar",
                "48000",
                "-ac",
                "1",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "192k",
                str(temporary),
            ]
        )
        if temporary.stat().st_size == 0:
            raise RuntimeError(f"FFmpeg produced an empty MP3: {output_path}")
        os.replace(temporary, final_path)
    finally:
        temporary.unlink(missing_ok=True)
    return {"input": str(input_path), "output": str(output_path), "measurement": measure_audio(output_path)}


def qa_audio(
    path: Path,
    min_lufs: float = -15.0,
    max_lufs: float = -13.0,
    max_true_peak: float = -1.0,
) -> dict:
    """Apply the delivery loudness/true-peak gate to an actual audio file."""

    measurement = measure_audio(path)
    failures: list[str] = []
    integrated = measurement["integrated_lufs"]
    true_peak = measurement["true_peak_dbtp"]
    if not min_lufs <= integrated <= max_lufs:
        failures.append(
            f"integrated loudness {integrated:.2f} LUFS outside "
            f"[{min_lufs:.2f}, {max_lufs:.2f}]"
        )
    if true_peak > max_true_peak:
        failures.append(
            f"true peak {true_peak:.2f} dBTP exceeds {max_true_peak:.2f} dBTP"
        )
    if measurement["duration_seconds"] <= 0:
        failures.append("audio duration is not positive")
    return {"pass": not failures, "failures": failures, "measurement": measurement}
