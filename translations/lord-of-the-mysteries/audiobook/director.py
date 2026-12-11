"""Compile a director-style TTS script into controls this engine really has.

The director script format is:

    **[N - Narrator]**
    [Emotion: Dark, Suspenseful | Pitch: Low | Pace: Slow]
    Exact canonical text, two to three sentences.

    **[M - Zhou Mingrui (Inner Thought)]**
    [Emotion: Smug, Guarded | Pitch: Mid-Low | Pace: Fast]
    Exact canonical text.

Honest capability mapping, because Supertonic exposes no emotion or pitch knob:

* speaker tag  -> a cast voice style (``M1``-``M5``, ``F1``-``F5``)
* ``Pace``     -> the SDK ``speed`` parameter (native engine control)
* ``Pitch``    -> a post-synthesis FFmpeg resampling shift in semitones
* ``Emotion``  -> speed/pitch micro-offsets, lead silence and ``<breath>`` only
* inner thought-> quieter, slightly darker, slightly closer treatment

Nothing here claims an emotion token, SSML, or word-boundary timestamps. Every
emotional result is produced by controls that exist, and the canonical Roman
source text is never rewritten: the zero-omission gate compares the script back
against the canonical payload text.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent

_CITATION_RE = re.compile(r"\s*\[cite:[^\]]*\]")
_SPEAKER_RE = re.compile(r"^\*{0,2}\[\s*([NMF])\s*-\s*([^\]]+?)\s*\]\*{0,2}$")
_DIRECTION_RE = re.compile(r"^\[\s*Emotion:\s*(.+?)\s*\|\s*Pitch:\s*(.+?)\s*\|\s*Pace:\s*(.+?)\s*\]$")
_WORD_RE = re.compile(r"[\w’'-]+", re.UNICODE)

GENDERS = {"N": "neutral", "M": "masculine", "F": "feminine"}

# Pitch is realised as a semitone shift. The range stays deliberately narrow:
# beyond roughly three semitones a resampling shift starts to sound synthetic.
PITCH_SEMITONES: dict[str, float] = {
    "very low": -2.5,
    "low": -1.5,
    "mid-low": -0.75,
    "mid": 0.0,
    "mid-high": 0.75,
    "high": 1.5,
    "very high": 2.5,
}

# Pace maps onto the native Supertonic speed parameter.
PACE_SPEED: dict[str, float] = {
    "very slow": 0.78,
    "slow": 0.86,
    "moderate": 0.95,
    "fast": 1.08,
    "very fast": 1.15,
    "rapid": 1.22,
}

# Director shorthand seen in real scripts, resolved onto the pace vocabulary.
PACE_SYNONYMS: dict[str, str] = {
    "steady": "moderate",
    "flat": "moderate",
    "measured": "moderate",
    "neutral": "moderate",
    "normal": "moderate",
    "loud": "moderate",
    "firm": "moderate",
    "deliberate": "slow",
    "emphasized": "slow",
    "reverb-like": "slow",
    "theatrical": "very slow",
    "drawn out": "very slow",
    "sharp": "fast",
    "bouncy": "fast",
    "urgent": "fast",
    "accelerating": "fast",
    "frantic": "very fast",
    "breathless": "very fast",
}

# Emotion keywords only nudge controls that exist. Values are
# (speed delta, semitone delta, extra lead silence in seconds, breath tag).
EMOTION_SHAPES: dict[str, tuple[float, float, float, bool]] = {
    "pain": (-0.04, 0.25, 0.20, True),
    "panic": (0.06, 0.50, 0.00, True),
    "terrified": (0.04, 0.50, 0.10, True),
    "terror": (0.02, 0.40, 0.20, True),
    "shock": (0.04, 0.45, 0.25, True),
    "fear": (-0.02, 0.25, 0.15, True),
    "anger": (0.04, 0.20, 0.05, False),
    "furious": (0.06, 0.35, 0.05, False),
    "rage": (0.08, 0.45, 0.00, False),
    "yelling": (0.06, 0.40, 0.00, False),
    "sad": (-0.05, -0.30, 0.25, True),
    "sadness": (-0.05, -0.30, 0.25, True),
    "heartbroken": (-0.06, -0.25, 0.30, True),
    "mournful": (-0.06, -0.35, 0.30, True),
    "grim": (-0.04, -0.35, 0.20, False),
    "dread": (-0.06, -0.45, 0.35, True),
    "suspense": (-0.04, -0.25, 0.25, False),
    "suspenseful": (-0.04, -0.25, 0.25, False),
    "tense": (-0.02, -0.15, 0.20, False),
    "whisper": (-0.06, -0.20, 0.25, True),
    "hushed": (-0.05, -0.15, 0.20, True),
    "reveal": (-0.05, -0.30, 0.35, True),
    "realization": (-0.04, -0.20, 0.30, True),
    "epiphany": (0.02, 0.30, 0.25, True),
    "excited": (0.06, 0.30, 0.00, False),
    "excitement": (0.06, 0.30, 0.00, False),
    "comedic": (0.03, 0.15, 0.05, False),
    "humorous": (0.03, 0.15, 0.05, False),
    "amused": (0.02, 0.10, 0.05, False),
    "smug": (0.02, 0.05, 0.05, False),
    "sarcastic": (0.00, 0.10, 0.10, False),
    "pleading": (0.04, 0.30, 0.05, True),
    "apologetic": (-0.03, -0.10, 0.15, False),
    "guarded": (-0.02, -0.10, 0.15, False),
    "calm": (0.00, 0.00, 0.05, False),
    "warm": (-0.02, -0.10, 0.10, False),
    "resolve": (-0.03, -0.20, 0.20, False),
    "determined": (-0.02, -0.15, 0.15, False),
}

SPEED_RANGE = (0.70, 1.30)
SEMITONE_RANGE = (-3.0, 3.0)
SPEAKER_CHANGE_GAP = 0.45
SAME_SPEAKER_GAP = 0.22
INNER_THOUGHT_GAIN_DB = -2.5
INNER_THOUGHT_SEMITONES = -0.5
INNER_THOUGHT_SPEED_DELTA = -0.03
INNER_THOUGHT_LOWPASS_HZ = 7200

DEFAULT_MALE_VOICES = ["M1", "M2", "M3", "M4", "M5"]
DEFAULT_FEMALE_VOICES = ["F1", "F2", "F3", "F4", "F5"]
DEFAULT_NARRATOR_VOICE = "M1"


def strip_citation_markers(text: str) -> str:
    """Remove ``[cite: n]`` research artifacts without altering any word."""

    return _CITATION_RE.sub("", text)


def _slug(name: str) -> str:
    value = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return value or "unnamed"


def _parse_speaker(raw: str, marker: str) -> dict[str, Any]:
    inner_thought = False
    alias: str | None = None
    name = raw.strip()
    match = re.match(r"^(.*?)\s*\((.+?)\)\s*$", name)
    if match:
        name, parenthetical = match.group(1).strip(), match.group(2).strip()
        if parenthetical.lower() in {"inner thought", "inner thoughts", "thought"}:
            inner_thought = True
        else:
            alias = parenthetical
    role = "narrator" if marker == "N" else "character"
    return {
        "role": role,
        "gender": GENDERS[marker],
        "character": None if role == "narrator" else name,
        "alias": alias,
        "inner_thought": inner_thought,
        "speaker_id": "narrator" if role == "narrator" else _slug(name),
        "speaker_tag": f"[{marker} - {raw.strip()}]",
    }


def pitch_to_semitones(value: str) -> float:
    """Resolve a director pitch word to a semitone shift."""

    key = value.strip().lower()
    if key in PITCH_SEMITONES:
        return PITCH_SEMITONES[key]
    for part in (piece.strip().lower() for piece in key.split(",")):
        if part in PITCH_SEMITONES:
            return PITCH_SEMITONES[part]
    raise ValueError(
        f"unknown Pitch value {value!r}; use one of {sorted(PITCH_SEMITONES)}"
    )


def pace_to_speed(value: str) -> float:
    """Resolve a director pace word to the engine speed parameter."""

    tokens = re.split(r"[^\w-]+", value.strip().lower())
    tokens = [token for token in tokens if token]
    phrases = [
        [" ".join(tokens[i : i + size]) for i in range(len(tokens) - size + 1)]
        for size in (2, 1)
    ]
    # A real pace word always outranks a shorthand such as "Loud" or "Firm",
    # and a two-word pace ("very fast") outranks its head word ("fast").
    for table in (PACE_SPEED, PACE_SYNONYMS):
        for group in phrases:
            for phrase in group:
                if phrase in table:
                    resolved = table[phrase]
                    return resolved if isinstance(resolved, float) else PACE_SPEED[resolved]
    raise ValueError(
        f"unknown Pace value {value!r}; use one of {sorted(PACE_SPEED) + sorted(PACE_SYNONYMS)}"
    )


def emotion_shape(emotion: str) -> tuple[float, float, float, bool]:
    """Collect micro-offsets for every recognised keyword in an emotion label."""

    text = emotion.lower()
    speed_delta = pitch_delta = lead_delta = 0.0
    breath = False
    for keyword, (ds, dp, dl, br) in EMOTION_SHAPES.items():
        if keyword in text:
            speed_delta += ds
            pitch_delta += dp
            lead_delta = max(lead_delta, dl)
            breath = breath or br
    return speed_delta, pitch_delta, lead_delta, breath


def parse_script(script: str) -> list[dict[str, Any]]:
    """Parse a director script into validated, ordered directed lines."""

    speaker: dict[str, Any] | None = None
    direction: tuple[str, str, str] | None = None
    buffer: list[str] = []
    lines: list[dict[str, Any]] = []

    def flush() -> None:
        nonlocal buffer
        text = strip_citation_markers("\n".join(buffer)).strip()
        buffer = []
        if not text:
            return
        if speaker is None or direction is None:
            raise ValueError("script text appears before a speaker tag and direction")
        emotion, pitch, pace = direction
        lines.append(
            {
                **speaker,
                "emotion": emotion,
                "pitch": pitch,
                "pace": pace,
                "pitch_semitones": pitch_to_semitones(pitch),
                "pace_speed": pace_to_speed(pace),
                "text": text,
                "word_count": len(_WORD_RE.findall(text)),
                "source_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            }
        )

    for raw_line in strip_citation_markers(script).splitlines():
        stripped = raw_line.strip()
        if not stripped:
            buffer.append("")
            continue
        if stripped.startswith(("#", ">", "<!--")):
            # Markdown headings and editorial notes are not narrated text.
            continue
        speaker_match = _SPEAKER_RE.match(stripped)
        if speaker_match:
            flush()
            speaker = _parse_speaker(speaker_match.group(2), speaker_match.group(1))
            direction = None
            continue
        direction_match = _DIRECTION_RE.match(stripped)
        if direction_match:
            flush()
            pitch_to_semitones(direction_match.group(2))
            pace_to_speed(direction_match.group(3))
            direction = (
                direction_match.group(1),
                direction_match.group(2),
                direction_match.group(3),
            )
            continue
        buffer.append(stripped)
    flush()
    if not lines:
        raise ValueError("no directed lines were found in the script")
    return lines


def _words(text: str) -> list[str]:
    return [word.lower() for word in _WORD_RE.findall(strip_citation_markers(text))]


def verify_coverage(lines: list[dict[str, Any]], canonical_text: str) -> dict[str, Any]:
    """Enforce the zero-omission rule against the canonical source text."""

    script_words = [word for line in lines for word in _words(line["text"])]
    canonical_words = _words(canonical_text)
    missing: list[str] = []
    extra: list[str] = []
    index = 0
    for word in canonical_words:
        if index < len(script_words) and script_words[index] == word:
            index += 1
        else:
            missing.append(word)
    if index < len(script_words):
        extra = script_words[index:]
    return {
        "covered": not missing and not extra,
        "script_word_count": len(script_words),
        "canonical_word_count": len(canonical_words),
        "missing_words": missing[:40],
        "extra_words": extra[:40],
        "canonical_sha256": hashlib.sha256(canonical_text.encode("utf-8")).hexdigest(),
    }


def assign_cast(
    lines: list[dict[str, Any]],
    *,
    narrator_voice: str = DEFAULT_NARRATOR_VOICE,
    male_voices: list[str] | None = None,
    female_voices: list[str] | None = None,
) -> dict[str, str]:
    """Deterministically cast one voice style per speaker, in first-appearance order."""

    males = [voice for voice in (male_voices or DEFAULT_MALE_VOICES) if voice != narrator_voice]
    females = list(female_voices or DEFAULT_FEMALE_VOICES)
    cast: dict[str, str] = {}
    for line in lines:
        speaker = line["speaker_id"]
        if speaker in cast:
            continue
        if line["role"] == "narrator":
            cast[speaker] = narrator_voice
        elif line["gender"] == "feminine":
            cast[speaker] = females[len(
                [v for k, v in cast.items() if v in females]
            ) % len(females)]
        else:
            cast[speaker] = males[len(
                [v for k, v in cast.items() if v in males]
            ) % len(males)]
    return cast


def _clamp(value: float, bounds: tuple[float, float]) -> float:
    return max(bounds[0], min(bounds[1], value))


def compile_plan(
    lines: list[dict[str, Any]],
    *,
    cast: dict[str, str],
    coverage: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Turn directed lines into concrete, engine-supported render instructions."""

    entries: list[dict[str, Any]] = []
    previous_speaker: str | None = None
    for index, line in enumerate(lines, start=1):
        speaker = line["speaker_id"]
        if speaker not in cast:
            raise KeyError(f"speaker {speaker!r} has no cast voice")
        speed_delta, pitch_delta, lead_delta, breath = emotion_shape(line["emotion"])
        speed = line["pace_speed"] + speed_delta
        semitones = line["pitch_semitones"] + pitch_delta
        gain_db = 0.0
        if line["inner_thought"]:
            speed += INNER_THOUGHT_SPEED_DELTA
            semitones += INNER_THOUGHT_SEMITONES
            gain_db += INNER_THOUGHT_GAIN_DB
        lead_gap = (
            SPEAKER_CHANGE_GAP if previous_speaker not in (None, speaker) else SAME_SPEAKER_GAP
        )
        if index == 1:
            lead_gap = 0.0
        entries.append(
            {
                "index": index,
                "speaker_id": speaker,
                "speaker_tag": line["speaker_tag"],
                "character": line["character"],
                "role": line["role"],
                "gender": line["gender"],
                "inner_thought": line["inner_thought"],
                "emotion": line["emotion"],
                "pitch": line["pitch"],
                "pace": line["pace"],
                "voice": cast[speaker],
                "speed": round(_clamp(speed, SPEED_RANGE), 4),
                "pitch_semitones": round(_clamp(semitones, SEMITONE_RANGE), 4),
                "gain_db": round(gain_db, 3),
                "lead_gap_seconds": round(lead_gap + lead_delta, 3),
                "breath_tag_suggested": breath,
                "lowpass_hz": INNER_THOUGHT_LOWPASS_HZ if line["inner_thought"] else None,
                "source_text": line["text"],
                "source_text_sha256": line["source_text_sha256"],
                "word_count": line["word_count"],
            }
        )
        previous_speaker = speaker
    return {
        "schema_version": 1,
        "status": "candidate; requires user listening approval",
        "cast": cast,
        "entries": entries,
        "line_count": len(entries),
        "coverage": coverage,
        "direct_emotion_control": False,
        "capability_note": (
            "Emotion is produced only by cast voice, engine speed, post-synthesis "
            "semitone shift, level, lead silence and documented <breath> tags. The "
            "engine exposes no emotion token, pitch knob, SSML or word timestamps."
        ),
    }


def flatten_plan(plan: dict[str, Any], voice: str) -> dict[str, Any]:
    """Strip all direction: one voice, one speed, no pitch moves, even gaps.

    This is the honest "before" baseline for A/B listening, not a deliverable.
    """

    entries = []
    for entry in plan["entries"]:
        entries.append(
            {
                **entry,
                "voice": voice,
                "speed": PACE_SPEED["moderate"],
                "pitch_semitones": 0.0,
                "gain_db": 0.0,
                "lowpass_hz": None,
                "lead_gap_seconds": 0.0 if entry["index"] == 1 else 0.30,
                "breath_tag_suggested": False,
            }
        )
    return {
        **plan,
        "status": "undirected baseline for A/B comparison",
        "cast": {speaker: voice for speaker in plan["cast"]},
        "entries": entries,
        "directed": False,
    }


def pitch_filter(semitones: float, sample_rate: int) -> str:
    """Build an FFmpeg chain that shifts pitch while preserving duration."""

    if abs(semitones) < 1e-6:
        return ""
    ratio = 2.0 ** (semitones / 12.0)
    tempo = 1.0 / ratio
    if not 0.5 <= tempo <= 2.0:
        raise ValueError(f"semitone shift {semitones} is outside the safe atempo range")
    return (
        f"asetrate={round(sample_rate * ratio)},"
        f"aresample={sample_rate},"
        f"atempo={tempo:.6f}"
    )


def entry_filter_chain(entry: dict[str, Any], sample_rate: int) -> str:
    """Compose the per-line post-synthesis chain (pitch, closeness, level)."""

    parts = [part for part in [pitch_filter(entry["pitch_semitones"], sample_rate)] if part]
    if entry.get("lowpass_hz"):
        parts.append(f"lowpass=f={int(entry['lowpass_hz'])}")
    if abs(float(entry.get("gain_db", 0.0))) > 1e-6:
        parts.append(f"volume={float(entry['gain_db']):+.3f}dB")
    return ",".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path, help="director script in the tagged format")
    parser.add_argument("--canonical", type=Path, help="canonical text file for the coverage gate")
    parser.add_argument("--out", type=Path, help="write the compiled plan as JSON")
    parser.add_argument("--narrator-voice", default=DEFAULT_NARRATOR_VOICE)
    args = parser.parse_args()

    lines = parse_script(args.script.read_text(encoding="utf-8"))
    coverage = None
    if args.canonical:
        coverage = verify_coverage(lines, args.canonical.read_text(encoding="utf-8"))
        if not coverage["covered"]:
            raise SystemExit(
                "zero-omission gate failed: "
                f"missing={coverage['missing_words'][:10]} extra={coverage['extra_words'][:10]}"
            )
    plan = compile_plan(
        lines,
        cast=assign_cast(lines, narrator_voice=args.narrator_voice),
        coverage=coverage,
    )
    payload = json.dumps(plan, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8")
        print(f"Wrote {args.out} with {plan['line_count']} directed lines")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
