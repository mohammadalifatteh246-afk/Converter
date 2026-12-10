"""Serve the Supertonic audition with no-cache headers and MP3 byte ranges.

Python's basic ``http.server`` can return the right file while still leaving
browsers or preview proxies with stale pages and unseekable audio. This small
server keeps the preview self-contained, disables caching, and implements the
single-range requests used by HTML5 audio players.
"""

from __future__ import annotations

import argparse
import functools
import os
import re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_DIRECTORY = ROOT / "output" / "pilot-supertonic"
_RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)", re.IGNORECASE)


class AuditionRequestHandler(SimpleHTTPRequestHandler):
    server_version = "AuditionHTTP/1.0"
    _range_remaining: int | None = None

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def _send_range_error(self, size: int) -> None:
        self.send_response(416)
        self.send_header("Content-Range", f"bytes */{size}")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def send_head(self):
        self._range_remaining = None
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            return super().send_head()

        try:
            source = open(path, "rb")
        except OSError:
            self.send_error(404, "File not found")
            return None

        size = os.fstat(source.fileno()).st_size
        range_header = self.headers.get("Range")
        if not range_header:
            self.send_response(200)
            self.send_header("Content-Type", self.guess_type(path))
            self.send_header("Content-Length", str(size))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            return source

        match = _RANGE_RE.fullmatch(range_header.strip())
        if not match or not any(match.groups()):
            source.close()
            self._send_range_error(size)
            return None

        first, last = match.groups()
        if first:
            start = int(first)
            end = int(last) if last else size - 1
        else:
            suffix_length = int(last)
            start = max(size - suffix_length, 0)
            end = size - 1

        if start < 0 or start >= size or end < start:
            source.close()
            self._send_range_error(size)
            return None
        end = min(end, size - 1)

        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        source.seek(start)
        self._range_remaining = end - start + 1
        return source

    def copyfile(self, source, outputfile) -> None:
        if self._range_remaining is None:
            return super().copyfile(source, outputfile)

        remaining = self._range_remaining
        try:
            while remaining > 0:
                chunk = source.read(min(64 * 1024, remaining))
                if not chunk:
                    break
                outputfile.write(chunk)
                remaining -= len(chunk)
        finally:
            self._range_remaining = None


def create_server(directory: Path, port: int = 8000) -> ThreadingHTTPServer:
    directory = Path(directory).resolve()
    if not directory.is_dir():
        raise FileNotFoundError(f"audition directory does not exist: {directory}")
    handler = functools.partial(AuditionRequestHandler, directory=str(directory))
    return ThreadingHTTPServer(("0.0.0.0", port), handler)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_DIRECTORY)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = create_server(args.directory, args.port)
    print(f"Serving {args.directory} at http://0.0.0.0:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
