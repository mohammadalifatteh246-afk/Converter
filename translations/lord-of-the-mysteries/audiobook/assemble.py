"""Assemble pre-rendered per-line clips into one directed scene.

The clips come from a high-quality neural speaker, one file per directed line.
Nothing here re-synthesizes or pitch-shifts the voice: humanised delivery must
survive assembly, so the only edits are directed silence, the inner-thought
level offset, and a final loudness master.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from ffmpeg import FFMPEG_PATH

import director

ROOT = Path(__file__).resolve().parent

# Gentle control first, loudness second, then the gain trim, and a hard ceiling
# last so the delivered true peak survives lossy encoding.
MASTER_PREFILTER = "acompressor=threshold=0.08:ratio=3:attack=5:release=90:makeup=3"
MASTER_LOUDNESS = "loudnorm=I=-14:TP=-1.5:LRA=11"
# level=false matters: alimiter auto-levels to the ceiling by default, which
# would undo the loudness pass instead of only catching peaks.
MASTER_CEILING = "alimiter=limit=0.82:level=false"


def master_chain(post_gain_db: float = 0.0) -> str:
    """Compose the mastering chain, keeping the peak ceiling last."""

    parts = [MASTER_PREFILTER, MASTER_LOUDNESS]
    if abs(post_gain_db) > 1e-6:
        parts.append(f"volume={post_gain_db:+.2f}dB")
    parts.append(MASTER_CEILING)
    return ",".join(parts)


def plan_timeline(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Give every line a directed lead silence and an absolute start time."""

    planned: list[dict[str, Any]] = []
    previous_speaker: str | None = None
    cursor = 0.0
    for position, line in enumerate(lines):
        if "duration_seconds" not in line:
            raise KeyError(f"line {line.get('index')} has no measured duration")
        speaker = line["speaker_id"]
        if position == 0:
            # The scene must not open on silence.
            gap = 0.0
        elif line.get("lead_gap_override_seconds") is not None:
            # Chapter and scene joins need a longer, deliberately chosen rest
            # than the per-line defaults give.
            gap = float(line["lead_gap_override_seconds"])
        else:
            gap = (
                director.SPEAKER_CHANGE_GAP
                if speaker != previous_speaker
                else director.SAME_SPEAKER_GAP
            )
            gap += director.emotion_shape(line.get("emotion", ""))[2]
        cursor += gap
        planned.append(
            {
                **line,
                "lead_gap_seconds": round(gap, 3),
                "start_seconds": round(cursor, 3),
                "gain_db": director.INNER_THOUGHT_GAIN_DB
                if line.get("inner_thought")
                else 0.0,
            }
        )
        cursor += float(line["duration_seconds"])
        previous_speaker = speaker
    return planned


def _read(path: Path) -> tuple[np.ndarray, int]:
    samples, rate = sf.read(path, dtype="float32")
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    return samples, int(rate)


def concat_scene(lines: list[dict[str, Any]], clip_dir: Path, output_path: Path) -> dict:
    """Join the planned clips with their directed silences."""

    clip_dir = Path(clip_dir)
    output_path = Path(output_path)
    arrays: list[np.ndarray] = []
    sample_rate: int | None = None
    for line in lines:
        samples, rate = _read(clip_dir / line["audio_file"])
        if sample_rate is None:
            sample_rate = rate
        elif rate != sample_rate:
            raise RuntimeError(f"{line['audio_file']} has a different sample rate")
        gain_db = float(line.get("gain_db", 0.0))
        if abs(gain_db) > 1e-6:
            samples = samples * (10.0 ** (gain_db / 20.0))
        gap = float(line["lead_gap_seconds"])
        if gap > 0:
            arrays.append(np.zeros(int(gap * sample_rate), dtype=np.float32))
        arrays.append(samples)
    if sample_rate is None:
        raise ValueError("no clips to assemble")
    scene = np.concatenate(arrays)
    peak = float(np.max(np.abs(scene)))
    if peak > 0.95:
        scene = scene * (0.95 / peak)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=f".{output_path.name}.", suffix=".wav", dir=output_path.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        sf.write(temporary, scene, sample_rate, format="WAV", subtype="PCM_24")
        os.replace(temporary, output_path)
    finally:
        temporary.unlink(missing_ok=True)
    return {
        "audio_file": output_path.name,
        "sample_rate": sample_rate,
        "channels": 1,
        "duration_seconds": round(scene.size / sample_rate, 6),
        "peak": float(np.max(np.abs(scene))),
    }


def master_and_encode(
    scene_path: Path, master_path: Path, mp3_path: Path, post_gain_db: float = 0.0
) -> None:
    """Master to the delivery target, then encode the listening MP3."""

    chain = master_chain(post_gain_db)
    for arguments in (
        ["-i", str(scene_path), "-af", chain, "-ar", "48000", "-ac", "1",
         "-c:a", "pcm_s24le", str(master_path)],
        ["-i", str(master_path), "-ar", "48000", "-ac", "1",
         "-c:a", "libmp3lame", "-b:a", "192k", str(mp3_path)],
    ):
        subprocess.run(
            [FFMPEG_PATH, "-hide_banner", "-nostats", "-loglevel", "error", "-y", *arguments],
            check=True,
        )


def publish_delivery(stem: str, clip_dir: Path, delivery_dir: Path) -> dict[str, Any]:
    """Copy the finished MP3 and its record into the version-controlled folder.

    Working audio under ``output/`` is ignored by Git and is not preserved
    between sessions, so a finished chapter has to be published somewhere
    durable or it is simply lost. WAV masters and per-line clips stay behind:
    they are reproducible from the manifest and far too large to track.
    """

    clip_dir = Path(clip_dir)
    delivery_dir = Path(delivery_dir)
    mp3 = clip_dir / f"{stem}.mp3"
    if not mp3.is_file():
        raise FileNotFoundError(f"nothing to publish: {mp3.name} does not exist")
    delivery_dir.mkdir(parents=True, exist_ok=True)

    delivered: list[str] = []
    for source in (mp3, clip_dir / f"{stem}-render.json", clip_dir / f"{stem}-qa.json"):
        if source.is_file():
            target = delivery_dir / source.name
            target.write_bytes(source.read_bytes())
            delivered.append(target.name)
    payload = mp3.read_bytes()
    return {
        "stem": stem,
        "delivery_dir": str(delivery_dir),
        "delivered_files": sorted(delivered),
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--clip-dir", type=Path, required=True)
    parser.add_argument("--stem", required=True)
    parser.add_argument("--post-gain-db", type=float, default=0.0)
    parser.add_argument(
        "--delivery-dir",
        type=Path,
        default=ROOT / "delivery",
        help="version-controlled folder that keeps the finished MP3",
    )
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    lines = manifest["lines"]
    for line in lines:
        path = args.clip_dir / line["audio_file"]
        samples, rate = _read(path)
        line["duration_seconds"] = round(samples.size / rate, 6)
        line["audio_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    planned = plan_timeline(lines)

    scene_path = args.clip_dir / f"{args.stem}.wav"
    report = concat_scene(planned, args.clip_dir, scene_path)
    master_and_encode(
        scene_path,
        args.clip_dir / f"{args.stem}-master.wav",
        args.clip_dir / f"{args.stem}.mp3",
        post_gain_db=args.post_gain_db,
    )

    manifest["lines"] = planned
    manifest["assembly"] = report
    manifest["post_gain_db"] = args.post_gain_db
    manifest["status"] = "candidate; requires user listening approval"
    (args.clip_dir / f"{args.stem}-render.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    published = publish_delivery(args.stem, args.clip_dir, args.delivery_dir)
    print(
        f"Assembled {len(planned)} lines -> {report['duration_seconds']:.2f}s; "
        f"published {published['bytes'] / 1e6:.1f} MB to {published['delivery_dir']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
