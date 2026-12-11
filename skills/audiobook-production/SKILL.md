---
name: audiobook-production
description: Govern source-faithful Lord of the Mysteries Hinglish audiobook production from canonical payload through scene ledger, auditions, rendering, mastering, and final delivery. Use for provenance, pronunciation, coverage, regeneration, chapter assembly, and QA; never rewrite canonical prose or bypass pilot approval.
---

# Audiobook production

This repository-local workflow adapts the pinned MIT-licensed project in [NOTICE.md](NOTICE.md). The active local candidate is Supertonic 3 with native Devanagari Hindi audition text. The earlier Edge-TTS route is historical and blocked; all six Kokoro + IndicXlit pilot clips were explicitly rejected and must not be reused for production without a user reversal.

## Source and lineage

- Treat `translations/lord-of-the-mysteries/book/docs-payload.json` as the canonical narration text.
- Require text SHA-256 `2360dde71d31a7583bf65d18cefac979c64adcef36af4ef6cc7251d6df3e7364`, length `64633`, five chapters, 77 italic ranges, and one footnote range before rendering.
- Preserve paragraph order, canonical names, terms, quotations, and mantras. The verified Google Docs tab is a readable witness, not permission to paraphrase.
- Maintain a block ledger from source offsets through scene IDs, render attempts, mastered chapter files, and final QA.
- The corrupted original tab `t.0` is evidence only. Narration uses the separately verified clean tab.

## Adaptation and pronunciation

- Build coherent scenes only at paragraph or sentence boundaries. Every source block must appear exactly once in source order.
- Keep canonical text unchanged. Store each pronunciation override with `source_text`, `spoken_text`, `block_id`, and `reason`; never apply a global replacement silently.
- Preserve Hindi-first Roman-script canonical text and glossary spellings. Mantras remain verbatim in the canonical source; the English mantra is synthesized as a separate `en` segment. Any Devanagari candidate rendering remains unapproved until listening review.
- Direct every scene with `skills/tts-script-direction`: speaker tags, per-line emotion/pitch/pace, inner-thought treatment, and the zero-omission gate. Compile direction into real controls; never pass direction text to the model.
- Record chapter emotion arcs and prosody as production metadata. Supertonic supports text, voice style, language, speed, sampling steps, and documented `<laugh>`/`<breath>`/`<sigh>` tags. Do not claim direct emotion, pitch, volume, arbitrary SSML, or invented boundary metadata.

## Audition and render gates

1. Verify environment, payload hash, clean-tab verification, scene coverage, and pronunciation ledger.
2. Render the three-excerpt, five-voice Supertonic pilot and obtain explicit user approval of one voice, pronunciation, and emotional delivery. All six earlier Kokoro clips are rejected history.
3. Freeze the approved voice/prosody and revalidate source identity.
4. Render in source order, preserving failed takes and retrying only diagnosed failures.
5. Review early output and rolling samples while rendering; do not defer all listening to the end.

## Assembly and delivery

- Assemble from verified scene audio in native order. Preserve consonants, breaths, and natural decays.
- Add only reviewed silence at scene/chapter joins. Treat the Chapter 1 footnote as an endnote after the chapter body without changing source text.
- Produce chapter-wise and combined 48 kHz/24-bit mono WAV masters plus 192 kbps mono MP3 files.
- Master to `-14.0 LUFS ±1.0` and true peak `<= -1.0 dBTP`; remeasure the encoded MP3s.
- Require exact source coverage, decode checks, loudness/peak checks, seam review, and representative samples from every chapter and emotion profile.

Read [references/production-ledger.md](references/production-ledger.md) for required records and [supertonic-narration/references/quality-review.md](../supertonic-narration/references/quality-review.md) for active listening review.
