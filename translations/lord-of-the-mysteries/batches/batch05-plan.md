# Batch 5 — Chapters 21–25 (An Old Friend → Cathedral)

Source: `Clown - LotM Vol. 1-compressed.pdf`, **pages 226–270** (45 pages).
Batch 4 ke `next_batch` ne yahi range di thi: `{batch: 5, source_pages: "226-275", starts_at: "Chapter 21"}`.
Range yahan 270 par band hai kyunki **Ch 25 p.260–270** hai aur **Ch 26 p.271** se shuru hota hai
(`chapter-map.json`) — batch chapter boundary par khatam hota hai, koi chapter beech se nahi tootta.

## 1. Scope (measured, not estimated)

`pdf_extract.py 226 270` chala kar ginaa gaya (`/tmp/b5_src.json`, 358 blocks):

| Ch | Title | Pages | Blocks | Paras | Full-italic paras | Footnotes | Source words |
|---|---|---|---|---|---|---|---|
| 21 | An Old Friend In A Different World | 226–234 | 69 | 68 | 11 | 0 | 1,935 |
| 22 | Starting Sequence | 235–241 | 53 | 52 | 6 | 0 | 1,754 |
| 23 | Side Arm | 242–250 | 73 | 72 | 15 | 0 | 2,035 |
| 24 | Penny-Pincher | 251–259 | 68 | 67 | 5 | 0 | 2,153 |
| 25 | Cathedral | 260–270 | 95 | 94 | 10 | 1 (p270) | 2,167 |
| **Σ** | | **226–270** | **358** | **353** | **47** | **1** | **10,044** |

Notes:
- Ch 24 ka source title me soft hyphen hai (`Penny\xadPincher`) → Doc/PDF me `Penny-Pincher` (normal hyphen), warna Windows/Linux par tofu aata hai.
- Ch 25 ka ek footnote p.270 par hai (`1. Adapted from Job 24:8, Old Testament.`) — body ke aakhir me numbered line ki tarah, batch 4 ke `[1]`/`[2]` jaisa hi.

## 2. Pipeline (wahi jo batch 1–4 me chala, koi naya tool nahi)

1. **Extract** — `python3 tools/pdf_extract.py <pdf> 226 270 > /tmp/b5_src.json` ✅ done
   (`pypdf` venv `/tmp/v3` me; system python par install nahi hota — PEP 668)
2. **Split per chapter** → `batches/chapters/ch21-source.json … ch25-source.json`
   (block boundary = `type == heading`; page provenance bani rehti hai)
3. **Translate** → `ch21-tr.json … ch25-tr.json`, **block-aligned list of strings**
   (bilkul source ke blocks ke barabar length; heading bhi ek string). Rules:
   - Hinglish Hindi-first, Roman script; naam/jagah/currency/mantra/`F**k` as-is (glossary.json)
   - `Evernight Goddess` → `Evernight Devi`, baaki core terms (`Beyonder`, `Nighthawk`, `Mr. Fool`, `Sealed Artifact`) as-is
   - poora-paragraph italics source se hi aate hain (`block.italic`), translation me dobara decide nahi hote
   - non-ASCII sirf `à é — “ ” ‘ ’` (audit script isi ko allow karta hai)
4. **Render** — `python3 tools/build_chapter.py ch21-source.json ch21-tr.json ch21.md`
   (block-count mismatch par script khud fail hoti hai — shape drift ka gate)
5. **Verify** — `python3 tools/verify_chapter.py <source.json> <tr.json>` → zero problems
6. **Batch artefacts** — `batches/batch05.md`, `batch05.html`, `batch05.pdf` (A5, `build_pdf.py`),
   `batch05-meta.json` (chapters/pages/blocks/italics/footnotes/totals/seams/next_batch)
7. **Book PDF** — `build_book_pdf.py` phir se (173 pp → ~200 pp), `verify_book_pdf.py` all-green
8. **Doc payload** — `book/docs-batch5.json`: `{len, paras, starts, headings, chapter_titles, footnotes, ital, payload_file}`
   exactly `docs-batch4.json` ke schema me, offsets payload ke shuru se relative; payload text
   `book/docs-batch5-body.txt`
9. **Doc insert (drift-free)** — live `get_document_end_index` se base lo, 3,800-char chunks me
   `insert_text` (ek call = ek insert, koi pre-computed index ek se zyada call me nahi)
10. **Styling (live anchors se)** — 5 chapter titles → `HEADING_1` + `pageBreakBefore` + Rye 17 pt
    crimson `#8c1f28` bold; 47 italic runs; footnote line 8 pt muted; body span `NORMAL_TEXT/JUSTIFIED`
11. **Contents** — `Chapter 21 … Chapter 25` lines, Ch 20 line ke baad (live `find_text` se index),
    sibling items jaisa 10.5 pt Rye crimson centred `NORMAL_TEXT`, `pageBreakBefore false`
12. **Bookkeeping** — `docs-state.json`, `docs-batch5.json`, `docs-applied.json`, `book/expected.txt`,
    `tools/doc_anchors.py`, README batch table; phir commit + push (`arena/958b9fd1-converter`)

## 3. Doc-side numbers (as of this plan)

- Deliverable: `1F2sxAiYvCJQCMSBN_rbaKkGHyXWdd7yFsDVC1SyFxfk`, tab `t.0`.
- **Live end index = 259,440** (body Ch 20 khatam; back matter is waqt **hataa hua** hai —
  plates/captions ka rebuild pending hai).
- Isi liye **order ye hai**: pehle Ch 21–25 ka body `259,440` par insert karo (canonical order
  bacha rahega: body → back matter), phir back matter rebuild, phir Contents lines.
  Back matter pehle banaya to chapters uske *baad* chale jayenge — galat.
- Chunk math: 353 paras, ~58–62k chars expected → ~16 chunks @ ≤3,800 chars.
  Har chunk ke baad `get_document_end_index` == pehle ka end + chunk length (exact gate).
- Contents insert index 600 ke baad sab kuch shift karta hai (+5 lines ≈ 165 chars);
  is liye Contents **styling ke baad** dalna hai ya indices uske baad dobara measure karne hain.

## 4. Verification gates (koi bhi fail = rukna)

| Gate | Kaise |
|---|---|
| Block alignment | `build_chapter.py` count mismatch par exit |
| Translation quality | `verify_chapter.py` zero problems, har chapter |
| Italics/footnotes | `verify_chapter.py` IDENTICAL_OK + manual spot check |
| Non-ASCII | audit script: sirf `àé—“”‘’` |
| Chunk landing | `get_document_end_index` = predicted end, har chunk |
| Chapter order | `find_text "Chapter 2N"` → exactly 1 body match, sahi order (Contents line chhod kar) |
| No duplication | chunk bhejne se pehle expected vs measured length diff |
| Styling | `get_document` se 5 headings ka `namedStyleType/alignment/pageBreakBefore` |

## 5. Status

- [x] Source range confirm (226–270), titles, counts
- [x] `pdf_extract.py` run (358 blocks)
- [ ] ch21–ch25 source split + translation + render + verify
- [ ] batch05 artefacts + book PDF
- [ ] Doc insert + styling + Contents
- [ ] bookkeeping + commit/push
