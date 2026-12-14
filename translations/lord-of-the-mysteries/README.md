# Lord of the Mysteries — Vol. 1: Clown → Hinglish

Source ko English se Hinglish (Hindi-first, Roman script) me translate kiya ja raha hai.
**Format, layout, posters, covers, headings aur footnotes bilkul source jaise** — sirf bhasha badalti hai.

## ⚠️ Naya chapter likhne se pehle — page rule (PDF + Doc dono)

**User rule (standing):** naya chapter kabhi pichhle chapter ke aakhri page par shuru
nahi hota. **Pehle check karo ki last translated chapter kis page par khatam hota hai,
phir agla chapter usse *agle* page se shuru karo.** Yeh PDF aur Google Doc dono par lagu
hota hai.

Iski do jagah enforcement hai:

| Edition | Chapter naye page se kaise shuru hota hai |
|---|---|
| **PDF** | `tools/build_book_pdf.py` har chapter heading se pehle `PageBreak()` daalta hai (line: `story.append(PageBreak())  # every chapter opens on a fresh page`) |
| **Doc** | har chapter heading `HEADING_1` + `pageBreakBefore: true` — `tools/docs_build.py` aur `tools/docs_plan.py` me wahi flag |

**Naya chapter (Ch 26 = source p271) jodte waqt steps:**

1. `batches/chapters/ch26.md` banao (shape: `verify_chapter.py`).
2. PDF: `build_book_pdf.py` dobara chalao — PageBreak khud lagega; `verify_book_pdf.py` chalao.
3. Doc: `find_text` se **`End of Volume`** (ya last paragraph) ka current index lo, aur
   `get_document_end_index` se end confirm karo. Naya chapter ka text **us aakhri
   paragraph ke baad hi** insert karo, aur uske heading par `pageBreakBefore: true`
   + `HEADING_1` + alignment CENTER lagao (baaki chapters ki tarah, Rye 13pt crimson).
4. Insert ke baad `find_text` se nayi chapter heading ka index check karo — wo
   previous chapter ke text ke baad, naye page se shuru hona chahiye (Doc me
   `pageBreakBefore` hi "naya page" deta hai, koi blank page insert nahi karte).

**Guard:** `tools/verify_book_pdf.py` ye check karta hai ki koi chapter khali page par
ya doosre chapter ke text ke saath overlap me na shuru ho (chapter → page map neeche
`build_book_pdf.py` ke output se milta hai).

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
| 2 | 68–117 (50 pages) | 6–10 (Beyonder → The Norm) | ✅ done, Doc me live |
| 3 | 123–170 (48 pages) | 11–15 (Real Culinary Skills → The Invitation) | ✅ done, Doc me live |
| 4 | 171–225 (55 pages) | 16–20 (Rat-Baiting With Dogs → The Forgetful Dunn) | ✅ done, Doc me live |
| 5 | 226–270 (45 pages) | 21–25 (An Old Friend In A Different World → Cathedral) | ✅ done, Doc me live |
| 6 | 271–318 (48 pages) | 26–30 (Practice → Brand New Beginning) | ✅ done, Doc me live |

Page 1–15 = blank + Table of Contents (headers, front/full cover, synopsis).
Har batch chapter boundary par khatam hota hai, taaki koi chapter beech se na toote.

## Files

```
book/Lord-of-the-Mysteries-Vol-1-Hinglish.pdf   # ✅ print edition (A5 PDF)
book/docs-payload.json         # ✅ Doc transfer payload (text + ranges)
book/docs-applied.json         # ✅ Doc me jo actually lagaya gaya (batches 1-5 + layout pass; 38 plates)
book/expected.txt              # ✅ Doc ka canonical text (Ch25 tak; tab end 318,873 incl. 17 plates) — Ch26–30 ka payload `docs-batch6-body.txt` (61,133 chars)
book/docs-plan.json            # ✅ per-chapter spans + style plan
batches/
  batch01.pdf             # ✅ batch 1 ki A5 copy (50 pages)
  batch02.pdf             # ✅ batch 2 ki A5 copy (46 pages)
  batch01.md              # poora batch, reading order me
  batch01.html            # book-jaisa reading copy (browser me kholein)
  batch01-meta.json       # pages, chapters, block counts, verification
  batch02-meta.json       # Ch 6–10 ka wahi record
  batch03.pdf             # ✅ batch 3 ki A5 copy (45 pages)
  batch03.md / .html      # Ch 11–15 reading copy
  batch03-meta.json       # Ch 11–15 ka wahi record
  batch04.pdf / .md / .html   # Ch 16–20 ka wahi record
  batch05.pdf (43 pp) / .md / .html   # Ch 21–25 ka wahi record
  batch06.pdf / .md / .html   # Ch 26–30 ka wahi record (batch06-meta.json)
  batch01-source.json     # extract kiya hua English source (audit ke liye)
  chapters/
    ch01.md … ch15.md     # rendered Hinglish (deliverable)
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
  doc_anchors.py          # ✅ find_text-verified live Doc indices (drift ka antidote)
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

Abhi: **30 adhyaay · 243 pages** · PDF bookmarks (Ch 1–30) · A5 · 6.7 MB.

Ch 26–30 (Practice → Brand New Beginning) add hue: Contents me 5 naye rows, body me
Ch 26 p190, Ch 27 p198, Ch 28 p205, Ch 29 p211, Ch 30 p218; back matter p224 se.
`verify_book_pdf.py` OK (243 pages, koi fallback/overflow/blank page nahi).

Ch 21–25 pehle PDF me nahi aa rahe the (committed file 20-adhyaay/173-page build par
atki hui thi, jabki `--check` 25 files uthata hai). `build_book_pdf.py` dobara chalane
par PDF 206 pages ka ban gaya — Contents me Ch 21–25 ke rows, body me Ch 21 (p156) se
Ch 25 (p182) tak, back matter p189 se. `verify_book_pdf.py` OK.


## 📗 THE GOOGLE DOC BOOK (asli book — yahi badhti hai)

**Doc:** [Lord of the Mysteries — Vol. 1: Clown (Hinglish)](https://docs.google.com/document/d/1F2sxAiYvCJQCMSBN_rbaKkGHyXWdd7yFsDVC1SyFxfk/edit)

```
document_id : 1F2sxAiYvCJQCMSBN_rbaKkGHyXWdd7yFsDVC1SyFxfk
tab_id      : t.0
header_id   : kix.if1cf4o09jvv
end_index   : 380195
```

Abhi: **30 adhyaay** · live tab end **380,195** (Ch 1–25 + Ch 26–30 + back matter; 17 plates).
Body: `book/expected.txt` 318,853 chars (Ch 25 tak); Ch 26–30 ka span **318,729–379,862**
(`book/docs-batch6-body.txt`, 61,133 chars). Contents rows Ch 26–30: 794–953.
Ch 26 318,729 · Ch 27 332,107 · Ch 28 343,583 · Ch 29 354,353 · Ch 30 366,516 · End of Volume 379,863.
Digits ke bawajood ye `docs-state.json`, `docs-applied.json` aur `doc_anchors.py`
me record hain — live `find_text` hi ground truth hai.

### Jo fonts/formatting Doc me lagaya gaya hai

| Cheez | Setting |
|---|---|
| Page | A5 — 420 × 595 pt, margins 45 pt |
| Body (NORMAL_TEXT) | EB Garamond 400 · 10.5 pt · `#1b1a17` · JUSTIFIED |
| Chapter (HEADING_1) | EB Garamond 700 · 17 pt · crimson `#8c1f28` · CENTER · **page break before** |
| Title / Subtitle | Rye 14.5 pt bold crimson (title) / 11.5 pt (subtitle), dono CENTER |
| Contents + index | Rye 10.5 pt crimson, CENTER; Contents se page break |
| Chapter headings | Rye 10.5 pt crimson |
| Plate captions | Rye 7.5–14 pt, crimson (baday) ya muted `#4a4538` (chhote) |
| Italic runs | 188 spans, true italic (sirf italic field, baaki style chhua nahi) |
| Footnote | 8 pt, muted, non-italic |
| Running header | *Lord of the Mysteries · Hinglish* — 8 pt italic, CENTER |

### Index drift — jo galti dobara nahi karni

Doc live hai, is liye **koi bhi offline index (docs-build.json, docs-type-plan.json)
seedha apply nahi hota.** Front matter rewrite hua, aur har plate ek extra
character jodta hai, so drift **uniform nahi** hai: front matter par +0,
chapter titles par +3…+5, back matter par +4…+19.

- Har edit se pehle `find_text` se anchor lo (`tools/doc_anchors.py` ke numbers
  wahi verified values hain) aur `doc_text[start-1:end-1] == line` assert karo.
- `insert_text` se hi likho (`append_text` final newline se pehle daalta hai,
  is liye har chunk `"\n"` se shuru karna padta hai — plan me wahi kiya gaya).
- Style requests index shift nahi karte, is liye: **1)** type (48), **2)** paragraph
  (57: front index / chapter HEADING_1 / plates), **3)** italics + footnotes (135),
  **4)** images (21 — front cover + 20 plates; descending index me, plate ke baad wale indices shift hote hain).

### Naya chapter isi Doc me kaise jodein

```bash
python3 tools/build_docs_payload.py   # -> book/docs-payload.json
python3 tools/docs_build.py           # -> book/docs-build.json (plan, naye offsets)
python3 tools/docs_type_plan.py       # -> book/docs-type-plan.json (Rye requests)
```

1. `get_document_end_index` se end index lo, phir **last paragraph ka text**
   `find_text` se confirm karo — dono match karein tabhi aage badho.
2. Naya text `insert_text` se end par daalo (chunk chhote rakho, ~6000 chars),
   har chunk ke baad `get_document_end_index` se expected end verify karo.
3. Naye paragraphs par paragraph style (JUSTIFIED / HEADING_1) lagao, naye
   italics par `italic: true`, footnote par 8 pt muted.
4. Plates sabse aakhir me, **descending index** order me insert karo.

`batches/batch01.pdf` — pehle batch ki alag copy (reference ke liye):

- title page, phir Contents (chapter + page number)
- har chapter **naye page** se shuru
- running head + page numbers
- body justified, italic paragraphs italics me
- footnote apni jagah, halke rang me
- aakhir me batch-end marker: *BATCH 1 SAMAAPT · agla batch Chapter 6 se*

Fonts repo me bundled hain (`tools/fonts/`), is liye kisi bhi machine par same PDF banegi.
