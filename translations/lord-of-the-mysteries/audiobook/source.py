"""Canonical source loading, verification, and lossless Docs insertion planning.

The payload stores one-based, half-open Google Docs ranges, while Python text
slices are zero-based. Ledger and insertion offsets stay in payload-text
coordinates; style ranges are converted once when the ledger is built.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
from typing import Any


def load_payload(path: Path) -> dict[str, Any]:
    """Load the canonical Docs payload and validate its basic shape."""

    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("text"), str):
        raise ValueError(f"{path} does not contain a Docs payload with text")
    for key in ("length", "chapter_ranges", "italic_ranges", "footnote_ranges"):
        if key not in payload:
            raise ValueError(f"{path} is missing required payload field: {key}")
    return payload


def verify_payload(payload: dict[str, Any], expected_text_sha256: str) -> dict[str, Any]:
    """Verify canonical text identity and return a machine-readable receipt."""

    text = payload.get("text")
    if not isinstance(text, str):
        raise ValueError("payload text must be a string")

    actual_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if not hmac.compare_digest(actual_sha256, expected_text_sha256):
        raise ValueError(
            "canonical payload hash mismatch: "
            f"expected {expected_text_sha256}, got {actual_sha256}"
        )

    length = len(text)
    if payload.get("length") != length:
        raise ValueError(
            f"payload length mismatch: metadata says {payload.get('length')}, text has {length}"
        )

    for key in ("chapter_ranges", "italic_ranges", "footnote_ranges"):
        previous_end = 0
        for span in payload.get(key, []):
            if (
                not isinstance(span, list)
                or len(span) != 2
                or not all(isinstance(value, int) for value in span)
            ):
                raise ValueError(f"invalid {key} span: {span!r}")
            start, end = span
            if start < previous_end or start < 1 or end <= start or end > length + 1:
                raise ValueError(f"invalid or unordered {key} span: {span!r}")
            previous_end = end

    return {
        "verified": True,
        "sha256": actual_sha256,
        "length": length,
        "chapter_count": len(payload.get("chapter_ranges", [])),
        "italic_count": len(payload.get("italic_ranges", [])),
        "footnote_count": len(payload.get("footnote_ranges", [])),
    }


def _text_spans(spans: list[list[int]]) -> list[tuple[int, int]]:
    """Convert one-based, half-open Docs spans to zero-based text spans."""

    return [(start - 1, end - 1) for start, end in spans]


def _overlaps(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    """Return whether a half-open text interval intersects any text span."""

    return any(start < span_end and end > span_start for span_start, span_end in spans)


def _front_kind(start: int, front: dict[str, list[int]]) -> str | None:
    # Front ranges in the payload use Docs coordinates (one-based), whereas
    # block offsets are zero-based. Only the start offset is needed here.
    zero_based_start = start + 1
    for kind in ("title", "subtitle", "label"):
        span = front.get(kind)
        if span and span[0] <= zero_based_start < span[1]:
            return kind
    return None


def build_block_ledger(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Build ordered paragraph blocks whose concatenation is exactly payload text.

    Newlines remain attached to their paragraph so joining ``block['text']`` is
    lossless. Style flags indicate that a block intersects the corresponding
    canonical range; formatting can therefore be applied without reflowing it.
    """

    text = payload["text"]
    verify_payload(payload, hashlib.sha256(text.encode("utf-8")).hexdigest())

    chapter_ranges = _text_spans(payload.get("chapter_ranges", []))
    italic_ranges = _text_spans(payload.get("italic_ranges", []))
    footnote_ranges = _text_spans(payload.get("footnote_ranges", []))
    front = payload.get("front", {})

    ledger: list[dict[str, Any]] = []
    cursor = 0
    chapter = 0
    chapter_index = 0

    for block_id, block_text in enumerate(text.splitlines(keepends=True)):
        start = cursor
        end = start + len(block_text)
        cursor = end

        while chapter_index < len(chapter_ranges) and start >= chapter_ranges[chapter_index][1]:
            chapter_index += 1
        if chapter_index < len(chapter_ranges) and start >= chapter_ranges[chapter_index][0]:
            chapter = chapter_index + 1

        is_heading = any(
            span_start <= start < span_end for span_start, span_end in chapter_ranges
        )
        kind = "heading" if is_heading else (_front_kind(start, front) or "paragraph")
        if _overlaps(start, end, footnote_ranges):
            kind = "footnote"

        ledger.append(
            {
                "block_id": block_id,
                "kind": kind,
                "text": block_text,
                "start_index": start,
                "end_index": end,
                "chapter": chapter,
                "italic": _overlaps(start, end, italic_ranges),
                "footnote": _overlaps(start, end, footnote_ranges),
            }
        )

    if cursor != len(text):
        raise ValueError("block ledger did not preserve the complete payload text")
    return ledger


def build_insertion_plan(
    payload: dict[str, Any], max_chars: int = 4000
) -> list[dict[str, Any]]:
    """Group paragraph blocks into lossless Docs insertion requests.

    Normal paragraphs are never split. If a paragraph alone exceeds the request
    limit, it is split into bounded pieces and its block ID is repeated so the
    insertion record still identifies all source text represented by each piece.
    """

    if max_chars <= 0:
        raise ValueError("max_chars must be positive")

    ledger = build_block_ledger(payload)
    grouped: list[tuple[str, list[int]]] = []
    current_text = ""
    current_ids: list[int] = []

    def flush() -> None:
        nonlocal current_text, current_ids
        if current_text:
            grouped.append((current_text, current_ids))
            current_text = ""
            current_ids = []

    for block in ledger:
        block_text = block["text"]
        block_id = block["block_id"]
        if len(block_text) <= max_chars:
            if current_text and len(current_text) + len(block_text) > max_chars:
                flush()
            current_text += block_text
            current_ids.append(block_id)
            continue

        flush()
        for offset in range(0, len(block_text), max_chars):
            grouped.append((block_text[offset : offset + max_chars], [block_id]))

    flush()

    plan: list[dict[str, Any]] = []
    cursor = 0
    for chunk_id, (chunk_text, block_ids) in enumerate(grouped):
        end = cursor + len(chunk_text)
        plan.append(
            {
                "chunk_id": chunk_id,
                "text": chunk_text,
                "start_index": cursor,
                "end_index": end,
                "block_ids": block_ids,
            }
        )
        cursor = end

    if cursor != len(payload["text"]):
        raise ValueError("insertion plan did not preserve the complete payload text")
    return plan
