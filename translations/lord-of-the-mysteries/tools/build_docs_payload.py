#!/usr/bin/env python3
"""Build the exact text + style ranges for the Google Docs book.

Google Docs indexes are UTF-16 code units from 1. Our text is entirely BMP
(no astral characters), so code points and UTF-16 units coincide -- asserted
below rather than assumed.

Usage:
    python3 build_docs_payload.py            # -> book/docs-payload.json
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS = ROOT / 'batches' / 'chapters'
OUT = ROOT / 'book' / 'docs-payload.json'

TITLE = 'Lord of the Mysteries'
SUBTITLE = 'Vol. 1: Clown — Hinglish anuvaad'
LABEL = 'Hindi-first · Roman script · Converter'


def chapter_files():
    found = {}
    for path in sorted(CHAPTERS.glob('ch*.md')):
        m = re.fullmatch(r'ch(\d+)', path.stem)
        if m:
            found[int(m.group(1))] = path
    return [found[k] for k in sorted(found)]


def md_blocks(md):
    out = []
    for chunk in re.split(r'\n\s*\n', md.strip()):
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk.startswith('# '):
            out.append(('chapter', chunk[2:].strip()))
        elif re.match(r'^\d+\.\s', chunk):
            out.append(('footnote', chunk))
        else:
            out.append(('body', chunk))
    return out


def plain(text):
    """Strip the inline markup, returning plain text and italic segments."""
    segments = []
    pos = 0
    result = ''
    for m in re.finditer(r'<em>(.*?)</em>', text, flags=re.S):
        before = text[pos:m.start()]
        result += before
        start = len(result)
        result += m.group(1)
        segments.append((start, len(result)))
        pos = m.end()
    result += text[pos:]
    return result, segments


def build():
    blocks = []
    for path in chapter_files():
        blocks.extend(md_blocks(path.read_text(encoding='utf-8')))

    lines = [TITLE, SUBTITLE, LABEL]
    kinds = ['title', 'subtitle', 'label']
    styles = {}
    italics = []

    # body index starts after the three front paragraphs
    idx = 1 + sum(len(l) + 1 for l in lines)
    front = {'title': (1, 2 + len(TITLE)),
             'subtitle': (3 + len(TITLE), 4 + len(TITLE) + len(SUBTITLE)),
             'label': (5 + len(TITLE) + len(SUBTITLE),
                       6 + len(TITLE) + len(SUBTITLE) + len(LABEL))}

    for kind, text in blocks:
        body, segs = plain(text)
        start = idx
        end = start + len(body)
        if kind == 'chapter':
            styles.setdefault('chapter', []).append((start, end))
        elif kind == 'footnote':
            styles.setdefault('footnote', []).append((start, end))
        else:
            for s, e in segs:
                italics.append((start + s, start + e))
        lines.append(body)
        idx = end + 1

    # no trailing newline: the document supplies the final one, so our
    # offsets line up exactly with Docs' UTF-16 indexes
    full = '\n'.join(lines)
    for ch in full:
        if ord(ch) > 0xFFFF:
            raise SystemExit('astral character found; index math does not hold')

    return {
        'text': full,
        'length': len(full),
        'front': front,
        'chapter_ranges': styles.get('chapter', []),
        'footnote_ranges': styles.get('footnote', []),
        'italic_ranges': italics,
        'counts': {'blocks': len(blocks), 'italics': len(italics),
                   'chapters': len(styles.get('chapter', []))},
    }


if __name__ == '__main__':
    data = build()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1),
                   encoding='utf-8')
    print(f'{OUT}')
    print(data['counts'])
    print('text length', data['length'])
