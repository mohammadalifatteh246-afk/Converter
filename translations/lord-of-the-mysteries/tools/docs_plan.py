#!/usr/bin/env python3
"""Produce the exact Google Docs request batches for the whole book.

Everything is derived from the payload's plain text, so offsets are computed
by one rule everywhere: a paragraph starting at index i ends at i+len(line),
and the next paragraph's newline occupies that index.

Usage:
    python3 docs_plan.py            # -> book/docs-plan.json
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAYLOAD = ROOT / 'book' / 'docs-payload.json'
OUT = ROOT / 'book' / 'docs-plan.json'

CRIMSON = {'red': 0.549, 'green': 0.122, 'blue': 0.157}
INK = {'red': 0.105, 'green': 0.102, 'blue': 0.09}
MUTED = {'red': 0.29, 'green': 0.27, 'blue': 0.235}
BODY_FONT = 'EB Garamond'


def style_range(start, end, italic=None, bold=None, size=None, color=None,
                weight=None):
    ts = {}
    fields = []
    if italic is not None:
        ts['italic'] = italic
        fields.append('italic')
    if bold is not None:
        ts['bold'] = bold
        fields.append('bold')
    if size is not None:
        ts['fontSize'] = {'magnitude': size, 'unit': 'PT'}
        fields.append('fontSize')
    if color is not None:
        ts['foregroundColor'] = {'color': {'rgbColor': color}}
        fields.append('foregroundColor')
    if weight is not None:
        ts['weightedFontFamily'] = {'fontFamily': BODY_FONT, 'weight': weight}
        fields.append('weightedFontFamily')
    return {'updateTextStyle': {'range': {'startIndex': start,
                                          'endIndex': end},
                                'textStyle': ts, 'fields': ','.join(fields)}}


def para_range(start, end, named=None, align=None, page_break=None):
    ps, fields = {}, []
    if named:
        ps['namedStyleType'] = named
        fields.append('namedStyleType')
    if align:
        ps['alignment'] = align
        fields.append('alignment')
    if page_break is not None:
        ps['pageBreakBefore'] = page_break
        fields.append('pageBreakBefore')
    return {'updateParagraphStyle': {'range': {'startIndex': start,
                                               'endIndex': end},
                                     'paragraphStyle': ps,
                                     'fields': ','.join(fields)}}


def build():
    data = json.loads(PAYLOAD.read_text(encoding='utf-8'))
    lines = data['text'].split('\n')
    chapters = {c[0] for c in data['chapter_ranges']}
    footnotes = {f[0] for f in data['footnote_ranges']}

    # index of the first character of each line
    starts, cur = [], 1
    for line in lines:
        starts.append(cur)
        cur += len(line) + 1

    text_requests, para_requests = [], []
    chapter_spans = []

    for line, start in zip(lines, starts):
        end = start + len(line)
        if line == 'Lord of the Mysteries':
            para_requests.append(para_range(start, end + 1, 'TITLE', 'CENTER'))
            text_requests.append(style_range(start, end, bold=True, size=26,
                                             color=CRIMSON, weight=700,
                                             italic=False))
        elif line.startswith('Vol. 1: Clown'):
            para_requests.append(para_range(start, end + 1, 'SUBTITLE',
                                            'CENTER'))
            text_requests.append(style_range(start, end, italic=True, size=12,
                                             color=MUTED, weight=400,
                                             bold=False))
        elif line in chapters:
            para_requests.append(para_range(start, end + 1, 'HEADING_1',
                                            'CENTER', page_break=True))
            text_requests.append(style_range(start, end, bold=True, size=17,
                                             color=CRIMSON, weight=700,
                                             italic=False))
            chapter_spans.append([start, end])
        elif start in footnotes:
            para_requests.append(para_range(start, end + 1, 'NORMAL_TEXT',
                                            'JUSTIFIED'))
            text_requests.append(style_range(start, end, bold=False, size=8,
                                             color=MUTED, weight=400,
                                             italic=False))
        else:
            para_requests.append(para_range(start, end + 1, 'NORMAL_TEXT',
                                            'JUSTIFIED'))
            text_requests.append(style_range(start, end, bold=False, italic=False,
                                             size=11, color=INK, weight=400))

    # whole-paragraph italics from the payload
    italic_requests = [style_range(s, e, italic=True)
                       for s, e in data['italic_ranges']]

    batches = []
    for group in (para_requests, text_requests, italic_requests):
        for i in range(0, len(group), 200):
            batches.append(group[i:i + 200])

    plan = {'insert_text': data['text'],
            'doc_length': 1 + len(data['text']) + 1,
            'batches': batches,
            'counts': {'paragraphs': len(para_requests),
                       'text_runs': len(text_requests),
                       'italics': len(italic_requests),
                       'batches': len(batches)},
            'chapter_spans': chapter_spans,
            'head': data['text'][:120],
            'tail': data['text'][-120:]}
    return plan


if __name__ == '__main__':
    plan = build()
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=1),
                   encoding='utf-8')
    print(plan['counts'])
    print('doc length', plan['doc_length'])
    print('request batch sizes', [len(b) for b in plan['batches']])
