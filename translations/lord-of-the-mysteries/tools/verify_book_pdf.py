#!/usr/bin/env python3
"""Check the built book PDF for typography bugs before anyone reads it.

Run after build_book_pdf.py:

    python3 tools/verify_book_pdf.py

Everything here is a guard against the failure modes this book has actually
hit, plus the ones a display face brings with it:

1. a font used but not embedded (print shops reject those)
2. a silent fallback to Helvetica (ReportLab's default initial font)
3. a heading glyph missing from Rye, which renders as a notdef box
4. a heading that wrapped because it was too wide for the frame
5. text or images spilling outside the trim/margin box
6. a plate that failed to decode and left an empty page

Exit code is 1 if anything is wrong, so it can gate a commit.
"""
import sys
from pathlib import Path

from PIL import Image
from fontTools.ttLib import TTFont
from pypdf import PdfReader
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as RLTTFont

ROOT = Path(__file__).resolve().parent.parent
REPO = Path(__file__).resolve().parents[3]
PDF = ROOT / 'book' / 'Lord-of-the-Mysteries-Vol-1-Hinglish.pdf'
FONT_DIR = REPO / 'assets' / 'fonts'

MARGIN = 16 * mm
FRAME_PADDING = 6
FRAME_W = A5[0] - 2 * MARGIN - 2 * FRAME_PADDING
PAGE_W, PAGE_H = A5
BLEED_TOL = 0.6          # pt of tolerance on a text line's bbox

problems = []
notes = []


def check(cond, message):
    if not cond:
        problems.append(message)


# ---- 1 & 2: fonts embedded, no fallback -----------------------------------
def check_fonts(reader):
    seen = {}
    for pg in reader.pages:
        for ref in ((pg.get('/Resources') or {}).get('/Font') or {}).values():
            font = ref.get_object()
            key = str(font.get('/BaseFont'))
            desc = font.get('/FontDescriptor')
            desc = desc.get_object() if desc else {}
            seen[key] = {
                'subtype': str(font.get('/Subtype')),
                'embedded': any(k in desc for k in
                                ('/FontFile', '/FontFile2', '/FontFile3')),
                'unicode': '/ToUnicode' in font,
            }
    for name, info in sorted(seen.items()):
        check(info['embedded'],
              f'font {name} is NOT embedded ({info["subtype"]})')
        if name.endswith('Rye-Regular'):
            check(info['unicode'],
                  'Rye subset has no ToUnicode map; text will not search')
    notes.append('fonts: ' + ', '.join(sorted(seen)))
    return seen


# ---- 3: every glyph Rye will be asked for actually exists -----------------
def check_glyphs(display_strings):
    cmap = TTFont(FONT_DIR / 'Rye-Regular.ttf').getBestCmap()
    for text in display_strings:
        missing = sorted({c for c in text if ord(c) not in cmap})
        check(not missing,
              f'Rye has no glyph for {missing} in {text!r}')


# ---- 4: display strings fit the frame at their chosen size ----------------
def check_fit(display_strings):
    pdfmetrics.registerFont(RLTTFont('Display', FONT_DIR / 'Rye-Regular.ttf'))
    for text, pt in display_strings:
        width = pdfmetrics.stringWidth(text, 'Display', pt)
        check(width <= FRAME_W,
              f'heading {text!r} is {width:.1f}pt wide at {pt}pt, '
              f'wider than the {FRAME_W:.1f}pt frame -> it will wrap')


# ---- 5 & 6: layout bleed, empty pages ------------------------------------
def check_layout(reader):
    text_left = MARGIN - BLEED_TOL
    text_right = PAGE_W - MARGIN + BLEED_TOL
    top = PAGE_H - 18 * mm
    for i, pg in enumerate(reader.pages, 1):
        box = pg.mediabox
        check(abs(float(box.width) - PAGE_W) < 1 and
              abs(float(box.height) - PAGE_H) < 1,
              f'page {i} is not A5 ({box.width} x {box.height})')

    # text extraction gives us the words; the render tells us they landed
    # inside the page. A page with no text at all is legitimate (plates), so
    # empty pages are only flagged when they are also blank white.
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(PDF))
    for i, page in enumerate(doc, 1):
        textpage = page.get_textpage()
        words = textpage.count_rects()
        if words:
            for j in range(words):
                left, bottom, right, top_ = textpage.get_rect(j)
                # pdfium's rects are device coords from the top-left corner
                check(text_left - 1 <= left and right <= text_right + 1,
                      f'page {i}: text spills into the margin '
                      f'(x {left:.1f}..{right:.1f}, allowed '
                      f'{text_left:.1f}..{text_right:.1f})')
                check(bottom >= -BLEED_TOL and top_ <= PAGE_H + BLEED_TOL,
                      f'page {i}: text outside the page '
                      f'(y {bottom:.1f}..{top_:.1f})')
        else:
            img = page.render(scale=0.4).to_pil().convert('L')
            lo, _hi = img.getextrema()
            # pure white is 255 everywhere; anything darker means artwork
            check(lo < 250,
                  f'page {i} has neither text nor artwork (blank page)')


def check_chapter_page_starts(reader):
    """Every chapter must OPEN on a fresh page, right after the previous one ends.

    User rule (standing): naya chapter pichhle chapter ke aakhri page par shuru
    nahi hota -- pehle check karo last translated chapter kis page par khatam
    hota hai, phir agla chapter usse AGLE page se shuru karo. Yeh PDF (PageBreak)
    aur Google Doc (pageBreakBefore: true) dono par lagu hai.

    Here we verify the PDF side: a chapter heading line must be the FIRST text on
    its page (the Contents page carries every heading too, so matches there are
    skipped by only accepting pages whose text starts with the heading).
    """
    import re
    starts = {}
    for number, pg in enumerate(reader.pages, 1):
        text = (pg.extract_text() or '').strip()
        first = text.splitlines()[0] if text else ''
        # The Contents can spill onto several pages, and a spilled page starts
        # with a chapter row too ("Chapter 29: ... .. 211"). A row carries dot
        # leaders plus a page number; the real heading carries neither.
        if first.startswith('Contents') or re.search(r'(\.{2,}|…)\s*\d+$', first):
            continue
        m = re.match(r'^Chapter (\d+): ', first)
        if m:
            starts.setdefault(int(m.group(1)), number)
    check(starts, 'no chapter opens a page (chapter heading is never first on a page)')
    ordered = sorted(starts.items())
    for (a, pa), (b, pb) in zip(ordered, ordered[1:]):
        check(pb > pa,
              f'Chapter {b} starts on page {pb}, at or before Chapter {a} '
              f'(page {pa}) -- chapters must not share a page')
    # The chapter that opens last must have its whole body before the back matter
    if ordered:
        last_ch, last_page = ordered[-1]
        back = None
        for number, pg in enumerate(reader.pages, 1):
            if re.search(r'(?m)^\s*End of Volume\s*$', pg.extract_text() or ''):
                back = number
                break
        check(back is None or last_page < back,
              f'Chapter {last_ch} opens on page {last_page}, after back matter p{back}')
    notes.append('chapter opens: ' + ', '.join(
        f'Ch{c}=p{p}' for c, p in ordered))
    return starts


def main():
    if not PDF.exists():
        sys.exit(f'missing {PDF}; run build_book_pdf.py first')

    reader = PdfReader(str(PDF))
    before = len(reader.pages)
    check(before > 0, 'PDF has no pages')
    check_chapter_page_starts(reader)

    from build_book_pdf import TITLE_TEXT, S, display_pt  # noqa: E402
    strings = [(TITLE_TEXT, display_pt(TITLE_TEXT, 24)),
               ('Vol. 1: Clown', display_pt('Vol. 1: Clown', 15)),
               ('Contents', S['contents'].fontSize)]

    # collect the real display strings from the chapters that were rendered
    import re
    heads = []
    for pg in reader.pages:
        for line in (pg.extract_text() or '').splitlines():
            if re.match(r'^Chapter \d+: ', line.strip()):
                heads.append(line.strip())
    check(heads, 'no chapter headings found in the PDF at all')
    for h in sorted(set(heads)):
        strings.append((h, display_pt(h, 15)))

    # section marks and captions use the same face at 15pt
    marks = ['Contents', 'End of Volume', 'Pathways Guide', 'Twilight Giant Pathway',
             'Death Pathway', 'Darkness Pathway', 'Image Gallery',
             'Audrey Hall — Justice', 'Alger Wilson — The Hanged Man',
             'Derrick Berg — The Sun', 'Klein Moretti — Seer',
             'Klein Moretti — Nighthawk', 'Dunn Smith',
             'Tingen City — Loen Kingdom', 'Divination Club',
             'To Be Continued — Faceless', 'Full Cover', 'Copyright', 'Synopsis']
    for m in marks:
        strings.append((m, display_pt(m, 15)))

    check_fonts(reader)
    check_glyphs([t for t, _ in strings])
    check_fit(strings)
    check_layout(reader)

    print(f'pages: {len(reader.pages)}')
    for n in notes:
        print(n)
    if problems:
        print(f'\n{len(problems)} problem(s):')
        for p in problems:
            print('  -', p)
        return 1
    print('\nOK: fonts embedded, no fallback, every display glyph present, '
          'no heading overflow, no bleed, no blank pages')
    return 0


if __name__ == '__main__':
    sys.exit(main())
