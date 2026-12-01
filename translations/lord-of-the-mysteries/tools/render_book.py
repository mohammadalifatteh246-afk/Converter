#!/usr/bin/env python3
"""Assemble translated chapters into one book file and check each chapter.

Usage:
    python3 render_book.py <sources_dir_pattern> <chapters...>

Chapters are joined with a blank line so no two blocks ever touch; the batch
is verified chapter by chapter, because that is the unit the source was
extracted in.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS = ROOT / 'batches' / 'chapters'


def render(book, chapter_ids):
    parts = []
    for cid in chapter_ids:
        path = CHAPTERS / f'{cid}.md'
        if not path.exists():
            raise SystemExit(f'missing {path}')
        parts.append(path.read_text(encoding='utf-8').strip())
    out = ROOT / book
    out.write_text('\n\n\n'.join(parts) + '\n', encoding='utf-8')
    return out


def verify(chapter_ids, srcs):
    failed = 0
    for cid, src in zip(chapter_ids, srcs):
        r = subprocess.run(
            [sys.executable, str(ROOT / 'tools' / 'verify_chapter.py'),
             src, str(CHAPTERS / f'{cid}.md')],
            capture_output=True, text=True)
        first = (r.stdout or r.stderr).strip().splitlines()
        head = next((l for l in first if l.startswith(('OK', 'PROBLEMS'))), '?')
        print(f'{cid}: {head}')
        for line in first:
            if line.strip().startswith('- '):
                print('   ', line.strip())
        if r.returncode:
            failed += 1
    return failed


if __name__ == '__main__':
    if sys.argv[1] == 'verify':
        ids = sys.argv[3:]
        sys.exit(1 if verify(ids, sys.argv[2].split(',')) else 0)
    out = render(sys.argv[1], sys.argv[2:])
    print(f'wrote {out}')
