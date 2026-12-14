#!/usr/bin/env python3
"""Rye typography plan for the Google Doc, with every index derived from text.

The Doc's layout comes from tools/docs_build.py, so the indices here are
recomputed the same way instead of being copied from a live read: read the
definitive plan, walk it line by line, and emit the exact ranges that need the
display face.

Rye is not installed locally for Google Docs: it is a Google Fonts family, so
Docs resolves it by name ("Rye") on Google's side and renders the real cut --
nothing is substituted. This script only decides *where* it goes.

Sizing: the Doc's text box is 800 px wide for a 420 pt A5 page, so pt = px / 2.
The same points are hard-coded in build_book_pdf.py (TITLE_PT/CHAPTER_PT), which
is what keeps the PDF and the Doc visually identical.

Output: book/docs-type-plan.json
  {'requests': [...batchUpdate requests...], 'targets': {...sizes used...}}

WARNING -- these indices are *plan* indices, not live Doc indices.
The live Doc drifted from this plan (rewritten front matter, plus one extra
character per inserted plate), and the drift is NOT uniform: measured with
find_text the same run sat at +0 for the front matter, +3..+5 for the chapter
titles and +4..+19 for the back matter. Text-style requests still worked
because they were applied before the 20 images went in, but treat every index
here as a starting point only: confirm it against a live find_text anchor
before applying, and record what was actually applied in
book/docs-applied.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from book_matter import PLATES  # noqa: E402

CRIMSON = {'red': 0.549, 'green': 0.122, 'blue': 0.157}
MUTED = {'red': 0.29, 'green': 0.27, 'blue': 0.235}
RYE = 'Rye'

TITLE = 'Lord of the Mysteries'
SUBTITLE = 'Vol. 1: Clown — Hinglish anuvaad'

# Every caption Rye has to set, measured in tools/docs_build.py's pixel/point
# space. The widest string is 16.8 em, so 29 px is the ceiling that keeps a
# single line inside the 800 px text box; shorter marks get more size.
SIZES = {
    TITLE: 29,
    SUBTITLE: 23,
    'Contents': 21,
    'End of Volume': 27,
    'Pathways Guide': 26,
    'End of Volume — Pathways Guide': 22,
    'Twilight Giant Pathway': 18,
    'Death Pathway': 21,
    'Darkness Pathway': 19,
    'Image Gallery': 22,
    'Character Cards': 21,
    'Maps — Tingen · Divination Club': 18,
    '·': 28,                # the mark that stands in for a caption-less plate
    'Audrey Hall — Justice': 19,
    'Alger Wilson — The Hanged Man': 15,
    'Derrick Berg — The Sun': 18,
    'Klein Moretti — Seer': 19,
    'Klein Moretti — Nighthawk': 17,
    'Dunn Smith': 22,
    'Tingen City — Loen Kingdom': 17,
    'Divination Club': 21,
    'To Be Continued — Faceless': 17,
    'To Be Continued: Faceless': 17,
}
DEFAULT_SIZE = 19          # any caption not listed above
CHAPTER_SIZE = 21          # the Doc's Heading 1 is 21 px; Rye sits at 10.5pt

# The Doc builder emits a lone '·' for plates without a caption (character card
# 1, the closing poster). It is a section mark, not body text, so it gets the
# display face at the largest size that still looks like a mark, not a blot.
BLANK_MARKS = {'·'}


def plan():
    doc = json.loads((ROOT / 'book' / 'docs-build.json').read_text())
    lines = []
    for chunk in doc['texts']:
        lines.extend(chunk.split('\n'))
    if lines and lines[-1] == '':
        lines.pop()
    # docs-build.json drops the document's own trailing newline in the last
    # chunk, so the line list above is exactly the paragraph list.

    starts, i = [], 1
    for ln in lines:
        starts.append(i)
        i += len(ln) + 1
    end = i

    caption_texts = {c for _, c, _, _ in PLATES if c}
    requests = []
    targets = []

    def rye(s, text, px, color=CRIMSON, bold=False):
        requests.append({'updateTextStyle': {
            'range': {'startIndex': s, 'endIndex': s + len(text)},
            'textStyle': {
                'bold': bold, 'italic': False,
                'fontSize': {'magnitude': px / 2, 'unit': 'PT'},
                'foregroundColor': {'color': {'rgbColor': color}},
                'weightedFontFamily': {'fontFamily': RYE, 'weight': 400},
            },
            'fields': 'bold,italic,fontSize,foregroundColor,weightedFontFamily',
        }})

    for k, text in enumerate(lines):
        s = starts[k]
        if text in (TITLE, SUBTITLE):
            rye(s, text, SIZES[text], CRIMSON, bold=(text == TITLE))
            targets.append((k, text, SIZES[text]))
        elif text == 'Contents':
            rye(s, text, SIZES[text])
            targets.append((k, text, SIZES[text]))
        elif text.startswith('Chapter ') and k < len(lines) - 1:
            # chapter headings: Rye at the Doc's Heading 1 size, centred
            rye(s, text, CHAPTER_SIZE)
            targets.append((k, text, CHAPTER_SIZE))
        elif text in caption_texts or text in BLANK_MARKS:
            px = SIZES.get(text, DEFAULT_SIZE)
            rye(s, text, px, CRIMSON if px >= 20 else MUTED)
            targets.append((k, text, px))

    return {'document_id': None,
            'end_index': end,
            'requests': requests,
            'targets': {'count': len(targets), 'sizes': {t: p for _, t, p in targets}},
            'measured': {t: px for t, px in SIZES.items()}}


if __name__ == '__main__':
    p = plan()
    out = ROOT / 'book' / 'docs-type-plan.json'
    out.write_text(json.dumps(p, ensure_ascii=False, indent=1))
    print('requests', len(p['requests']), 'end', p['end_index'])
    for t, px in p['targets']['sizes'].items():
        print(f'  {px:>4}px  {px / 2:>5.1f}pt  {t}')
    print('->', out)
