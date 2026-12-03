#!/usr/bin/env python3
"""Structure-preserving PDF extractor for the Converter translation pipeline.

Emits one JSON block per logical paragraph, keeping:
  - heading vs body (by font size)
  - full-paragraph italics (by font name)
  - paragraph boundaries (by layout-mode blank lines)
  - page provenance, so page-ranged batches stay auditable

Usage:
    python3 pdf_extract.py <book.pdf> <first_page> <last_page> > out.json
"""
import json
import re
import sys

from pypdf import PdfReader

TERMINAL = ('.', '!', '?', '"', "\u2019", "\u201d", ':', '\u2026', '-', '*')
FOOTNOTE = re.compile(r'^\d+\.\s')
ROMAN = re.compile(r'^[IVXLC]+$')


def page_rows(page):
    rows = []

    def visitor(text, cm, tm, fontdict, fontsize):
        if text.strip():
            base = str((fontdict or {}).get('/BaseFont') or '')
            rows.append((round(fontsize, 1), base, text))

    page.extract_text(visitor_text=visitor)
    return rows


def split_blocks(layout):
    blocks, cur = [], []
    for line in layout.split('\n'):
        if line.strip():
            cur.append(line)
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    return blocks


def norm(text):
    text = fix_ligatures(text.replace('\xa0', ' '))
    return re.sub(r'\s+', ' ', text).strip()


def heading_size(rows, block_text):
    """Display size of the glyphs that begin this block, else None."""
    head = norm(' '.join(block_text))[:10]
    if not head:
        return None
    for size, _base, text in rows:
        if norm(text).startswith(head):
            return size if size >= 14 else None
    return None


def block_is_italic(rows, block_text):
    """True when the block opens in an italic face."""
    probe = norm(' '.join(block_text))[:40]
    for _size, base, text in rows:
        t = norm(text)
        if t and probe.startswith(t[:25]) and 'Italic' in base:
            return True
    return False


def body_text(block):
    """Join wrapped lines into one paragraph.

    Repairs soft hyphenation ('averagelooking' -> 'average-looking') without
    touching real compounds that the source already carries as one word.
    """
    out = ''
    for line in block:
        piece = line.strip()
        if not out:
            out = piece
            continue
        if out.endswith('-'):
            prefix = out[:-1].rsplit(' ', 1)[-1].lower()
            # the source hyphenates real compounds (average-looking,
            # two bedroom stays one word); only drop the hyphen when the
            # line break created it
            out = out[:-1] + ('-' if prefix in COMPOUND_PREFIX else '') + piece
        else:
            out = out + ' ' + piece
    return norm(out)


# words the source edition sets with a real hyphen, so a line break inside
# them must not swallow it
COMPOUND_PREFIX = {
    'average', 'ill', 'well', 'self', 'half', 'part', 'mid', 'long',
    'short', 'high', 'low', 'old', 'so', 'all', 'ever', 'good', 'bad',
    'black', 'white', 'dark', 'light', 'red', 'blue', 'green', 'grey',
    'gray', 'life', 'death', 'door', 'eye', 'iron', 'wood', 'hand',
    'crown', 'blood', 'brain', 'bone', 'heart', 'water', 'stone', 'night',
    'day', 'first', 'second', 'third', 'left', 'right', 'up', 'down',
    'in', 'out', 'over', 'under', 'cross', 'counter', 'anti', 'pre',
    'post', 'non', 'semi', 'sub', 'super', 'inter', 'multi', 'single',
    'double', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight',
    'nine', 'ten', 'twenty', 'thirty', 'forty', 'fifty', 'hundred',
    'man', 'wife', 'husband', 'bread', 'book', 'note', 'snow', 'fire',
}

# the pdf embeds fi/fl/ff ligatures as single glyphs
LIGATURES = {
    '\ufb00': 'ff', '\ufb01': 'fi', '\ufb02': 'fl', '\ufb03': 'ffi',
    '\ufb04': 'ffl', '\ufb05': 'st', '\ufb06': 'st',
}


def fix_ligatures(text):
    for glyph, plain in LIGATURES.items():
        text = text.replace(glyph, plain)
    return text


def classify(block, rows):
    text = norm(' '.join(block))
    if not text:
        return None
    if ROMAN.match(text) and len(text) <= 5:
        return {'type': 'part', 'italic': False, 'text': text}
    size = heading_size(rows, block)
    if size or re.match(r'^(Chapter|CHAPTER|Part|PART)\s*\d*', text):
        return {'type': 'heading', 'italic': False, 'text': text,
                'size': size}
    if FOOTNOTE.match(text):
        return {'type': 'footnote', 'italic': False, 'text': text}
    return {'type': 'para', 'italic': block_is_italic(rows, block),
            'text': body_text(block)}


def extract(path, start, end):
    reader = PdfReader(path)
    blocks = []
    for idx in range(start - 1, end):
        page = reader.pages[idx]
        layout = (page.extract_text(extraction_mode='layout') or '')
        layout = layout.replace('\xa0', ' ')
        rows = page_rows(page)
        for block in split_blocks(layout):
            item = classify(block, rows)
            if item:
                item['page'] = idx + 1
                blocks.append(item)

    merged = []
    for b in blocks:
        if (merged and b['type'] == 'para' and merged[-1]['type'] == 'para'
                and merged[-1].get('page_to', merged[-1]['page']) != b['page']):
            prev = merged[-1]
            # a paragraph split by the page seam: the new page starts
            # mid-sentence, so no capital letter opens it
            if not prev['text'].endswith(TERMINAL):
                joiner = '' if prev['text'].endswith('-') else ' '
                prev['text'] = (prev['text'].rstrip('-') + joiner
                                + b['text']).strip()
                prev['page_to'] = b['page']
                continue
        merged.append(dict(b))
    return merged


if __name__ == '__main__':
    data = extract(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
    json.dump(data, sys.stdout, ensure_ascii=False, indent=1)
