"""Atomic native-Hindi Supertonic 3 pilot rendering with honest capabilities.

The canonical Docs payload remains immutable. The short Devanagari strings below
are candidate spoken-text renderings for listening review only; they are not an
approved production pronunciation ledger. Supertonic exposes language, voice,
speed, sampling steps and the documented <laugh>/<breath>/<sigh> tags. It does not
expose direct emotion, pitch, volume, SSML or word-boundary timestamp controls.
"""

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

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "output" / "models" / "supertonic-3"
PAYLOAD_PATH = ROOT.parent / "book" / "docs-payload.json"
DEFAULT_VOICES = ["M1", "M2", "M3", "M4", "M5"]
_WORD_RE = re.compile(r"\b[\w’'-]+\b", re.UNICODE)

# These are deliberately short, source-contiguous audition spans. The Roman
# source is extracted from the canonical scene at runtime; only the candidate
# spoken rendering is stored here. Names use the existing candidate override
# झोउ मिंगरुई and remain subject to explicit user approval.
_PILOT_SPECS: list[dict[str, Any]] = [
    {
        "excerpt_id": "pain",
        "number": 1,
        "scene_id": "ch01-s01",
        "start_marker": "Dard!",
        "end_marker": "dhadakta dard mehsoos hua",
        "emotion": "pain",
        "speed": 0.90,
        "spoken_segments": [
            {
                "lang": "hi",
                "text": (
                    "दर्द!\nकितना दर्द!\nसर में इतना भयंकर दर्द हो रहा है!\n"
                    "फुसफुसाहटों से भरी एक चमकीली, छभीली सपनों की दुनिया पल भर में "
                    "चूर-चूर हो गई। गहरी नींद में सोए झोउ मिंगरुई को अपने सर में एक "
                    "अजीब धड़कता दर्द महसूस हुआ — जैसे किसी ने बार-बार पूरे ज़ोर से "
                    "लाठी से उसके ऊपर वार किया हो। नहीं, यह कुछ और ही था — जैसे कोई "
                    "तेज़ नोक वाली चीज़ सीधे उसके काँपे के आर-पार उतर गई हो, और फिर "
                    "अंदर ही अंदर घुमा दी गई हो! <breath>"
                ),
            }
        ],
    },
    {
        "excerpt_id": "reveal",
        "number": 2,
        "scene_id": "ch01-s06",
        "start_marker": "Hermes bhasha?",
        "end_marker": "“Sab mar jayenge, mujh sahit.”",
        "emotion": "reveal",
        "speed": 0.82,
        "spoken_segments": [
            {
                "lang": "hi",
                "text": (
                    "हर्मीस भाषा? झोउ मिंगरुई के मन में हलचल हुई। उन्होंने हाथ बढ़ाकर "
                    "अपने धड़कते काँपे को सहलाया। उसकी नज़र मेज़ पर, खुली नोटबुक पर "
                    "पड़ी — और उन्हें दिखा कि पीले पन्नों पर लिखाई अजीब से अंदेखी "
                    "लगने लगी, फिर अंदेखी से जानी-पहचानी, और फिर पढ़ने लायक हो गई।\n"
                    "यह तो हर्मीस भाषा में लिखा था!\nगहरी स्याही में बस यह लिखा था:\n"
                    "“सब मर जाएँगे, मुझ सहित।” <breath>"
                ),
            }
        ],
    },
    {
        "excerpt_id": "ritual",
        "number": 3,
        "scene_id": "ch05-s06",
        "start_marker": "Ek gehri saans le kar,",
        "end_marker": "“The Immortal Lord of Heaven and Earth for Blessings.”",
        "emotion": "whisper",
        "speed": 0.80,
        "spoken_segments": [
            {
                "lang": "hi",
                "text": (
                    "एक गहरी साँस लेकर, झोउ मिंगरुई कमरे के बीच में आए और खुद को शांत "
                    "करने में कुछ मिनट लगाए। फिर, उन्होंने एक गंभीर कदम आगे बढ़ाया और "
                    "घड़ी की सुई के उल्टा, मुरब्बे की शकल में चल पड़े।\nपहला कदम लेते "
                    "वक्त, उन्होंने धीमी फुसफुसाहट में चैंट किया, <breath>"
                ),
            },
            {
                "lang": "en",
                "text": "The Immortal Lord of Heaven and Earth for Blessings.",
            },
        ],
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
    """Load the verified local Supertonic model once per process."""

    global _ENGINE
    if _ENGINE is None:
        required = [
            MODEL_DIR / "onnx" / "duration_predictor.onnx",
            MODEL_DIR / "onnx" / "text_encoder.onnx",
            MODEL_DIR / "onnx" / "vector_estimator.onnx",
            MODEL_DIR / "onnx" / "vocoder.onnx",
            MODEL_DIR / "onnx" / "tts.json",
            MODEL_DIR / "onnx" / "unicode_indexer.json",
        ]
        missing = [str(path) for path in required if not path.is_file()]
        if missing:
            raise FileNotFoundError(f"Supertonic model files are missing: {missing}")
        from supertonic import TTS

        _ENGINE = TTS(
            model="supertonic-3",
            model_dir=MODEL_DIR,
            auto_download=False,
            intra_op_num_threads=2,
            inter_op_num_threads=1,
        )
    return _ENGINE


def _extract_excerpt(scene: dict, spec: dict) -> str:
    text = scene["text"]
    try:
        start = text.index(spec["start_marker"])
        end = text.index(spec["end_marker"], start) + len(spec["end_marker"])
    except ValueError as exc:
        raise ValueError(f"pilot markers not found in scene {scene['scene_id']}") from exc
    return text[start:end]


def _spoken_text(segments: list[dict]) -> str:
    return "\n".join(segment["text"] for segment in segments)


def build_pilot_manifest(scenes: list[dict]) -> list[dict]:
    """Create three canonical-source entries with candidate spoken renderings."""

    by_id = {scene["scene_id"]: scene for scene in scenes}
    manifest: list[dict] = []
    for spec in _PILOT_SPECS:
        if spec["scene_id"] not in by_id:
            raise ValueError(f"missing pilot scene {spec['scene_id']}")
        scene = by_id[spec["scene_id"]]
        excerpt = _extract_excerpt(scene, spec)
        spoken = _spoken_text(spec["spoken_segments"])
        manifest.append(
            {
                "pilot_id": f"supertonic-{spec['number']:02d}-{spec['excerpt_id']}",
                "filename_base": f"supertonic-{spec['excerpt_id']}",
                "excerpt_id": spec["excerpt_id"],
                "scene_id": spec["scene_id"],
                "scene_block_ids": scene["block_ids"],
                "emotion": spec["emotion"],
                "speed": spec["speed"],
                "text": excerpt,
                "word_count": len(_WORD_RE.findall(excerpt)),
                "source_text_sha256": hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
                "spoken_segments": spec["spoken_segments"],
                "spoken_text_sha256": hashlib.sha256(spoken.encode("utf-8")).hexdigest(),
                "pronunciation_status": "candidate; requires user listening approval",
            }
        )
    return manifest


def _atomic_write_wav(samples: np.ndarray, sample_rate: int, output_path: Path) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{output_path.name}.", suffix=".tmp", dir=output_path.parent
    )
    os.close(fd)
    temporary_path = Path(temporary_name)
    try:
        sf.write(temporary_path, samples, sample_rate, format="WAV", subtype="PCM_24")
        os.replace(temporary_path, output_path)
    finally:
        temporary_path.unlink(missing_ok=True)


def _atomic_write_json(data: dict, output_path: Path) -> None:
    output_path = Path(output_path)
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


def _normalize_wav(wav: Any) -> np.ndarray:
    samples = np.asarray(wav, dtype=np.float32).squeeze()
    if samples.ndim != 1 or samples.size == 0:
        raise RuntimeError("Supertonic returned empty or non-mono audio")
    return samples


def render_segment(
    text: str,
    *,
    lang: str,
    voice: str,
    speed: float,
    output_path: Path,
    record_path: Path,
    source_text_sha256: str | None = None,
    total_steps: int = 12,
    gap_seconds: float = 0.25,
) -> dict:
    """Synthesize one language segment using only documented SDK parameters."""

    output_path = Path(output_path)
    record_path = Path(record_path)
    engine = get_engine()
    style = engine.get_voice_style(voice)
    wav, _ = engine.synthesize(
        text,
        voice_style=style,
        total_steps=total_steps,
        speed=speed,
        max_chunk_length=300,
        silence_duration=gap_seconds,
        lang=lang,
    )
    samples = _normalize_wav(wav)
    raw_peak = float(np.max(np.abs(samples)))
    if raw_peak > 0.84:
        samples = samples * (0.84 / raw_peak)
    sample_rate = int(engine.sample_rate)
    _atomic_write_wav(samples, sample_rate, output_path)
    record = {
        "schema_version": 1,
        "engine": "supertonic 1.3.1",
        "model": "supertonic-3 INT8 ONNX mirror",
        "voice": voice,
        "lang": lang,
        "speed": speed,
        "total_steps": total_steps,
        "source_text_sha256": source_text_sha256,
        "spoken_text": text,
        "spoken_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "sample_rate": sample_rate,
        "channels": 1,
        "duration_seconds": round(samples.size / sample_rate, 6),
        "raw_peak": raw_peak,
        "peak": float(np.max(np.abs(samples))),
        "rms": float(np.sqrt(np.mean(np.square(samples)))),
        "direct_emotion_control": False,
        "documented_expression_tags_used": ["<breath>"] if "<breath>" in text else [],
        "word_boundary_timestamps": False,
        "capability_note": (
            "Supertonic supports text, voice style, language, speed, sampling steps "
            "and documented <laugh>/<breath>/<sigh> tags. This renderer does not claim "
            "direct emotion, pitch, volume, arbitrary SSML or timestamp controls."
        ),
        "audio_file": output_path.name,
    }
    _atomic_write_json(record, record_path)
    return record


def _concatenate(arrays: list[np.ndarray], gap_seconds: float, sample_rate: int) -> np.ndarray:
    if not arrays:
        raise ValueError("cannot concatenate an empty audio list")
    gap = np.zeros(int(gap_seconds * sample_rate), dtype=np.float32)
    output: list[np.ndarray] = []
    for index, samples in enumerate(arrays):
        if index:
            output.append(gap)
        output.append(np.asarray(samples, dtype=np.float32))
    return np.concatenate(output)


def render_excerpt(
    entry: dict, voice: str, output_dir: Path, *, total_steps: int = 12
) -> dict:
    """Render one canonical excerpt, preserving language-segment order."""

    output_dir = Path(output_dir)
    engine = get_engine()
    sample_rate = int(engine.sample_rate)
    arrays: list[np.ndarray] = []
    segment_records: list[dict] = []
    for index, segment in enumerate(entry["spoken_segments"], start=1):
        stem = f"{entry['filename_base']}-{voice}-seg{index:02d}"
        record = render_segment(
            segment["text"],
            lang=segment["lang"],
            voice=voice,
            speed=float(entry["speed"]),
            output_path=output_dir / f"{stem}.wav",
            record_path=output_dir / f"{stem}.json",
            source_text_sha256=entry["source_text_sha256"],
            total_steps=total_steps,
        )
        samples, actual_rate = sf.read(output_dir / f"{stem}.wav", dtype="float32")
        if actual_rate != sample_rate:
            raise RuntimeError("Supertonic returned inconsistent sample rates")
        arrays.append(samples)
        segment_records.append(record)

    samples = _concatenate(arrays, gap_seconds=0.35, sample_rate=sample_rate)
    output_path = output_dir / f"{entry['filename_base']}-{voice}.wav"
    _atomic_write_wav(samples, sample_rate, output_path)
    return {
        "schema_version": 1,
        "pilot_id": entry["pilot_id"],
        "excerpt_id": entry["excerpt_id"],
        "scene_id": entry["scene_id"],
        "voice": voice,
        "emotion": entry["emotion"],
        "speed": entry["speed"],
        "source_text": entry["text"],
        "source_text_sha256": entry["source_text_sha256"],
        "spoken_text_sha256": entry["spoken_text_sha256"],
        "pronunciation_status": entry["pronunciation_status"],
        "segments": segment_records,
        "sample_rate": sample_rate,
        "channels": 1,
        "duration_seconds": round(samples.size / sample_rate, 6),
        "audio_file": output_path.name,
        "audio_sha256": sha256(output_path),
    }


def render_voice_clip(
    entries: list[dict], voice: str, output_dir: Path, *, total_steps: int = 12
) -> tuple[Path, dict]:
    """Render and join pain, reveal and ritual excerpts for one voice."""

    output_dir = Path(output_dir)
    excerpt_records = [
        render_excerpt(entry, voice, output_dir, total_steps=total_steps)
        for entry in entries
    ]
    engine = get_engine()
    sample_rate = int(engine.sample_rate)
    arrays = [
        sf.read(output_dir / record["audio_file"], dtype="float32")[0]
        for record in excerpt_records
    ]
    samples = _concatenate(arrays, gap_seconds=1.25, sample_rate=sample_rate)
    output_path = output_dir / f"supertonic-{voice}-voice-comparison.wav"
    _atomic_write_wav(samples, sample_rate, output_path)
    return output_path, {
        "voice": voice,
        "audio_file": output_path.name,
        "duration_seconds": round(samples.size / sample_rate, 6),
        "audio_sha256": sha256(output_path),
        "excerpts": excerpt_records,
    }


def _label_text(voice: str) -> str:
    number = voice[1:] if voice.startswith("M") else voice
    words = {
        "1": "one", "2": "two", "3": "three", "4": "four", "5": "five",
    }
    return f"Option M {words.get(number, number)}."


def build_comparison(
    voices: list[str],
    voice_clips: dict[str, Path],
    output_path: Path,
    record_path: Path,
    *,
    total_steps: int = 12,
) -> dict:
    """Build one comparison WAV with audible option labels and timing metadata."""

    output_path = Path(output_path)
    record_path = Path(record_path)
    engine = get_engine()
    sample_rate = int(engine.sample_rate)
    arrays: list[np.ndarray] = []
    options: list[dict] = []
    cursor = 0.0
    label_gap = 0.60
    option_gap = 2.00

    for voice in voices:
        label_path = output_path.parent / f"supertonic-label-{voice}.wav"
        label_record = render_segment(
            _label_text(voice),
            lang="en",
            voice=voice,
            speed=0.95,
            output_path=label_path,
            record_path=output_path.parent / f"supertonic-label-{voice}.json",
            total_steps=total_steps,
        )
        label_samples = sf.read(label_path, dtype="float32")[0]
        clip_samples = sf.read(voice_clips[voice], dtype="float32")[0]
        label_start = cursor
        voice_start = label_start + label_record["duration_seconds"] + label_gap
        arrays.extend([label_samples, clip_samples])
        options.append(
            {
                "voice": voice,
                "label": _label_text(voice),
                "label_start_seconds": round(label_start, 6),
                "start_seconds": round(voice_start, 6),
                "duration_seconds": round(clip_samples.size / sample_rate, 6),
                "audio_file": voice_clips[voice].name,
            }
        )
        cursor = voice_start + clip_samples.size / sample_rate + option_gap
        arrays.append(np.zeros(int(option_gap * sample_rate), dtype=np.float32))

    # The final option gap is intentional in the report timeline but trimmed from
    # the delivered audio to avoid a needless trailing silence.
    if arrays:
        arrays.pop()
    samples = np.concatenate(arrays)
    _atomic_write_wav(samples, sample_rate, output_path)
    report = {
        "schema_version": 1,
        "status": "pending-user-review",
        "voices": voices,
        "sample_rate": sample_rate,
        "channels": 1,
        "duration_seconds": round(samples.size / sample_rate, 6),
        "options": options,
        "audio_file": output_path.name,
        "audio_sha256": sha256(output_path),
        "approval": {
            "selected_voice": None,
            "emotion_approved": False,
            "pronunciation_approved": False,
            "full_render_authorized": False,
        },
    }
    _atomic_write_json(report, record_path)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    pilot = subparsers.add_parser("pilot", help="render the five-voice Hindi audition")
    pilot.add_argument("--output-dir", type=Path, required=True)
    pilot.add_argument("--voices", nargs="+", default=DEFAULT_VOICES)
    pilot.add_argument("--total-steps", type=int, default=12)
    args = parser.parse_args()

    if args.command == "pilot":
        from scene_manifest import build_scenes
        from source import build_block_ledger, load_payload

        payload = load_payload(PAYLOAD_PATH)
        scenes = build_scenes(build_block_ledger(payload))
        manifest = build_pilot_manifest(scenes)
        _atomic_write_json(
            {"schema_version": 1, "status": "pending-user-review", "entries": manifest},
            args.output_dir / "pilot-manifest.json",
        )
        voice_clips: dict[str, Path] = {}
        voice_records: list[dict] = []
        for voice in args.voices:
            clip_path, record = render_voice_clip(
                manifest, voice, args.output_dir, total_steps=args.total_steps
            )
            voice_clips[voice] = clip_path
            voice_records.append(record)
            print(f"Rendered {voice}: {record['duration_seconds']:.2f}s")
        comparison = build_comparison(
            args.voices,
            voice_clips,
            args.output_dir / "supertonic-all-voices-comparison.wav",
            args.output_dir / "comparison.json",
            total_steps=args.total_steps,
        )
        _atomic_write_json(
            {
                "schema_version": 1,
                "engine": "supertonic 1.3.1",
                "model_dir": str(MODEL_DIR),
                "model_sha256": {
                    path.name: sha256(path)
                    for path in sorted((MODEL_DIR / "onnx").glob("*.onnx"))
                },
                "voice_styles_sha256": {
                    path.name: sha256(path)
                    for path in sorted((MODEL_DIR / "voice_styles").glob("M*.json"))
                },
                "voices": voice_records,
                "comparison": comparison,
                "full_render_authorized": False,
            },
            args.output_dir / "pilot-render.json",
        )
        print(f"Comparison: {comparison['duration_seconds']:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
