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
CHAPTERS = ROOT / 'batches' / 'chapters'
FONT_DIR = Path(__file__).resolve().parent / 'fonts'
OUT_DIR = ROOT / 'book'
OUT_NAME = 'Lord-of-the-Mysteries-Vol-1-Hinglish.pdf'

TITLE = 'Lord of the Mysteries'
SUBTITLE = 'Vol. 1: Clown — Hinglish anuvaad'

CRIMSON = colors.HexColor('#8c1f28')
INK = colors.HexColor('#1b1a17')
MUTED = colors.HexColor('#8a8272')
RULE = colors.HexColor('#d8cfbc')

for name, file in (('Body', 'Vera.ttf'), ('Body-Bold', 'VeraBd.ttf'),
                   ('Body-Italic', 'VeraIt.ttf'),
                   ('Body-BoldItalic', 'VeraBI.ttf')):
    pdfmetrics.registerFont(TTFont(name, FONT_DIR / file))
pdfmetrics.registerFontFamily('Body', normal='Body', bold='Body-Bold',
                              italic='Body-Italic',
                              boldItalic='Body-BoldItalic')

PAGE_W, PAGE_H = A5
MARGIN = 16 * mm

S = {
    'title': ParagraphStyle('title', fontName='Body-Bold', fontSize=23,
                            leading=30, textColor=CRIMSON,
                            alignment=TA_CENTER),
    'sub': ParagraphStyle('sub', fontName='Body-Italic', fontSize=11.5,
                          leading=17, textColor=colors.HexColor('#4a453c'),
                          alignment=TA_CENTER),
    'label': ParagraphStyle('label', fontName='Body', fontSize=7.6,
                            leading=12, textColor=MUTED,
                            alignment=TA_CENTER),
    'chapter': ParagraphStyle('chapter', fontName='Body-Bold', fontSize=14.5,
                              leading=20, textColor=CRIMSON,
                              alignment=TA_CENTER, spaceBefore=4,
                              spaceAfter=15),
    'body': ParagraphStyle('body', fontName='Body', fontSize=9.6, leading=15,
                           textColor=INK, alignment=TA_JUSTIFY,
                           spaceAfter=5.5),
    'footnote': ParagraphStyle('footnote', fontName='Body', fontSize=7.6,
                               leading=11,
                               textColor=colors.HexColor('#4a453c'),
                               alignment=TA_JUSTIFY, spaceBefore=12,
                               spaceAfter=6, leftIndent=2),
    'toc': ParagraphStyle('toc', fontName='Body', fontSize=9.4, leading=15.5,
                          textColor=INK),
}


def chapter_files():
    """Translated chapters in numeric order (ch01, ch02, ...)."""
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
    def wrap(self, aw, ah):
        self.width = aw
        return aw, 30

    def draw(self):
        self.canv.setStrokeColor(RULE)
        self.canv.setLineWidth(0.6)
        self.canv.line(self.width / 2 - 20, 20, self.width / 2 + 20, 20)
        self.canv.setFont('Body', 7.2)
        self.canv.setFillColor(MUTED)
        self.canv.drawCentredString(
            self.width / 2, 7, 'ITNA HI ANUVAAD HUA HAI — aage ke adhyaay aate '
                               'rahenge')


def build(pdf_path, chapters, toc_pages=None):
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

    doc = BookDoc(str(pdf_path), pagesize=A5, leftMargin=MARGIN,
                  rightMargin=MARGIN, topMargin=22 * mm, bottomMargin=18 * mm,
                  title=f'{TITLE} — {SUBTITLE}', author='Converter',
                  subject='Hinglish translation of Vol. 1: Clown')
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
            story.append(Paragraph(html.escape(caption), S['label']))
        if own_page:
            story.append(PageBreak())

    story = []

    # ---- front matter, exactly as in the source PDF: cover, full cover,
    #      copyright, synopsis (source p1, p3, p4, p5)
    front = [p for p in _plates()][:4]
    for path, caption, (w, h), own in front:
        plate(path, w, h, caption, own)

    story += [Spacer(1, 42 * mm),
             Paragraph(html.escape(TITLE), S['title']),
             Spacer(1, 5 * mm),
             Paragraph(html.escape(SUBTITLE), S['sub']),
             Spacer(1, 4 * mm),
             Paragraph(f'{len(chapters)} adhyaay anuvaad ho chuke hain · '
                       'Hindi-first, Roman script', S['label']),
             PageBreak(),
             Paragraph('Contents', S['chapter'])]

    for kind, text in blocks:
        if kind == 'chapter':
            page_no = (toc_pages or {}).get(text)
            dots = '.' * max(2, 44 - len(text))
            tail = f'<font color="#8a8272">{page_no}</font>' if page_no else ''
            story.append(Paragraph(
                f'{html.escape(text)} <font color="#c9c0ae">{dots}</font> '
                f'{tail}', S['toc']))
    story.append(PageBreak())

    first = True
    for kind, text in blocks:
        if kind == 'chapter':
            story.append(PageBreak())   # every chapter opens on a fresh page
            story.append(Paragraph(inline(text), S['chapter']))
        elif kind == 'footnote':
            story.append(Paragraph(inline(text), S['footnote']))
        else:
            story.append(Paragraph(inline(text), S['body']))
    story.append(PageBreak())

    # ---- back matter, exactly as in the source PDF (p2043-2061):
    #      end of volume, pathways guide, image gallery, character cards,
    #      the two map spreads, then the closing plates
    for path, caption, (w, h), own in _plates()[4:]:
        plate(path, w, h, caption or '', own if own else False)
        if not own:
            story.append(Spacer(1, 3 * mm))

    story.append(EndMark())

    doc.build(story)
    return {t: p for t, p in doc.chapter_pages}


def main():
    chapters = chapter_files()
    if not chapters:
        raise SystemExit('koi translated chapter nahi mila')
    if '--check' in sys.argv:
        for path in chapters:
            print(path.name)
        return
    OUT_DIR.mkdir(exist_ok=True)
    out = OUT_DIR / OUT_NAME
    found = build(out, chapters)
    build(out, chapters, toc_pages=found)   # second pass: real page numbers
    from pypdf import PdfReader
    total = len(PdfReader(out).pages)
    print(f'{out}')
    print(f'{len(chapters)} adhyaay · {total} pages')
    for name, page in found.items():
        print(f'  {name} … p.{page}')


if __name__ == '__main__':
    main()
