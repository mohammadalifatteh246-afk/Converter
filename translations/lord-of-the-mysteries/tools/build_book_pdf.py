#!/usr/bin/env python3
"""Build the ONE growing book PDF.

Every translated chapter file in batches/chapters/ is picked up automatically
and appended in order, so this single PDF grows as translation continues --
no per-batch books to juggle.

Usage:
    python3 build_book_pdf.py            # -> book/*.pdf
    python3 build_book_pdf.py --check    # only report what would be included
"""
import html
import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A5
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image,
                                PageBreak, PageTemplate, Paragraph, Spacer)

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
from book_matter import plates as _plates  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPO = Path(__file__).resolve().parents[3]
CHAPTERS = ROOT / 'batches' / 'chapters'
FONT_DIR = REPO / 'assets' / 'fonts'
OUT_DIR = ROOT / 'book'
OUT_NAME = 'Lord-of-the-Mysteries-Vol-1-Hinglish.pdf'
MIN_HEADING_PT = 13.0

TITLE = 'Lord of the Mysteries'
SUBTITLE = 'Vol. 1: Clown — Hinglish anuvaad'
# On the title page the words are set as two blocks: the wide all-caps line
# needs the auto-shrink budget, so 'Vol. 1: Clown' stays a separate stamp.
TITLE_TEXT = 'Lord of the Mysteries'

CRIMSON = colors.HexColor('#8c1f28')
INK = colors.HexColor('#1b1a17')
MUTED = colors.HexColor('#8a8272')
RULE = colors.HexColor('#d8cfbc')

for name, file in (('Body', 'EBGaramond-Regular.ttf'),
                   ('Body-Bold', 'EBGaramond-Bold.ttf'),
                   ('Body-Italic', 'EBGaramond-Regular-Italic.ttf'),
                   ('Body-BoldItalic', 'EBGaramond-Bold-Italic.ttf')):
    pdfmetrics.registerFont(TTFont(name, FONT_DIR / file))
pdfmetrics.registerFontFamily('Body', normal='Body', bold='Body-Bold',
                              italic='Body-Italic',
                              boldItalic='Body-BoldItalic')

# Display face: Rye (SIL OFL). Victorian inline slab -- used only where the
# text is a signpost, never for sentences: its hatched white inner line turns
# to noise under ~12pt, and it has no bold/italic and no Devanagari.
pdfmetrics.registerFont(TTFont('Display', FONT_DIR / 'Rye-Regular.ttf'))

# Widest line a centred heading may occupy inside the frame. Rye is a very
# wide face ("To Be Continued — Faceless" is 367pt at 26pt); anything longer
# wraps into a broken block, so headings auto-shrink instead.
# Frames carry 6pt padding on each side by default, so the usable width is
# narrower than the page minus margins -- forgetting that made the title wrap.
FRAME_PADDING = 6
FRAME_W = A5[0] - 2 * (16 * mm) - 2 * FRAME_PADDING


def display_pt(text, want, floor=MIN_HEADING_PT):
    """Largest size <= `want` at which `text` still fits on one line."""
    pt = want
    while pt > floor and pdfmetrics.stringWidth(text, 'Display', pt) > FRAME_W:
        pt -= 0.5
    return round(pt, 1)


class _Block(Flowable):
    """Fixed vertical space; unlike Spacer it also works at a frame's top."""

    def __init__(self, height):
        Flowable.__init__(self)
        self.height = height

    def wrap(self, aw, ah):
        self.width = aw
        return aw, self.height

    def draw(self):
        pass


def _esc(text):
    """Rye has no bold and no italic, so display strings go in as plain text.

    ReportLab would otherwise fake-bold inside a Rye paragraph, which is the
    one thing this face cannot survive.
    """
    return html.escape(text, quote=False).replace('**', '')


def _display_style(name, text, want, **kw):
    pt = display_pt(text, want)
    return ParagraphStyle(name, fontName='Display', fontSize=pt,
                          leading=round(pt * 1.32, 1), textColor=CRIMSON,
                          alignment=TA_CENTER, **kw)


# Display sizes mirror the Google Doc's plan (tools/docs_type_plan.py), which
# is measured in text-box pixels: pt = px / 2 because A5 is 420pt wide and the
# Doc's text box is 800px. Keeping one table means the two editions agree.
TITLE_PT = 14.5        # Doc: 29px
SUBTITLE_PT = 11.5     # Doc: 23px
CHAPTER_PT = 10.5      # Doc: 21px, matches the Doc's Heading 1


def _title_style():
    return _display_style('title', TITLE_TEXT, TITLE_PT, spaceAfter=2)


def _sub_style():
    return _display_style('sub', 'Vol. 1: Clown — Hinglish anuvaad', SUBTITLE_PT)


def _chapter_style(text):
    return _display_style('chapter', text, CHAPTER_PT, spaceBefore=4,
                          spaceAfter=15)


def _section_style(text, want=TITLE_PT):
    return _display_style('section', text, want, spaceAfter=4)

PAGE_W, PAGE_H = A5
MARGIN = 16 * mm

# Styles that never use the display face live here. Display styles (title,
# subtitle, chapter, section marks) are built per string by _display_style so
# a long heading can shrink instead of wrapping into a broken 3-line block.
S = {
    'tagline': ParagraphStyle('tagline', fontName='Body-Italic', fontSize=11.5,
                              leading=17, textColor=colors.HexColor('#4a453c'),
                              alignment=TA_CENTER),
    'label': ParagraphStyle('label', fontName='Body', fontSize=8.6,
                            leading=12.5, textColor=MUTED,
                            alignment=TA_CENTER),
    # a section mark, not a title: 15pt keeps it the same weight as the
    # chapter headings instead of shouting over the title page
    'contents': ParagraphStyle('contents', fontName='Display', fontSize=15,
                               leading=21, textColor=CRIMSON,
                               alignment=TA_CENTER, spaceAfter=14),
    'body': ParagraphStyle('body', fontName='Body', fontSize=10,
                           leading=15.4,
                           textColor=INK, alignment=TA_JUSTIFY,
                           spaceAfter=5.5, hyphenationLang=''),
    'footnote': ParagraphStyle('footnote', fontName='Body', fontSize=8.2,
                               leading=11.6,
                               textColor=colors.HexColor('#4a453c'),
                               alignment=TA_JUSTIFY, spaceBefore=12,
                               spaceAfter=6, leftIndent=2),
    'toc': ParagraphStyle('toc', fontName='Body', fontSize=9.6, leading=15.5,
                          textColor=INK),
}


def chapter_files(only=None):
    """Translated chapters in numeric order (ch01, ch02, ...).

    `only` limits the set, so a batch can be typeset without waiting for the
    rest of the volume.
    """
    found = {}
    for path in sorted(CHAPTERS.glob('ch*.md')):
        m = re.fullmatch(r'ch(\d+)', path.stem)
        if m:
            found[int(m.group(1))] = path
    keys = sorted(found) if only is None else [k for k in sorted(found)
                                               if k in only]
    return [found[k] for k in keys]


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


def inline(text):
    """Escape, then re-admit only the tags we emit on purpose."""
    text = html.escape(text, quote=False)
    text = text.replace('&lt;em&gt;', '<i>').replace('&lt;/em&gt;', '</i>')
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text, flags=re.S)
    return text


class BookDoc(BaseDocTemplate):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.chapter_pages = []

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == 'chapter':
            text = flowable.getPlainText()
            # 'Contents' uses the same style but is not a chapter: bookmarking
            # it would make the outline jump levels
            if not re.match(r'^(Chapter|CHAPTER)\s+\d+', text):
                return
            self.chapter_pages.append((text, self.page))
            key = f'ch{len(self.chapter_pages)}'
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=0, closed=False)


class EndMark(Flowable):
    """Closing mark on the last page: a display-face stamp, not a footnote."""

    TEXT = 'Itna hi anuvaad hua hai'

    def wrap(self, aw, ah):
        self.width = aw
        self.pt = display_pt(self.TEXT, 13)
        self.h = self.pt * 1.6
        return aw, self.h + 26

    def draw(self):
        c = self.canv
        pt = self.pt
        c.setFont('Display', pt)
        c.setFillColor(CRIMSON)
        c.drawCentredString(self.width / 2, 20, self.TEXT)
        # short rules either side of the mark, sized to the text
        tw = pdfmetrics.stringWidth(self.TEXT, 'Display', pt)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.6)
        y = 20 + pt * 0.34
        for x0, x1 in ((self.width / 2 - tw / 2 - 26,
                        self.width / 2 - tw / 2 - 8),
                       (self.width / 2 + tw / 2 + 8,
                        self.width / 2 + tw / 2 + 26)):
            c.line(x0, y, x1, y)
        c.setFont('Body-Italic', 8.2)
        c.setFillColor(MUTED)
        c.drawCentredString(self.width / 2, 4,
                            'aage ke adhyaay aate rahenge')


def build(pdf_path, chapters, toc_pages=None, batch=None):
    """Typeset `chapters` into a book.

    batch=(label, page_note) drops the source's plates and back matter and sets
    a small batch line under the title: a batch is a reading copy of what was
    translated so far, while the full book keeps the source's front and back
    matter. Same faces and sizes either way, so a batch previews the book.
    """
    blocks = []
    for path in chapters:
        blocks.extend(md_blocks(path.read_text(encoding='utf-8')))

    def deco(canvas, doc):
        canvas.saveState()
        canvas.setFont('Body', 7.2)
        canvas.setFillColor(MUTED)
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN, PAGE_H - 15 * mm, PAGE_W - MARGIN,
                    PAGE_H - 15 * mm)
        if doc.page > 1:
            canvas.drawCentredString(PAGE_W / 2, PAGE_H - 12 * mm,
                                     'Lord of the Mysteries · Hinglish')
            canvas.drawRightString(PAGE_W - MARGIN, 11 * mm, str(doc.page))
        canvas.restoreState()

    # initialFontName: ReportLab opens every page with "BT /F1 <size> Tf" even
    # when nothing draws in it, and its default initial font is Helvetica --
    # an unembedded base-14 face that landed in the resources of all 66 pages.
    # Starting from the embedded body face keeps every font in the file
    # embedded, which is what print shops check for.
    doc = BookDoc(str(pdf_path), pagesize=A5, leftMargin=MARGIN,
                  rightMargin=MARGIN, topMargin=22 * mm, bottomMargin=18 * mm,
                  title=f'{TITLE} — {SUBTITLE}', author='Converter',
                  subject='Hinglish translation of Vol. 1: Clown',
                  initialFontName='Body', initialFontSize=10,
                  initialLeading=15)
    frame = Frame(MARGIN, 18 * mm, PAGE_W - 2 * MARGIN, PAGE_H - 40 * mm,
                  id='main')
    doc.addPageTemplates([PageTemplate(id='page', frames=[frame],
                                       onPage=deco)])

    def plate(path, width, height, caption='', own_page=True):
        """An original artwork page, kept at the source PDF's position."""
        w, h = width, height
        story.append(Spacer(1, 8 * mm))
        story.append(Image(str(path), width=w, height=h))
        if caption:
            story.append(Spacer(1, 2 * mm))
            # section marks are signposts, so they wear the display face
            story.append(Paragraph(_esc(caption),
                                   _section_style(caption, want=15)))
        if own_page:
            story.append(PageBreak())

    story = []

    # ---- front matter, exactly as in the source PDF: cover, full cover,
    #      copyright, synopsis (source p1, p3, p4, p5)
    if not batch:
        for path, caption, (w, h), own in [p for p in _plates()][:4]:
            plate(path, w, h, caption, own)

    story += [_Block(58 * mm),          # optical centre, not a top-aligned block
             Paragraph(_esc(TITLE_TEXT), _title_style()),
             Spacer(1, 5 * mm),
             Paragraph(_esc('Vol. 1: Clown — Hinglish anuvaad'), _sub_style()),
             Spacer(1, 3.5 * mm),
             Paragraph(_esc('Hindi-first · Roman script · Converter'),
                       S['tagline']),
             Spacer(1, 5 * mm),
             Paragraph(_esc(batch[0]) if batch else
                       f'{len(chapters)} adhyaay anuvaad ho chuke hain',
                       S['label']),
             PageBreak(),
             Paragraph('Contents', S['contents'])]

    for kind, text in blocks:
        if kind == 'chapter':
            page_no = (toc_pages or {}).get(text)
            dots = '.' * max(2, 44 - len(text))
            tail = f'<font color="#8a8272">{page_no}</font>' if page_no else ''
            story.append(Paragraph(
                f'{html.escape(text)} <font color="#c9c0ae">{dots}</font> '
                f'{tail}', S['toc']))
    # no PageBreak here: every chapter opens with its own, and stacking the two
    # left one blank page between the contents and Chapter 1

    for kind, text in blocks:
        if kind == 'chapter':
            story.append(PageBreak())   # every chapter opens on a fresh page
            # display face: plain text only, never inline() markup
            story.append(Paragraph(_esc(text), _chapter_style(text)))
        elif kind == 'footnote':
            story.append(Paragraph(inline(text), S['footnote']))
        else:
            story.append(Paragraph(inline(text), S['body']))
    story.append(PageBreak())

    # ---- back matter, exactly as in the source PDF (p2043-2061):
    #      end of volume, pathways guide, image gallery, character cards,
    #      the two map spreads, then the closing plates
    if not batch:
        for path, caption, (w, h), own in _plates()[4:]:
            plate(path, w, h, caption or '', own if own else False)
            if not own:
                story.append(Spacer(1, 3 * mm))

    story.append(EndMark())

    doc.build(story)
    return {t: p for t, p in doc.chapter_pages}


def main():
    # --batch N-M: typeset only those chapters into batches/batchNN.pdf
    batch = None
    only = None
    for arg in sys.argv[1:]:
        if arg.startswith('--batch='):
            nums = re.fullmatch(r'(\d+)-(\d+)', arg.split('=', 1)[1])
            if not nums:
                raise SystemExit('--batch=<first>-<last>, e.g. --batch=6-10')
            lo, hi = int(nums.group(1)), int(nums.group(2))
            only = set(range(lo, hi + 1))
            batch = (f'Batch {lo}-{hi} · adhyaay {lo} se {hi} tak', None)
    chapters = chapter_files(only)
    if not chapters:
        raise SystemExit('koi translated chapter nahi mila')
    if '--check' in sys.argv:
        for path in chapters:
            print(path.name)
        return
    OUT_DIR.mkdir(exist_ok=True)
    if batch:
        lo, hi = min(only), max(only)
        # batches are five chapters each (1-5, 6-10, ...), so the file name
        # follows the batch number, not the first chapter
        if lo % 5 != 1 or hi != lo + 4:
            raise SystemExit('ek batch paanch adhyaay ka hota hai: 1-5, 6-10…')
        out = ROOT / 'batches' / f'batch{lo // 5 + 1:02d}.pdf'
    else:
        out = OUT_DIR / OUT_NAME
    found = build(out, chapters, batch=batch)
    build(out, chapters, toc_pages=found, batch=batch)   # 2nd pass: page nos.
    from pypdf import PdfReader
    total = len(PdfReader(out).pages)
    print(f'{out}')
    print(f'{len(chapters)} adhyaay · {total} pages')
    for name, page in found.items():
        print(f'  {name} … p.{page}')


if __name__ == '__main__':
    main()
