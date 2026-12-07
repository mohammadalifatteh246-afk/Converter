# Rye-Regular.ttf — typography design

Date: 2026-12-01 (updated same day, after the user's decisions)
Status: **implemented and verified** in the PDF and in the Google Doc.
Scope: `translations/lord-of-the-mysteries/` — `tools/build_book_pdf.py`,
`tools/docs_type_plan.py`, `tools/verify_book_pdf.py`.

## What this is

Where and how `assets/fonts/Rye-Regular.ttf` enters the Hinglish book: the
ReportLab A5 PDF and the Google Doc. Both editions use one shared sizing table
so they cannot drift apart.

## What the font actually is (measured, not guessed)

| Property | Value |
|---|---|
| Family / style | Rye Regular 1.001, one weight only |
| Designer / licence | Nicole Fally, Sorkin Type Co. — **SIL OFL 1.1**, `fsType 0` (no embedding restriction) |
| Design | Victorian/frontier slab **inline** display face: hatched white inner line on a heavy black slab. Caps-only feel |
| Metrics | upem 2048, cap 1550u, x-height ~1160, descenders to −540u; ascender 2020 / descender −540 / lineGap 0 |
| Glyphs | 258 codepoints: printable ASCII (95), Latin-1 (96), Latin Ext-A (23), punctuation incl. `— – “ ” ‘ ’ … · ° ×` |
| Missing | No Devanagari, no bold, no italic |
| Width | Very wide: 11.2em for "Lord of the Mysteries", 16.8em for "Vol. 1: Clown — Hinglish anuvaad", 14.1em for "To Be Continued — Faceless" |

Corpus check: `docs-payload.json` + all five `ch*.md` = **65,420 characters,
zero missing glyphs**. Rye is safe for every Latin/Hinglish string in the book;
it is unsafe only for Devanagari and for anything needing bold/italic.

## Decisions taken (user, 2026-12-01)

- Scope: **title + chapter headings + back-matter marks** (full decorative).
- Body face: **EB Garamond stays**; Rye as a body face was rejected.
- Targets: **PDF and Google Doc both**.

## The rule that keeps it readable

Rye is a display face: its inline hatching needs a plain serif beside it, and it
turns to noise below about 8pt. So Rye marks the *top of each hierarchy level*
and EB Garamond sets everything read in sentences:

| Slot | Face | PDF | Doc |
|---|---|---|---|
| Title "Lord of the Mysteries" | Rye | 14.5pt | 29px (14.5pt) |
| Subtitle "Vol. 1: Clown — Hinglish anuvaad" | Rye | 11.5pt | 23px (11.5pt) |
| "Contents" | Rye | 10.5pt | 21px |
| Chapter headings | Rye | 10.5pt | 21px (Heading 1 size) |
| Back-matter marks (End of Volume, Pathways Guide, pathways, gallery, character cards, maps, To Be Continued) | Rye | 10.5–13.5pt, auto-shrunk | 15–27px, fixed per string |
| Closing mark on the last page | Rye + rules | 13pt | — |
| Everything read in sentences (body, footnotes, copyright line, folio) | EB Garamond | 8.2–10pt | 8.6–10pt |

The Doc's text box is 800px for a 420pt A5 page, i.e. **pt = px / 2**; that single
conversion is why the two editions match. `TITLE_PT`/`CHAPTER_PT` in
`build_book_pdf.py` are the PDF side of the same table.

## Why no letter-spacing on Rye

Rye is already wide and tightly fitted; tracking it opens the white inline
strokes into gaps. ReportLab 5.1.3 also has no `letterSpacing` on
`ParagraphStyle` (only canvas `setCharSpace`), so the styles simply do not set it.

## Rye never receives markup

ReportLab applies `fontName` to markup text, and Rye has no bold — a `**bold**`
or `<b>` inside a Rye style would fake-bold a hatched display face, which is the
one thing it cannot survive. Display strings go through `_esc()` and are built by
`_display_style()`, which measures the string and shrinks it to fit one line
(`display_pt`, floor 13pt→ now 10.5pt effective for the longest captions).
TOC entries stay in EB Garamond because they carry dotted leaders and colour
markup.

## Google Doc: Rye by name, no upload needed

Rye **is a Google Fonts family**, so Google Docs resolves
`weightedFontFamily: "Rye"` server-side against the real cut — nothing is
substituted and no font upload is required. (An earlier note in this document
claimed an upload would be needed; that was wrong and is corrected here.)

Indices are never guessed. Inline images shift the document's index space away
from the build plan, so every Rye range is taken from `find_text` against the
live Doc, in batches, and never from a computed offset. `tools/docs_type_plan.py`
is the reproducible record of *which strings* get which size.

## Verification contract (all green)

`tools/verify_book_pdf.py` gates the PDF build:

1. Every font in the file is **embedded**; no base-14 fallback. ReportLab opens
   each page with `BT /F1 … Tf`, and its default initial font is Helvetica, which
   put an unembedded face on all 66 pages until the doc template was given
   `initialFontName='Body'`.
2. Rye subset carries a `/ToUnicode` map (text stays searchable).
3. Every display string is checked against Rye's cmap — no notdef boxes.
4. Every display string is measured against the **usable** frame width
   (420 − 2×16mm − 2×6pt padding = 317pt) and must not wrap.
5. pdfium text rects stay inside the margins on every page; no blank pages.

Current result: `66 pages · 3 fonts, all embedded (/EBGaramond-Regular,
/EBGaramond-Italic, /Rye-Regular) · OK`.

## What stays untouched

- EB Garamond as the body face, in both editions.
- Plate artwork and the source's page order.
- Running heads and folios (EB Garamond; Rye is illegible at 7pt inline).
