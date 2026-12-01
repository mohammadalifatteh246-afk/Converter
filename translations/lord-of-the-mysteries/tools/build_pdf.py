#!/usr/bin/env python3
"""Typeset a translated batch as a print-ready PDF book.

Mirrors the source edition's presentation: crimson display headings, justified
body text, whole-paragraph italics, footnote in place, running heads, and a
contents page.

Usage:
    python3 build_pdf.py <book.md> <out.pdf> "<book title>" "<batch label>"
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
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, PageBreak,
                                PageTemplate, Paragraph, Spacer)

FONT_DIR = Path(__file__).resolve().parent / 'fonts'
CRIMSON = colors.HexColor('#8c1f28')
INK = colors.HexColor('#1b1a17')
MUTED = colors.HexColor('#8a8272')

pdfmetrics.registerFont(TTFont('Body', FONT_DIR / 'Vera.ttf'))
pdfmetrics.registerFont(TTFont('Body-Bold', FONT_DIR / 'VeraBd.ttf'))
pdfmetrics.registerFont(TTFont('Body-Italic', FONT_DIR / 'VeraIt.ttf'))
pdfmetrics.registerFont(TTFont('Body-BoldItalic', FONT_DIR / 'VeraBI.ttf'))
pdfmetrics.registerFontFamily('Body', normal='Body', bold='Body-Bold',
                              italic='Body-Italic',
                              boldItalic='Body-BoldItalic')

PAGE_W, PAGE_H = A5
MARGIN = 16 * mm

STYLES = {
    'scratch': ParagraphStyle(
        'scratch', fontName='Body', fontSize=9, leading=12),
    'body': ParagraphStyle(
        'body', fontName='Body', fontSize=9.6, leading=15, textColor=INK,
        alignment=TA_JUSTIFY, spaceAfter=5.5, firstLineIndent=0),
    'beat': ParagraphStyle(
        'beat', fontName='Body', fontSize=9.6, leading=15, textColor=INK,
        alignment=TA_JUSTIFY, spaceAfter=5.5),
    'chapter': ParagraphStyle(
        'chapter', fontName='Body-Bold', fontSize=14.5, leading=20,
        textColor=CRIMSON, alignment=TA_CENTER, spaceBefore=6,
        spaceAfter=16),
    'footnote': ParagraphStyle(
        'footnote', fontName='Body', fontSize=7.6, leading=11,
        textColor=colors.HexColor('#4a453c'), alignment=TA_JUSTIFY,
        spaceBefore=12, spaceAfter=6, leftIndent=2),
    'title': ParagraphStyle(
        'title', fontName='Body-Bold', fontSize=19, leading=25,
        textColor=CRIMSON, alignment=TA_CENTER),
    'subtitle': ParagraphStyle(
        'subtitle', fontName='Body-Italic', fontSize=10.5, leading=15,
        textColor=colors.HexColor('#4a453c'), alignment=TA_CENTER),
    'label': ParagraphStyle(
        'label', fontName='Body', fontSize=7.5, leading=11, textColor=MUTED,
        alignment=TA_CENTER),
    'toc': ParagraphStyle(
        'toc', fontName='Body', fontSize=9.6, leading=16, textColor=INK),
}


def md_blocks(md):
    """Split the rendered markdown back into typed, aligned blocks."""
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
    """Convert the markdown-ish inline markup to reportlab tags.

    Escape first, then re-admit only the tags we mean to emit -- so the
    literal F**k in the prose stays literal instead of opening emphasis.
    """
    text = html.escape(text, quote=False)
    text = text.replace('&lt;em&gt;', '<i>').replace('&lt;/em&gt;', '</i>')
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text, flags=re.S)
    text = re.sub(r'&lt;/?br\s*/?&gt;', '<br/>', text)
    return text


class BookDoc(BaseDocTemplate):
    """Collects the page each chapter heading lands on."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.chapter_pages = {}

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and \
                flowable.style.name == 'chapter':
            self.chapter_pages.setdefault(flowable.getPlainText(),
                                          self.page)


class EndMark(Flowable):
    """A small centred rule marking the end of a batch."""

    def wrap(self, aw, ah):
        self.width = aw
        self.height = 26
        return aw, 26

    def draw(self):
        self.canv.setStrokeColor(colors.HexColor('#d8cfbc'))
        self.canv.setLineWidth(0.6)
        self.canv.line(self.width / 2 - 18, 16, self.width / 2 + 18, 16)
        self.canv.setFont('Body', 7.2)
        self.canv.setFillColor(MUTED)
        self.canv.drawCentredString(self.width / 2, 4,
                                    'BATCH 1 SAMAAPT · agla batch Chapter 6 se')


def build(md_path, pdf_path, title, label, toc_pages=None):
    md = open(md_path, encoding='utf-8').read()
    blocks = md_blocks(md)
    chapters = [t for k, t in blocks if k == 'chapter']

    def deco(canvas, doc):
        canvas.saveState()
        canvas.setFont('Body', 7.2)
        canvas.setFillColor(MUTED)
        if doc.page > 1:
            canvas.drawCentredString(PAGE_W / 2, PAGE_H - 12 * mm,
                                     title.split('—')[0].strip())
            canvas.drawRightString(PAGE_W - MARGIN, 11 * mm,
                                   str(doc.page))
        canvas.setStrokeColor(colors.HexColor('#d8cfbc'))
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN, PAGE_H - 15 * mm, PAGE_W - MARGIN,
                    PAGE_H - 15 * mm)
        canvas.restoreState()

    doc = BookDoc(
        str(pdf_path), pagesize=A5, leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=22 * mm, bottomMargin=18 * mm,
        title=title, author='Loen Kingdom Press',
        subject=f'{title} — Hinglish translation ({label})')
    frame = Frame(MARGIN, 18 * mm, PAGE_W - 2 * MARGIN,
                  PAGE_H - 40 * mm, id='main')
    doc.addPageTemplates([PageTemplate(id='page', frames=[frame],
                                       onPage=deco)])

    story = []
    # title page
    story.append(Spacer(1, 40 * mm))
    story.append(Paragraph(html.escape(title).replace(' — ', ' —<br/>'),
                           STYLES['title']))
    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph('Hinglish anuvaad — Option A (Hindi-first)',
                           STYLES['subtitle']))
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph(html.escape(label), STYLES['label']))
    story.append(PageBreak())

    # contents
    story.append(Paragraph('Contents', STYLES['chapter']))
    for ch in chapters:
        page_no = (toc_pages or {}).get(ch)
        right = f'<font color="#8a8272">{page_no}</font>' if page_no else ''
        dots = '.' * max(3, 46 - len(ch))
        story.append(Paragraph(
            f'{html.escape(ch)} <font color="#c9c0ae">{dots}</font> {right}',
            STYLES['toc']))
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph(
        'Yeh PDF batch-wise banti hai. Har batch chapter boundary par '
        'khatam hoti hai, taaki koi adhyaay beech se na toote.', STYLES['label']))
    story.append(PageBreak())

    first_chapter = True
    for kind, text in blocks:
        if kind == 'chapter':
            if not first_chapter:
                story.append(PageBreak())
            first_chapter = False
            story.append(Paragraph(inline(text), STYLES['chapter']))
        elif kind == 'footnote':
            story.append(Paragraph(inline(text), STYLES['footnote']))
        else:
            story.append(Paragraph(inline(text), STYLES['body']))
    story.append(EndMark())

    doc.build(story)
    return doc.chapter_pages


if __name__ == '__main__':
    md_path, pdf_path, title, label = sys.argv[1:5]
    found = build(md_path, pdf_path, title, label)
    # second pass, now that the contents page can carry real page numbers
    build(md_path, pdf_path, title, label, toc_pages=found)
    print(f'wrote {pdf_path} · contents pages: {sorted(found.values())}')
