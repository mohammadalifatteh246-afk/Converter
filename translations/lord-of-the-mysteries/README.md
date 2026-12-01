# Lord of the Mysteries — Vol. 1: Clown → Hinglish

Source ko English se Hinglish (Hindi-first, Roman script) me translate kiya ja raha hai.
**Format, layout, posters, covers, headings aur footnotes bilkul source jaise** — sirf bhasha badalti hai.

## Language decision (Option A — Hindi-first)

| Cheez | Rule |
|---|---|
| Rashtra | Hindi-first natural prose, Roman script |
| Naam | `Zhou Mingrui`, `Klein Moretti`, `Benson`, `Melissa` — as-is |
| Jagah | `Loen Kingdom`, `Tingen`, `Awwa County` — as-is |
| Devi-devta | `Evernight Goddess` → **Evernight Devi** |
| Mantra | Saare mantra **as-is** (translate nahi), quote marks me |
| Core terms | `transmigration`, `Beyonder`, `Nighthawk`, `Mr. Fool` — as-is |
| Notes | `F**k` censored hi, `Clink! Clang!`, `Pa!` — as-is |
| Khaana/currency | `rye bread`, `penny`, `soli`, `pound` — as-is |

Poori list: [`glossary.json`](./glossary.json)

## Batch plan

Source: `Clown - LotM Vol. 1-compressed.pdf` — **2,061 pages, 213 chapters**.

| Batch | Source pages | Chapters | Status |
|---|---|---|---|
| 1 | 16–67 (52 pages) | 1–5 (Crimson → Ritual) | ✅ done, verified |
| 2 | 68–117 (50 pages) | 6–10 (Beyonder → …) | next |

Page 1–15 = blank + Table of Contents (headers, front/full cover, synopsis).
Har batch chapter boundary par khatam hota hai, taaki koi chapter beech se na toote.

## Files

```
book/Lord-of-the-Mysteries-Vol-1-Hinglish.pdf   # ✅ print edition (A5 PDF)
book/docs-payload.json         # ✅ Doc transfer payload (text + ranges)
book/docs-plan.json            # ✅ per-chapter spans + style plan
batches/
  batch01.pdf             # ✅ PDF BOOK — yahi padhne ke liye (A5, 50 pages)
  batch01.md              # poora batch, reading order me
  batch01.html            # book-jaisa reading copy (browser me kholein)
  batch01-meta.json       # pages, chapters, block counts, verification
  batch01-source.json     # extract kiya hua English source (audit ke liye)
  chapters/
    ch01.md … ch05.md     # rendered Hinglish (deliverable)
    ch01-tr.json …        # block-aligned translations (editing ke liye)
    ch01-source.json …    # per-chapter English source (verification ke liye)
tools/
  pdf_extract.py          # structure-preserving PDF → JSON (headings, italics, footnotes)
  chapter_map.py          # chapter → page map
  build_chapter.py        # source JSON + translations → markdown (shape enforced)
  verify_chapter.py       # source vs translated: block count, italics, length drift
  render_book.py          # chapters → ek book file + chapter-wise verify
  render_html.py          # markdown → reading copy
  build_pdf.py            # ek batch → A5 PDF (single-batch book)
  build_book_pdf.py       # ✅ saare chapters → EK badi book PDF
  build_docs_payload.py   # ✅ chapters → Google Docs payload (text + italic/footnote ranges)
  docs_plan.py            # ✅ payload → per-chapter spans + style requests
  fonts/                  # Vera + DejaVu (bundled, taaki PDF har jagah bane)
chapter-map.json          # saare 213 chapters ke page numbers
```

## Verification (har chapter par)

`verify_chapter.py` yeh pakadta hai:

- block count parity (heading / paragraph / footnote)
- heading survive hui ya nahi
- italic paragraph flags match
- koi paragraph merge ya split nahi hua
- length-ratio drift (silent misalignment)

Batch 1 ka natija: **ch01–ch05 sab OK — shape preserved**.

## Dobara chalane ke liye

```bash
pip install pypdf
python3 tools/pdf_extract.py "../../Clown - LotM Vol. 1-compressed.pdf" 16 24 > chapters/ch01-source.json
python3 tools/build_chapter.py chapters/ch01-source.json chapters/ch01-tr.json chapters/ch01.md
python3 tools/verify_chapter.py chapters/ch01-source.json chapters/ch01.md
python3 tools/render_html.py batches/batch01.md batches/batch01.html "Title" "Batch 1"
/tmp/v/bin/python tools/build_pdf.py batches/batch01.md batches/batch01.pdf \
    "Lord of the Mysteries — Vol. 1: Clown" "Batch 1 · Chapters 1–5"
```

## 📖 THE BOOK PDF (ek hi file, badhti rahegi)

```
book/Lord-of-the-Mysteries-Vol-1-Hinglish.pdf
```

**Yahi padhne ke liye hai.** Ye ek hi PDF hai jisme saare translated chapters
apne aap jud jaate hain — naya chapter translate hote hi bas:

```bash
/tmp/v/bin/python tools/build_book_pdf.py
```

Aur ye PDF dobara ban jati hai, saare chapters ke saath, fresh contents aur
bookmarks ke saath. Koi manual jodna nahi.

Abhi: **5 adhyaay · 50 pages** · PDF bookmarks (Ch 1–5) · A5.


## 📗 THE GOOGLE DOC BOOK (asli book — yahi badhti hai)

**Doc:** [Lord of the Mysteries — Vol. 1: Clown (Hinglish)](https://docs.google.com/document/d/14mlNBH2jJYkkdtOXtCwHDdAM4PNPQLtLEmB3EftnJ_w/edit)

```
document_id : 14mlNBH2jJYkkdtOXtCwHDdAM4PNPQLtLEmB3EftnJ_w
tab_id      : t.0
header_id   : kix.if1cf4o09jvv
```

Abhi: **5 adhyaay · 433 paragraphs · 64,635 characters · 77 italics · 1 footnote.**

### Jo fonts/formatting Doc me lagaya gaya hai

| Cheez | Setting |
|---|---|
| Page | A5 — 420 × 595 pt, margins 45 pt |
| Body (NORMAL_TEXT) | EB Garamond 400 · 11 pt · JUSTIFIED · line spacing 145 · space-below 6 pt |
| Chapter (HEADING_1) | EB Garamond 700 · 17 pt · crimson `#8c1f28` · CENTER · **page break before** · keep-with-next |
| Title / Subtitle | 26 pt bold crimson / 12 pt italic muted, dono CENTER |
| Italic paragraphs | payload ke `italic_ranges` se, true italic |
| Footnote | 8 pt, muted colour, left-aligned |
| Running header | *Lord of the Mysteries · Hinglish* — 8 pt italic, CENTER |

### Naya chapter isi Doc me kaise jodein

Google Docs connector me `append_text` newline ko final paragraph se **pehle** daalta hai,
isliye har chunk `\n` se shuru hona chahiye — tab hi paragraphs alag rehte hain.

```bash
# 1. payload dobara banao (naya ch*.md add hone ke baad)
python3 tools/build_docs_payload.py        # -> book/docs-payload.json
python3 tools/docs_plan.py                 # -> book/docs-plan.json (ranges + plan)
```

2. Chat me Doc ka end index lo: `get_document_end_index`.
3. Har chunk `append_text` se bhejo — chunk hamesha `"\n" + text` ho.
4. Chunk ke baad `get_document_end_index` se end index check karo;
   payload ka expected offset (plan ke `chapter_spans`) se match hona chahiye.
5. Naye chapter ranges par HEADING_1 + pageBreakBefore + crimson bold lagao,
   naye `italic_ranges` par italic, aur agar footnote hai to 8 pt muted.

Naya text pehle se maujood text ko hilega nahi (append = end me jodna),
is liye purane ranges wahi rehte hain — sirf **naye** offset range par style maaro.

---

`batches/batch01.pdf` — pehle batch ki alag copy (reference ke liye):

- title page, phir Contents (chapter + page number)
- har chapter **naye page** se shuru
- running head + page numbers
- body justified, italic paragraphs italics me
- footnote apni jagah, halke rang me
- aakhir me batch-end marker: *BATCH 1 SAMAAPT · agla batch Chapter 6 se*

Fonts repo me bundled hain (`tools/fonts/`), is liye kisi bhi machine par same PDF banegi.
