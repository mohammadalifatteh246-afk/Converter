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
book/Lord-of-the-Mysteries-Vol-1-Hinglish.pdf   # ✅ THE BOOK (badhti hui)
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
  build_book_pdf.py       # ✅ saare chapters → EK badi book PDF (yahi use karo)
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

---

`batches/batch01.pdf` — pehle batch ki alag copy (reference ke liye):

- title page, phir Contents (chapter + page number)
- har chapter **naye page** se shuru
- running head + page numbers
- body justified, italic paragraphs italics me
- footnote apni jagah, halke rang me
- aakhir me batch-end marker: *BATCH 1 SAMAAPT · agla batch Chapter 6 se*

Fonts repo me bundled hain (`tools/fonts/`), is liye kisi bhi machine par same PDF banegi.
