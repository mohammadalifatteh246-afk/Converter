"""Tests for the director-script parser, coverage gate and control compiler."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

AUDIOBOOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIOBOOK))

import director  # noqa: E402

SCRIPT = """
**[N - Narrator]**
[Emotion: Calm, Descriptive | Pitch: Mid | Pace: Moderate]
Mez par khule cards dekhe bina hi.[cite: 1]

[Emotion: Dark, Suspenseful | Pitch: Low | Pace: Slow]
Unhone unhe ek gaddi me tarteeb diya.

**[F - Fortune-teller]**
[Emotion: Hushed, Inviting | Pitch: Mid-High | Pace: Slow]
"Pehle cards shuffle karo aur gaddi cut karo,"

**[M - Zhou Mingrui (Inner Thought)]**
[Emotion: Smug, Guarded | Pitch: Mid-Low | Pace: Fast]
Main aisi chalaakiyan bahut dekh chuka hoon!
""".strip()


def test_citation_markers_are_stripped_without_touching_words() -> None:
    assert director.strip_citation_markers("Abc.[cite: 1] Def.[cite: 12, 13]") == "Abc. Def."
    assert director.strip_citation_markers("No markers here.") == "No markers here."


def test_parse_script_reads_speaker_identity_and_direction() -> None:
    lines = director.parse_script(SCRIPT)
    assert [line["speaker_id"] for line in lines] == [
        "narrator",
        "narrator",
        "fortune-teller",
        "zhou-mingrui",
    ]
    assert lines[0]["role"] == "narrator"
    assert lines[0]["gender"] == "neutral"
    assert lines[0]["text"] == "Mez par khule cards dekhe bina hi."
    assert lines[1]["emotion"] == "Dark, Suspenseful"
    assert lines[2]["gender"] == "feminine"
    assert lines[2]["character"] == "Fortune-teller"
    assert lines[3]["gender"] == "masculine"
    assert lines[3]["character"] == "Zhou Mingrui"
    assert lines[3]["inner_thought"] is True
    assert lines[0]["inner_thought"] is False


def test_unknown_direction_values_fail_loudly() -> None:
    bad = "**[N - Narrator]**\n[Emotion: Calm | Pitch: Supersonic | Pace: Moderate]\nHello."
    with pytest.raises(ValueError, match="Supersonic"):
        director.parse_script(bad)

    worse = "**[N - Narrator]**\n[Emotion: Calm | Pitch: Mid | Pace: Teleporting]\nHello."
    with pytest.raises(ValueError, match="Teleporting"):
        director.parse_script(worse)


def test_pace_and_pitch_synonyms_resolve_to_engine_controls() -> None:
    assert director.pace_to_speed("Flat") == director.pace_to_speed("Moderate")
    assert director.pace_to_speed("Loud and Fast") == director.pace_to_speed("Fast")
    assert director.pace_to_speed("Very Slow, Theatrical") == director.pace_to_speed("Very Slow")
    assert director.pace_to_speed("Slow") < director.pace_to_speed("Fast")
    assert director.pitch_to_semitones("Mid") == 0.0
    assert director.pitch_to_semitones("Very Low") < director.pitch_to_semitones("Low") < 0.0
    assert 0.0 < director.pitch_to_semitones("High") < director.pitch_to_semitones("Very High")


def test_zero_omission_gate_compares_against_canonical_text() -> None:
    lines = director.parse_script(SCRIPT)
    canonical = (
        "Mez par khule cards dekhe bina hi.\n"
        "Unhone unhe ek gaddi me tarteeb diya.\n"
        '"Pehle cards shuffle karo aur gaddi cut karo,"\n'
        "Main aisi chalaakiyan bahut dekh chuka hoon!"
    )
    report = director.verify_coverage(lines, canonical)
    assert report["covered"] is True
    assert report["script_word_count"] == report["canonical_word_count"]

    broken = director.verify_coverage(lines, canonical + "\nEk aur jumla jo script me nahi hai.")
    assert broken["covered"] is False
    assert "jumla" in " ".join(broken["missing_words"])


def test_compile_plan_assigns_cast_and_engine_controls() -> None:
    lines = director.parse_script(SCRIPT)
    plan = director.compile_plan(lines, cast=director.assign_cast(lines))
    entries = plan["entries"]
    assert len(entries) == 4
    assert entries[0]["voice"] == entries[1]["voice"]
    assert entries[2]["voice"].startswith("F")
    assert entries[3]["voice"].startswith("M")
    assert entries[1]["speed"] < entries[0]["speed"]
    assert entries[1]["pitch_semitones"] < 0.0
    assert entries[3]["inner_thought"] is True
    assert entries[3]["gain_db"] < 0.0
    assert entries[2]["lead_gap_seconds"] > entries[1]["lead_gap_seconds"]
    assert plan["direct_emotion_control"] is False


def test_pitch_filter_is_a_real_resampling_chain() -> None:
    assert director.pitch_filter(0.0, 44100) == ""
    chain = director.pitch_filter(-2.0, 44100)
    assert "asetrate=39289" in chain
    assert "aresample=44100" in chain
    assert "atempo=" in chain


def test_flatten_plan_removes_every_directed_control() -> None:
    lines = director.parse_script(SCRIPT)
    plan = director.compile_plan(lines, cast=director.assign_cast(lines))
    flat = director.flatten_plan(plan, "M1")
    assert {entry["voice"] for entry in flat["entries"]} == {"M1"}
    assert {entry["pitch_semitones"] for entry in flat["entries"]} == {0.0}
    assert {entry["gain_db"] for entry in flat["entries"]} == {0.0}
    assert len({entry["speed"] for entry in flat["entries"]}) == 1
    assert flat["directed"] is False
    assert len(flat["entries"]) == len(plan["entries"])
