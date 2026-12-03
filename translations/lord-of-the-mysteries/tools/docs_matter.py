#!/usr/bin/env python3
"""Compute the exact Google Docs offsets for the front matter, the chapter
index, and the back-matter plates.

Docs rules used here (all verified against the live document):
  * a paragraph occupies [start, start+len(line)] and its newline is at the end
  * insertText at index i places text before whatever was at i
  * append_text inserts at (end_index - 1), i.e. just before the final newline
  * inserting one inline image adds exactly one code unit

Emits book/docs-matter.json with ready-to-send request batches.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from book_matter import plates  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / 'book' / 'docs-state.json'
OUT = ROOT / 'book' / 'docs-matter.json'
REF = '27cae20'
CDN = ('https://cdn.statically.io/gh/mohammadalifatteh246-afk/Converter/'
       f'{REF}/translations/lord-of-the-mysteries/book/assets/')

DOC_ID = '14mlNBH2jJYkkdtOXtCwHDdAM4PNPQLtLEmB3EftnJ_w'

INDEX_LINES = [
    'Contents',
    'FRONT COVER',
    'FULL COVER',
    'VOLUME 1: CLOWN',
    'COPYRIGHT',
    'SYNOPSIS',
    'CHAPTER 1: CRIMSON',
    'CHAPTER 2: SITUATION',
    'CHAPTER 3: MELISSA',
    'CHAPTER 4: DIVINATION',
    'CHAPTER 5: RITUAL',
    'END OF VOLUME',
    'PATHWAYS GUIDE',
    'IMAGE GALLERY',
    'CHARACTER CARDS',
    'MAPS — TINGEN · DIVINATION CLUB',
    'TO BE CONTINUED: FACELESS',
]


def style_range(start, end, **kw):
    ts, fields = {}, []
    if 'italic' in kw:
        ts['italic'] = kw['italic']; fields.append('italic')
    if 'bold' in kw:
        ts['bold'] = kw['bold']; fields.append('bold')
    if 'size' in kw:
        ts['fontSize'] = {'magnitude': kw['size'], 'unit': 'PT'}
        fields.append('fontSize')
    if 'color' in kw:
        ts['foregroundColor'] = {'color': {'rgbColor': kw['color']}}
        fields.append('foregroundColor')
    if 'weight' in kw:
        ts['weightedFontFamily'] = {'fontFamily': 'EB Garamond',
                                    'weight': kw['weight']}
        fields.append('weightedFontFamily')
    return {'updateTextStyle': {'range': {'startIndex': start, 'endIndex': end},
                                'textStyle': ts, 'fields': ','.join(fields)}}


def para(start, end, align='CENTER', page_break=None):
    ps = {'alignment': align}
    fields = ['alignment']
    if page_break is not None:
        ps['pageBreakBefore'] = page_break
        fields.append('pageBreakBefore')
    return {'updateParagraphStyle': {'range': {'startIndex': start,
                                               'endIndex': end},
                                     'paragraphStyle': ps,
                                     'fields': ','.join(fields)}}


def image(idx, name, w, h):
    return {'insertInlineImage': {
        'location': {'index': idx},
        'objectSize': {'width': {'magnitude': w, 'unit': 'PT'},
                       'height': {'magnitude': h, 'unit': 'PT'}},
        'uri': CDN + name}}


def build():
    state = json.loads(STATE.read_text())
    body_start = 771            # where chapter 1 body begins (after stray fix)
    plan = {'document_id': DOC_ID, 'steps': []}

    # ---------- 1. chapter index, on its own page ----------
    block = '\n'.join(INDEX_LINES) + '\n' + '\n' * 3   # + 3 empty paragraphs
    spans, cur = [], body_start
    for line in INDEX_LINES:
        spans.append((cur, cur + len(line)))
        cur += len(line) + 1
    empties = [cur + i * 1 for i in range(3)]          # starts of the 3 blanks

    req = []
    for i, (s, e) in enumerate(spans):
        if i == 0:
            req.append(para(s, e + 1, 'CENTER', True))
            req.append(style_range(s, e, bold=True, italic=False, size=17,
                                   color={'red': 0.549, 'green': 0.122,
                                          'blue': 0.157}, weight=700))
        else:
            req.append(para(s, e + 1, 'CENTER', False))
            req.append(style_range(s, e, bold=False, italic=False, size=10,
                                   color={'red': 0.29, 'green': 0.27,
                                          'blue': 0.235}, weight=400))
    plan['steps'].append({'id': 'index-text', 'insert_at': body_start,
                          'text': block, 'requests': req,
                          'spans': spans, 'empties': empties})

    # ---------- 2. front plates (full cover, copyright, synopsis) ----------
    front = [p for p in plates()][1:4]
    imgs, req = [], []
    for k, (path, caption, (w, h), _own) in enumerate(front):
        at = empties[k]
        imgs.append(image(at, path.name, w, h))
        req.append(para(at, at + 2, 'CENTER', True))
    plan['steps'].append({'id': 'front-plates', 'requests': imgs[::-1],
                          'after': req,
                          'order': [f.name for f, *_ in front]})

    # ---------- 3. back matter ----------
    back = [p for p in plates()][4:]
    plan['steps'].append({'id': 'back-text',
                          'append': '\n' + '\n'.join(c or '' for _, c, _, _ in back),
                          'captions': [c for _, c, _, _ in back]})
    plan['steps'].append({'id': 'back-plates',
                          'order': [f.name for f, *_ in back],
                          'sizes': [[w, h] for _, _, (w, h), _ in back]})
    return plan


if __name__ == '__main__':
    plan = build()
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=1),
                   encoding='utf-8')
    for st in plan['steps']:
        print(st['id'])
        if 'spans' in st:
            print('  index spans', st['spans'][0], '...', st['spans'][-1])
            print('  empty paras', st['empties'])
            print('  text len', len(st['text']))
    print('->', OUT)
