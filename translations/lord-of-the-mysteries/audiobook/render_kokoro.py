"""Atomic local Kokoro rendering with honest capability metadata."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from hinglish import to_devanagari

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "output" / "models"
MODEL_PATH = MODEL_DIR / "kokoro-v1.0.int8.onnx"
VOICES_PATH = MODEL_DIR / "voices-v1.0.bin"
XLIT_MODEL_DIR = MODEL_DIR / "indicxlit-hi"

_WORD_RE = re.compile(r"\b[\w’'-]+\b", re.UNICODE)

# Short, source-contiguous audition spans. Markers are searched in the scene
# text so the canonical payload remains the only source of narration text.
PILOT_EXCERPTS = [
    {
        "excerpt_id": "pain",
        "number": 1,
        "scene_id": "ch01-s01",
        "start_marker": "Dard!",
        "end_marker": "dhadakta dard mehsoos hua",
        "emotion": "pain",
    },
    {
        "excerpt_id": "reveal",
        "number": 2,
        "scene_id": "ch01-s06",
        "start_marker": "Hermes bhasha?",
        "end_marker": "“Sab mar jayenge, mujh sahit.”",
        "emotion": "reveal",
    },
    {
        "excerpt_id": "ritual",
        "number": 3,
        "scene_id": "ch05-s06",
        "start_marker": "Ek gehri saans le kar,",
        "end_marker": "“The Immortal Lord of Heaven and Earth for Blessings.”",
        "emotion": "whisper",
    },
]

_ENGINE: Any | None = None


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def get_engine() -> Any:
    """Load the verified local model once per process."""

    global _ENGINE
    if _ENGINE is None:
        if not MODEL_PATH.is_file() or not VOICES_PATH.is_file():
            raise FileNotFoundError(
                "Kokoro model files are missing; run setup_local_engine.py first"
            )
        from kokoro_onnx import Kokoro

        _ENGINE = Kokoro(str(MODEL_PATH), str(VOICES_PATH))
    return _ENGINE


def _extract_excerpt(scene: dict, spec: dict) -> str:
    text = scene["text"]
    try:
        start = text.index(spec["start_marker"])
        end = text.index(spec["end_marker"], start) + len(spec["end_marker"])
    except ValueError as exc:
        raise ValueError(
            f"pilot markers not found in scene {scene['scene_id']}"
        ) from exc
    return text[start:end]


def build_pilot_manifest(scenes: list[dict], voices: list[str]) -> list[dict]:
    """Create six stable pilot entries: three excerpts × two male voices."""

    by_id = {scene["scene_id"]: scene for scene in scenes}
    manifest: list[dict] = []
    for spec in PILOT_EXCERPTS:
        if spec["scene_id"] not in by_id:
            raise ValueError(f"missing pilot scene {spec['scene_id']}")
        scene = by_id[spec["scene_id"]]
        excerpt = _extract_excerpt(scene, spec)
        source_hash = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
        for voice in voices:
            manifest.append(
                {
                    "pilot_id": f"pilot-{spec['number']:02d}-{spec['excerpt_id']}-{voice}",
                    "excerpt_id": spec["excerpt_id"],
                    "scene_id": spec["scene_id"],
                    "scene_block_ids": scene["block_ids"],
                    "voice": voice,
                    "emotion": spec["emotion"],
                    "speed": scene["speed"],
                    "text": excerpt,
                    "word_count": len(_WORD_RE.findall(excerpt)),
                    "source_text_sha256": source_hash,
                    "filename": f"pilot-{spec['number']:02d}-{spec['excerpt_id']}-{voice}",
                }
            )
    return manifest


def apply_pronunciation(text: str, scene: dict, pronunciation: dict | None) -> str:
    """Apply only source-scoped pronunciation overrides to spoken text."""

    if not pronunciation:
        return text
    block_ids = set(scene.get("block_ids", []))
    for override in pronunciation.get("overrides", []):
        if override.get("block_id") not in block_ids:
            continue
        source_text = override["source_text"]
        if source_text not in text:
            continue
        replacement = override.get("devanagari_override") or override["spoken_text"]
        text = text.replace(source_text, replacement)
    return text


def _atomic_write_wav(samples: np.ndarray, sample_rate: int, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{output_path.name}.", suffix=".tmp", dir=output_path.parent
    )
    os.close(fd)
    temporary_path = Path(temporary_name)
    try:
        sf.write(
            temporary_path, samples, sample_rate, format="WAV", subtype="PCM_24"
        )
        os.replace(temporary_path, output_path)
    finally:
        temporary_path.unlink(missing_ok=True)


def _atomic_write_json(data: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{output_path.name}.", suffix=".tmp", dir=output_path.parent
    )
    os.close(fd)
    temporary_path = Path(temporary_name)
    try:
        temporary_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        os.replace(temporary_path, output_path)
    finally:
        temporary_path.unlink(missing_ok=True)


def render_scene(
    scene: dict,
    voice: str,
    output_path: Path,
    record_path: Path,
    *,
    pronunciation: dict | None = None,
    max_attempts: int = 2,
) -> dict:
    """Render one scene to WAV, retrying one transient failure atomically."""

    output_path = Path(output_path)
    record_path = Path(record_path)
    source_text = scene["text"]
    adjusted_text = apply_pronunciation(source_text, scene, pronunciation)
    preserve_phrases = (pronunciation or {}).get("preserve_phrases", [])
    spoken_text = to_devanagari(
        adjusted_text,
        XLIT_MODEL_DIR,
        preserve_phrases=preserve_phrases,
    )
    engine = get_engine()
    last_error: Exception | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            samples, sample_rate = engine.create(
                spoken_text,
                voice=voice,
                speed=float(scene["speed"]),
                lang="hi",
            )
            samples = np.asarray(samples, dtype=np.float32)
            if samples.ndim != 1 or samples.size == 0:
                raise RuntimeError("Kokoro returned empty or non-mono audio")
            raw_peak = float(np.max(np.abs(samples)))
            if raw_peak > 0.84:  # preserve about 1.5 dB of sample-peak headroom
                samples = samples * (0.84 / raw_peak)
            _atomic_write_wav(samples, int(sample_rate), output_path)
            record = {
                "schema_version": 1,
                "scene_id": scene.get("scene_id"),
                "voice": voice,
                "emotion": scene.get("emotion"),
                "speed": float(scene["speed"]),
                "attempts": attempt,
                "source_text_sha256": scene.get("source_text_sha256")
                or hashlib.sha256(source_text.encode("utf-8")).hexdigest(),
                "spoken_text_sha256": hashlib.sha256(
                    spoken_text.encode("utf-8")
                ).hexdigest(),
                "spoken_text": spoken_text,
                "model": MODEL_PATH.name,
                "model_sha256": sha256(MODEL_PATH),
                "voice_bank": VOICES_PATH.name,
                "voice_bank_sha256": sha256(VOICES_PATH),
                "preprocessor": "AI4Bharat IndicXlit Hindi INT8 ONNX",
                "sample_rate": int(sample_rate),
                "channels": 1,
                "duration_seconds": round(samples.size / int(sample_rate), 6),
                "raw_peak": raw_peak,
                "peak": float(np.max(np.abs(samples))),
                "rms": float(np.sqrt(np.mean(np.square(samples)))),
                "word_boundary_timestamps": False,
                "capability_note": (
                    "The selected Kokoro v1.0 INT8 graph supports text, voice, "
                    "speed and language selection; it does not expose direct "
                    "pitch/volume controls, custom SSML, emotion tags or word "
                    "boundary timestamps."
                ),
                "audio_file": output_path.name,
            }
            _atomic_write_json(record, record_path)
            return record
        except Exception as exc:  # retry once, then preserve the final failure
            last_error = exc

    raise RuntimeError(
        f"Kokoro render failed after {max_attempts} attempts for "
        f"{scene.get('scene_id', '<unknown>')}"
    ) from last_error


def render_pilot(
    manifest: list[dict], output_dir: Path, pronunciation: dict | None = None
) -> list[dict]:
    """Render a pilot manifest to WAV files and per-file render records."""

    output_dir = Path(output_dir)
    records: list[dict] = []
    for entry in manifest:
        scene = {
            "scene_id": entry["pilot_id"],
            "text": entry["text"],
            "source_text_sha256": entry["source_text_sha256"],
            "block_ids": entry["scene_block_ids"],
            "speed": entry["speed"],
            "emotion": entry["emotion"],
        }
        records.append(
            render_scene(
                scene,
                entry["voice"],
                output_dir / f"{entry['filename']}.wav",
                output_dir / f"{entry['filename']}.json",
                pronunciation=pronunciation,
            )
        )
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    pilot = subparsers.add_parser("pilot", help="render the six-file WAV pilot")
    pilot.add_argument("--manifest", type=Path, required=True)
    pilot.add_argument("--output-dir", type=Path, required=True)
    pilot.add_argument("--pronunciation", type=Path)
    args = parser.parse_args()

    if args.command == "pilot":
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        pronunciation = (
            json.loads(args.pronunciation.read_text(encoding="utf-8"))
            if args.pronunciation
            else None
        )
        records = render_pilot(manifest, args.output_dir, pronunciation)
        print(f"Rendered {len(records)} pilot WAV files to {args.output_dir}")
        for record in records:
            print(
                f"  {record['audio_file']}: {record['duration_seconds']:.3f}s, "
                f"attempts={record['attempts']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
