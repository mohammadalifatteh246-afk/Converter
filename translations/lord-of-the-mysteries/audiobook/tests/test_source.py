"""Tests for the canonical narration source ledger."""

from __future__ import annotations

import sys
from pathlib import Path

AUDIOBOOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIOBOOK))

from source import (  # noqa: E402
    build_block_ledger,
    build_insertion_plan,
    load_payload,
    verify_payload,
)


BOOK = AUDIOBOOK.parent / "book"
PAYLOAD_PATH = BOOK / "docs-payload.json"
EXPECTED_SHA256 = "2360dde71d31a7583bf65d18cefac979c64adcef36af4ef6cc7251d6df3e7364"


def test_payload_hash_length_and_counts() -> None:
    payload = load_payload(PAYLOAD_PATH)

    result = verify_payload(payload, EXPECTED_SHA256)

    assert result["sha256"] == EXPECTED_SHA256
    assert result["length"] == 64633
    assert len(payload["chapter_ranges"]) == 5
    assert len(payload["italic_ranges"]) == 77
    assert len(payload["footnote_ranges"]) == 1


def test_block_ledger_preserves_order_and_text() -> None:
    payload = load_payload(PAYLOAD_PATH)

    ledger = build_block_ledger(payload)

    assert [block["block_id"] for block in ledger] == list(range(len(ledger)))
    assert all(block["end_index"] - block["start_index"] == len(block["text"]) for block in ledger)
    assert all(ledger[i]["end_index"] == ledger[i + 1]["start_index"] for i in range(len(ledger) - 1))
    assert "".join(block["text"] for block in ledger) == payload["text"].replace("\n", "\n")
    assert ledger[0]["start_index"] == 0
    assert ledger[-1]["end_index"] == len(payload["text"])

    required = {"block_id", "kind", "text", "start_index", "end_index", "chapter", "italic", "footnote"}
    assert all(required <= set(block) for block in ledger)
    italic_blocks = [block for block in ledger if block["italic"]]
    footnote_blocks = [block for block in ledger if block["footnote"]]
    assert italic_blocks
    assert footnote_blocks
    headings = [block for block in ledger if block["kind"] == "heading"]
    assert len(headings) == 5
    assert headings[0]["chapter"] == 1
    assert headings[0]["text"] == "Chapter 1: Crimson\n"
    assert headings[0]["start_index"] == 94


def test_insertion_plan_is_lossless() -> None:
    payload = load_payload(PAYLOAD_PATH)
    ledger = build_block_ledger(payload)

    plan = build_insertion_plan(payload)
    assert "".join(chunk["text"] for chunk in plan) == payload["text"]
    assert all(len(chunk["text"]) <= 4000 for chunk in plan)
    assert all(chunk["block_ids"] for chunk in plan)
    assert [block_id for chunk in plan for block_id in chunk["block_ids"]] == [
        block["block_id"] for block in ledger
    ]

    # Tiny limits force oversized paragraphs to be split without losing text.
    for max_chars in (1, 64):
        plan = build_insertion_plan(payload, max_chars=max_chars)
        assert "".join(chunk["text"] for chunk in plan) == payload["text"]
        assert all(0 < len(chunk["text"]) <= max_chars for chunk in plan)
        assert all(chunk["block_ids"] for chunk in plan)
