#!/usr/bin/env python3
"""Build the whole Google Doc book text layout in one deterministic pass.

Why this exists: patching a live Doc by guessed offsets corrupted it once.
Here every paragraph's index is computed from the text itself, before a single
request is sent, so image insertion and formatting can never drift.

Output: book/docs-build.json
  chunks   -> append_text payloads, in order
  format   -> request batches (no index shift)
  images   -> insertInlineImage requests, descending index (no shift for others)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from book_matter import PLATES  # noqa: E402

REF = 'c048b98'
CDN = ('https://cdn.statically.io/gh/mohammadalifatteh246-afk/Converter/'
       f'{REF}/translations/lord-of-the-mysteries/book/assets/')

TITLE = 'Lord of the Mysteries'
SUBTITLE = 'Vol. 1: Clown — Hinglish anuvaad'
CREDITS = 'Hindi-first · Roman script · Converter'

INDEX = [
    'Contents',
    'Front Cover',
    'Full Cover',
    'Copyright',
    'Synopsis',
    'Chapter 1: Crimson',
    'Chapter 2: Situation',
    'Chapter 3: Melissa',
    'Chapter 4: Divination',
    'Chapter 5: Ritual',
    'End of Volume',
    'Pathways Guide',
    'Image Gallery',
    'Character Cards',
    'Maps — Tingen · Divination Club',
    'To Be Continued: Faceless',
]

CRIMSON = {'red': 0.549, 'green': 0.122, 'blue': 0.157}
INK = {'red': 0.105, 'green': 0.102, 'blue': 0.09}
MUTED = {'red': 0.29, 'green': 0.27, 'blue': 0.235}


def asset(name):
    stem = name.rsplit('.', 1)[0]
    for ext in ('.jpg', '.png'):
        if (ROOT / 'book' / 'assets' / (stem + ext)).exists():
            return stem + ext
    raise SystemExit('missing plate ' + name)


def build():
    payload = json.loads((ROOT / 'book' / 'docs-payload.json')
                         .read_text())['text']
    body = payload[payload.index('Chapter 1: Crimson'):]

    lines = ['']                       # 1: front cover image
    tags = [('cover', 'front-cover.jpg')]
    lines += [TITLE, SUBTITLE, CREDITS]
    tags += [('title', None)] * 3
    # the front index lists the chapters actually translated, not a fixed five
    chapter_names = [ln for ln in body.split('\n') if ln.startswith('Chapter ')]
    index = ([e for e in INDEX if not e.startswith('Chapter ')]
             + chapter_names
             + [e for e in INDEX if e.startswith(('End of Volume',
                                                  'Pathways Guide'))])
    lines += index
    tags += [('index', None)] * len(index)

    # front matter plates: full cover, copyright, synopsis
    for name in ('full-cover.jpg', 'copyright.jpg', 'synopsis.jpg'):
        lines.append('')
        tags.append(('plate', name))

    body_lines = body.split('\n')
    # chapter titles get their own styling; everything else is body text
    for ln in body_lines:
        if ln == '':
            continue
        lines.append(ln)
        tags.append(('chapter' if ln.startswith('Chapter ') else 'body', None))

    back = PLATES[4:]
    for name, caption, size, own in back:
        if caption:
            lines.append(caption)
            tags.append(('caption', None))
        else:
            lines.append('·')
            tags.append(('caption', None))
        lines.append('')
        tags.append(('plate', asset(name)))

    text = '\n'.join(lines) + '\n'

    # ---- paragraph offsets ----
    starts, i = [], 1
    for ln in lines:
        starts.append(i)
        i += len(ln) + 1
    end = i                                   # == end_index

    def rng(k):
        return starts[k], starts[k] + len(lines[k]) + 1

    fmt = []
    img = []
    for k, (kind, name) in enumerate(tags):
        s, e = rng(k)
        if kind == 'title':
            fmt.append({'updateParagraphStyle': {
                'range': {'startIndex': s, 'endIndex': e},
                'paragraphStyle': {'alignment': 'CENTER'},
                'fields': 'alignment'}})
            fmt.append({'updateTextStyle': {
                'range': {'startIndex': s, 'endIndex': s + len(lines[k])},
                'textStyle': {'bold': True, 'italic': False,
                              'fontSize': {'magnitude': 26, 'unit': 'PT'},
                              'foregroundColor': {'color': {'rgbColor': CRIMSON}},
                              'weightedFontFamily': {'fontFamily': 'EB Garamond',
                                                     'weight': 700}},
                'fields': 'bold,italic,fontSize,foregroundColor,'
                          'weightedFontFamily'}})
        elif kind == 'index':
            first = lines[k] == 'Contents'
            fmt.append({'updateParagraphStyle': {
                'range': {'startIndex': s, 'endIndex': e},
                'paragraphStyle': {'alignment': 'CENTER',
                                   'pageBreakBefore': first},
                'fields': 'alignment,pageBreakBefore'}})
            fmt.append({'updateTextStyle': {
                'range': {'startIndex': s, 'endIndex': s + len(lines[k])},
                'textStyle': (dict(bold=True, italic=False,
                                   fontSize={'magnitude': 17, 'unit': 'PT'},
                                   foregroundColor={'color': {'rgbColor': CRIMSON}},
                                   weightedFontFamily={'fontFamily': 'EB Garamond',
                                                       'weight': 700})
                              if first else
                              dict(bold=False, italic=False,
                                   fontSize={'magnitude': 10, 'unit': 'PT'},
                                   foregroundColor={'color': {'rgbColor': MUTED}},
                                   weightedFontFamily={'fontFamily': 'EB Garamond',
                                                       'weight': 400})),
                'fields': 'bold,italic,fontSize,foregroundColor,'
                          'weightedFontFamily'}})
        elif kind == 'chapter':
            fmt.append({'updateParagraphStyle': {
                'range': {'startIndex': s, 'endIndex': e},
                'paragraphStyle': {'namedStyleType': 'HEADING_1',
                                   'alignment': 'CENTER',
                                   'pageBreakBefore': True},
                'fields': 'namedStyleType,alignment,pageBreakBefore'}})
        elif kind == 'caption':
            fmt.append({'updateParagraphStyle': {
                'range': {'startIndex': s, 'endIndex': e},
                'paragraphStyle': {'alignment': 'CENTER',
                                   'pageBreakBefore': True},
                'fields': 'alignment,pageBreakBefore'}})
            fmt.append({'updateTextStyle': {
                'range': {'startIndex': s, 'endIndex': s + len(lines[k])},
                'textStyle': {'italic': False, 'bold': False,
                              'fontSize': {'magnitude': 8.5, 'unit': 'PT'},
                              'foregroundColor': {'color': {'rgbColor': MUTED}}},
                'fields': 'italic,bold,fontSize,foregroundColor'}})
        elif kind == 'plate':
            w, h = dict((n, sz) for n, _, sz, _ in PLATES).get(name, (311.8, 402.5))
            img.append({'insertInlineImage': {
                'location': {'index': s},
                'objectSize': {'width': {'magnitude': round(w, 1), 'unit': 'PT'},
                               'height': {'magnitude': round(h, 1), 'unit': 'PT'}},
                'uri': CDN + name}})
            # image paragraph: centred, starts a page, and the caption line
            # right after it must NOT also break
            fmt.append({'updateParagraphStyle': {
                'range': {'startIndex': s, 'endIndex': s + 2},
                'paragraphStyle': {'alignment': 'CENTER',
                                   'pageBreakBefore': len(lines[k]) == 0},
                'fields': 'alignment,pageBreakBefore'}})

    # captions that follow a plate paragraph belong on the plate's page
    for k, (kind, _) in enumerate(tags):
        if kind == 'caption' and k > 0 and tags[k - 1][0] == 'plate':
            pending = fmt  # caption paragraph page break: keep, plate page
    # body text normalisation: everything that is plain body
    for k, (kind, _) in enumerate(tags):
        if kind in ('body',):
            s, e = rng(k)
            fmt.append({'updateParagraphStyle': {
                'range': {'startIndex': s, 'endIndex': e},
                'paragraphStyle': {'alignment': 'JUSTIFIED',
                                   'namedStyleType': 'NORMAL_TEXT'},
                'fields': 'alignment,namedStyleType'}})

    img.sort(key=lambda r: -r['insertInlineImage']['location']['index'])

    # insert_text is exact: it inserts the string, nothing else. Appending with
    # append_text had hidden newline bookkeeping and shifted every later index,
    # so the whole book is written with chunked insert_text from index 1.
    full = '\n'.join(lines)
    chunks, cur, cur_len = [], [], 0
    for ln in lines:
        cur.append(ln)
        cur_len += len(ln) + 1
        if cur_len > 6000:
            chunks.append(cur)
            cur, cur_len = [], 0
    if cur:
        chunks.append(cur)
    texts = ['\n'.join(ch) + '\n' for ch in chunks]
    texts[-1] = texts[-1][:-1]          # the document's own newline closes it

    assert sum(len(t) for t in texts) == len(full), 'chunk split lost text'
    assert 2 + len(full) == end, 'index plan does not close'

    return {'document_id': None,
            'end_index': end,
            'lines': len(lines),
            'texts': texts,
            'format': fmt,
            'images': img,
            'check': {'first': lines[:6], 'last': lines[-4:]}}


if __name__ == '__main__':
    plan = build()
    out = ROOT / 'book' / 'docs-build.json'
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    print('lines', plan['lines'], 'end', plan['end_index'],
          'chunks', len(plan['texts']), 'format', len(plan['format']),
          'images', len(plan['images']))
    print('first', plan['check']['first'])
    print('last', plan['check']['last'])
    print([len(t) for t in plan['texts']])
    print('->', out)
