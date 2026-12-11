"""Render a compiled director script with the local Supertonic 3 model.

Each directed line becomes one synthesis call with its own cast voice and engine
speed, followed by a deterministic FFmpeg shaping pass that applies the semitone
shift, inner-thought closeness and level offset the director asked for. Lines are
then joined with the directed lead silences.

The canonical Roman source text is never synthesized directly; the Devanagari
candidate rendering comes from a sidecar file and keeps its own hash, so source
identity and pronunciation identity stay separable and reviewable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from ffmpeg import FFMPEG_PATH

import director
from render_supertonic import (
    _atomic_write_json,
    _atomic_write_wav,
    get_engine,
    render_segment,
    sha256,
)

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work"
SCENES_PATH = WORK / "scenes.json"

MASTER_FILTER = (
    "acompressor=threshold=0.05:ratio=4:attack=2:release=60:makeup=6,"
    "alimiter=limit=0.84,"
    "loudnorm=I=-14:TP=-1.5:LRA=11"
)


def load_scene(scene_id: str, scenes_path: Path = SCENES_PATH) -> dict[str, Any]:
    """Return one canonical scene record from the scene ledger."""

    data = json.loads(Path(scenes_path).read_text(encoding="utf-8"))
    for scene in data["scenes"]:
        if scene["scene_id"] == scene_id:
            return scene
    raise KeyError(f"scene {scene_id!r} is not in {scenes_path}")


def canonical_scene_text(scene: dict[str, Any]) -> str:
    """Return the exact canonical string the scene ledger hashed."""

    return scene["text"] + "\n"


def pair_spoken_lines(entries: list[dict], spoken: dict[str, Any]) -> list[dict]:
    """Attach the candidate spoken rendering to every directed line, 1:1."""

    by_index = {int(item["index"]): item for item in spoken["lines"]}
    if sorted(by_index) != list(range(1, len(entries) + 1)):
        raise ValueError(
            f"spoken sidecar covers {sorted(by_index)[:5]}... but the script has "
            f"{len(entries)} directed lines; every line needs exactly one rendering"
        )
    paired: list[dict] = []
    for entry in entries:
        item = by_index[entry["index"]]
        text = str(item["text"]).strip()
        if not text:
            raise ValueError(f"line {entry['index']} has empty spoken text")
        paired.append(
            {
                **entry,
                "lang": item.get("lang", "hi"),
                "spoken_text": text,
                "spoken_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            }
        )
    return paired


def shape_segment(
    input_path: Path, output_path: Path, entry: dict, sample_rate: int
) -> str:
    """Apply the directed pitch, closeness and level offsets with FFmpeg."""

    chain = director.entry_filter_chain(entry, sample_rate)
    input_path = Path(input_path)
    output_path = Path(output_path)
    if not chain:
        output_path.write_bytes(input_path.read_bytes())
        return ""
    with tempfile.TemporaryDirectory(dir=output_path.parent) as temporary:
        staged = Path(temporary) / output_path.name
        subprocess.run(
            [
                FFMPEG_PATH, "-hide_banner", "-nostats", "-y",
                "-i", str(input_path),
                "-af", chain,
                "-ar", str(sample_rate), "-ac", "1", "-c:a", "pcm_s24le",
                str(staged),
            ],
            check=True,
            capture_output=True,
        )
        staged.replace(output_path)
    return chain


def render_plan(
    plan: dict[str, Any],
    output_dir: Path,
    *,
    stem: str,
    total_steps: int = 12,
    use_breaths: bool = False,
) -> dict[str, Any]:
    """Synthesize, shape and join every directed line into one scene WAV."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    engine = get_engine()
    sample_rate = int(engine.sample_rate)
    arrays: list[np.ndarray] = []
    records: list[dict[str, Any]] = []
    cursor = 0.0

    for entry in plan["entries"]:
        index = entry["index"]
        base = f"{stem}-{index:02d}-{entry['speaker_id']}"
        raw_path = output_dir / f"{base}-raw.wav"
        shaped_path = output_dir / f"{base}.wav"
        text = entry["spoken_text"]
        if use_breaths and entry["breath_tag_suggested"]:
            text = f"{text} <breath>"
        segment = render_segment(
            text,
            lang=entry["lang"],
            voice=entry["voice"],
            speed=float(entry["speed"]),
            output_path=raw_path,
            record_path=output_dir / f"{base}.json",
            source_text_sha256=entry["source_text_sha256"],
            total_steps=total_steps,
        )
        chain = shape_segment(raw_path, shaped_path, entry, sample_rate)
        samples, rate = sf.read(shaped_path, dtype="float32")
        if rate != sample_rate:
            raise RuntimeError("shaping pass changed the sample rate")
        gap = float(entry["lead_gap_seconds"])
        if gap > 0:
            arrays.append(np.zeros(int(gap * sample_rate), dtype=np.float32))
            cursor += gap
        arrays.append(samples)
        duration = samples.size / sample_rate
        records.append(
            {
                "index": index,
                "speaker_id": entry["speaker_id"],
                "speaker_tag": entry["speaker_tag"],
                "character": entry["character"],
                "role": entry["role"],
                "inner_thought": entry["inner_thought"],
                "emotion": entry["emotion"],
                "pitch": entry["pitch"],
                "pace": entry["pace"],
                "voice": entry["voice"],
                "lang": entry["lang"],
                "engine_speed": entry["speed"],
                "pitch_semitones": entry["pitch_semitones"],
                "gain_db": entry["gain_db"],
                "lead_gap_seconds": gap,
                "shaping_filter": chain,
                "source_text": entry["source_text"],
                "source_text_sha256": entry["source_text_sha256"],
                "spoken_text": text,
                "spoken_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "raw_duration_seconds": segment["duration_seconds"],
                "shaped_duration_seconds": round(duration, 6),
                "start_seconds": round(cursor, 6),
                "audio_file": shaped_path.name,
                "audio_sha256": sha256(shaped_path),
            }
        )
        cursor += duration
        raw_path.unlink(missing_ok=True)

    samples = np.concatenate(arrays)
    peak = float(np.max(np.abs(samples)))
    if peak > 0.9:
        samples = samples * (0.9 / peak)
    scene_path = output_dir / f"{stem}.wav"
    _atomic_write_wav(samples, sample_rate, scene_path)
    return {
        "schema_version": 1,
        "status": "candidate; requires user listening approval",
        "engine": "supertonic 1.3.1",
        "model": "supertonic-3 INT8 ONNX mirror",
        "cast": plan["cast"],
        "sample_rate": sample_rate,
        "channels": 1,
        "duration_seconds": round(samples.size / sample_rate, 6),
        "line_count": len(records),
        "breath_tags_used": use_breaths,
        "direct_emotion_control": False,
        "capability_note": plan["capability_note"],
        "coverage": plan.get("coverage"),
        "lines": records,
        "audio_file": scene_path.name,
        "audio_sha256": sha256(scene_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", type=Path, required=True)
    parser.add_argument("--spoken", type=Path, required=True)
    parser.add_argument("--scene-id", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--stem", required=True)
    parser.add_argument("--narrator-voice", default=director.DEFAULT_NARRATOR_VOICE)
    parser.add_argument("--total-steps", type=int, default=12)
    parser.add_argument("--breaths", action="store_true")
    parser.add_argument(
        "--flat",
        action="store_true",
        help="render the undirected single-voice baseline for A/B listening",
    )
    args = parser.parse_args()

    scene = load_scene(args.scene_id)
    lines = director.parse_script(args.script.read_text(encoding="utf-8"))
    coverage = director.verify_coverage(lines, canonical_scene_text(scene))
    if not coverage["covered"]:
        raise SystemExit(
            "zero-omission gate failed: "
            f"missing={coverage['missing_words'][:10]} extra={coverage['extra_words'][:10]}"
        )
    plan = director.compile_plan(
        lines,
        cast=director.assign_cast(lines, narrator_voice=args.narrator_voice),
        coverage=coverage,
    )
    if args.flat:
        plan = director.flatten_plan(plan, args.narrator_voice)
    spoken = json.loads(args.spoken.read_text(encoding="utf-8"))
    if spoken.get("canonical_source_sha256") not in (None, scene["source_text_sha256"]):
        raise SystemExit("spoken sidecar was written against a different canonical scene")
    plan["entries"] = pair_spoken_lines(plan["entries"], spoken)

    _atomic_write_json(plan, args.output_dir / f"{args.stem}-plan.json")
    report = render_plan(
        plan,
        args.output_dir,
        stem=args.stem,
        total_steps=args.total_steps,
        use_breaths=args.breaths,
    )
    report["scene_id"] = args.scene_id
    report["canonical_source_sha256"] = scene["source_text_sha256"]
    _atomic_write_json(report, args.output_dir / f"{args.stem}-render.json")
    print(
        f"Rendered {report['line_count']} directed lines "
        f"({report['duration_seconds']:.2f}s) to {args.output_dir / (args.stem + '.wav')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
