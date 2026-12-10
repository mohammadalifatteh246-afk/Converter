---
name: kokoro-narration
description: Render Hindi-first Hinglish narration locally with pinned Kokoro ONNX and IndicXlit assets, atomic scene output, honest capability metadata, and pilot approval gates.
---

# Kokoro Hinglish Narration — rejected pilot history

> **Do not use for production.** The user explicitly rejected all six Kokoro pilot clips and requested proper Hindi, Indian pronunciation, humanized delivery, and emotions. The active candidate is [Supertonic Hindi Narration](../supertonic-narration/SKILL.md). This file remains only as reproducible failure evidence.

The repository's verified Kokoro-82M v1.0 INT8 + AI4Bharat IndicXlit Hindi INT8 pipeline is documented below for historical comparison.

## Required gates

1. Verify the canonical source hash before rendering.
2. Run `setup_local_engine.py` and require every pinned model hash to match.
3. Convert Roman Hinglish to Devanagari with IndicXlit; apply only source-scoped pronunciation overrides.
4. Preserve explicitly listed English names, core terms, and mantras.
5. Render a short pilot with both approved male voices before full production.
6. Record user approval of voice, emotion, and pronunciation before bulk rendering.

## Rendering rules

- Use `Kokoro.create(text, voice=..., speed=..., lang="hi")` only.
- Do not inject SSML, emotion tags, pitch, volume, or fabricated word-boundary metadata.
- Keep canonical source text immutable; store spoken text and its hash separately.
- Write WAV and JSON records atomically.
- Retry a transient render failure once; never leave a partial final file.
- Scale raw samples when needed to preserve approximately 1.5 dB of sample-peak headroom.
- Master WAV to 48 kHz/24-bit mono and encode MP3 at 192 kbps mono.
- Measure the encoded MP3 after encoding; require -14.0 LUFS ±1.0 and true peak ≤ -1.0 dBTP.

## Pilot review

Provide three emotional excerpts in both `hm_omega` and `hm_psi`. Ask the user to select a voice and approve or reject the emotional range. Automated metrics do not replace listening.

See `references/local-engine.md` and `references/quality-review.md`.
