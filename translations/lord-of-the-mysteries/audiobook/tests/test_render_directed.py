"""Tests for pairing directed lines with their candidate spoken rendering."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

AUDIOBOOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIOBOOK))

import director  # noqa: E402
import render_directed  # noqa: E402

SCRIPT_PATH = AUDIOBOOK / "work" / "director-script-ch05-s02.md"
SPOKEN_PATH = AUDIOBOOK / "work" / "director-spoken-ch05-s02.json"
SCENE_ID = "ch05-s02"


def _plan() -> dict:
    lines = director.parse_script(SCRIPT_PATH.read_text(encoding="utf-8"))
    scene = render_directed.load_scene(SCENE_ID)
    coverage = director.verify_coverage(lines, render_directed.canonical_scene_text(scene))
    return director.compile_plan(
        lines, cast=director.assign_cast(lines), coverage=coverage
    )


def test_committed_script_covers_the_canonical_scene_word_for_word() -> None:
    plan = _plan()
    assert plan["coverage"]["covered"] is True
    assert plan["coverage"]["missing_words"] == []
    assert plan["coverage"]["extra_words"] == []
    scene = render_directed.load_scene(SCENE_ID)
    assert plan["coverage"]["canonical_sha256"] == scene["source_text_sha256"]


def test_spoken_sidecar_pairs_one_to_one_with_every_directed_line() -> None:
    plan = _plan()
    spoken = json.loads(SPOKEN_PATH.read_text(encoding="utf-8"))
    paired = render_directed.pair_spoken_lines(plan["entries"], spoken)
    assert len(paired) == len(plan["entries"])
    assert all(entry["spoken_text"] for entry in paired)
    assert all(entry["lang"] == "hi" for entry in paired)
    assert len({entry["spoken_text_sha256"] for entry in paired}) == len(paired)
    assert paired[0]["source_text_sha256"] != paired[0]["spoken_text_sha256"]


def test_spoken_sidecar_must_not_skip_a_line() -> None:
    plan = _plan()
    spoken = json.loads(SPOKEN_PATH.read_text(encoding="utf-8"))
    spoken["lines"] = spoken["lines"][:-1]
    with pytest.raises(ValueError, match="directed lines"):
        render_directed.pair_spoken_lines(plan["entries"], spoken)


def test_cast_covers_narrator_and_both_genders_for_this_scene() -> None:
    plan = _plan()
    cast = plan["cast"]
    assert cast["narrator"].startswith("M")
    assert cast["fortune-teller"].startswith("F")
    assert cast["zhou-mingrui"].startswith("M")
    assert cast["zhou-mingrui"] != cast["narrator"]
