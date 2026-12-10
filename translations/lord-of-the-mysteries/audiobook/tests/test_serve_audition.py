"""Tests for the cache-safe, range-capable audition preview server."""

from __future__ import annotations

import http.client
import sys
import threading
from pathlib import Path

import pytest

AUDIOBOOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIOBOOK))

import serve_audition  # noqa: E402


@pytest.fixture
def preview(tmp_path: Path):
    (tmp_path / "index.html").write_text(
        "<title>Supertonic 3 Hindi Voice Audition</title>", encoding="utf-8"
    )
    (tmp_path / "clip.mp3").write_bytes(bytes(range(256)))
    server = serve_audition.create_server(tmp_path, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _request(port: int, path: str, headers: dict[str, str] | None = None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", path, headers=headers or {})
        response = connection.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        connection.close()


def test_root_is_new_audition_and_disables_caching(preview: int) -> None:
    status, headers, body = _request(preview, "/")
    assert status == 200
    assert b"Supertonic 3 Hindi Voice Audition" in body
    assert "no-store" in headers["Cache-Control"]


def test_audio_supports_byte_ranges(preview: int) -> None:
    status, headers, body = _request(preview, "/clip.mp3", {"Range": "bytes=0-99"})
    assert status == 206
    assert headers["Content-Range"] == "bytes 0-99/256"
    assert headers["Content-Length"] == "100"
    assert headers["Accept-Ranges"] == "bytes"
    assert headers["Content-Type"] == "audio/mpeg"
    assert body == bytes(range(100))


def test_audio_supports_suffix_ranges(preview: int) -> None:
    status, headers, body = _request(preview, "/clip.mp3", {"Range": "bytes=-16"})
    assert status == 206
    assert headers["Content-Range"] == "bytes 240-255/256"
    assert body == bytes(range(240, 256))


def test_full_audio_and_missing_old_audio_have_honest_status(preview: int) -> None:
    status, headers, body = _request(preview, "/clip.mp3")
    assert status == 200
    assert headers["Content-Length"] == "256"
    assert headers["Accept-Ranges"] == "bytes"
    assert body == bytes(range(256))

    status, _, _ = _request(preview, "/pilot-01-pain-hm_omega.mp3")
    assert status == 404
