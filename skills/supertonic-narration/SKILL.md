---
name: supertonic-narration
description: Render candidate Hindi narration locally with pinned Supertonic 3 INT8 ONNX, canonical-source hashes, native Devanagari audition text, documented expression tags, atomic output, and explicit pilot approval gates.
---

# Supertonic Hindi Narration

Use this skill for the active Supertonic 3 candidate pipeline. The earlier Kokoro + IndicXlit pilot was rejected by the user and is historical only.

## Required gates

1. Verify canonical payload SHA-256 `2360dde71d31a7583bf65d18cefac979c64adcef36af4ef6cc7251d6df3e7364` and length `64633` before rendering.
2. Run `setup_supertonic.py`; require all pinned model, config, voice-style, and license hashes to match.
3. Keep canonical Roman source immutable. Store candidate Devanagari spoken text and its hash separately.
4. Treat every name, glossary term, quotation, and mantra rendering as unapproved until the user explicitly accepts it.
5. Render the three-excerpt, five-voice pilot and provide directly accessible audio comparison.
6. Obtain explicit approval of one voice, pronunciation, and emotional delivery before any full-chapter render.

## Rendering rules

- Use `TTS(model="supertonic-3", model_dir=..., auto_download=False)` and `synthesize(...)` only.
- Supported controls are text, voice style, language, speed, sampling steps, silence duration, and documented `<laugh>`, `<breath>`, `<sigh>` tags.
- Do not claim direct emotion, pitch, volume, arbitrary SSML, or word-boundary timestamp controls.
- Emotion comes from direction compiled into real controls: cast voice per speaker, engine speed, a post-synthesis semitone shift, level, and directed silence. See `skills/tts-script-direction`.
- Use `lang="hi"` for Devanagari Hindi and `lang="en"` for the verbatim English mantra segment.
- Write WAV and JSON records atomically; preserve source and spoken-text hashes.
- Scale raw samples when needed to retain sample-peak headroom.
- Master to 48 kHz/24-bit mono, encode 192 kbps mono MP3, and remeasure the encoded file.
- Require `-14.0 LUFS ±1.0` and true peak `<= -1.0 dBTP` on delivered MP3s.

## Pilot review

The current pack contains M1–M5, each reading the same canonical pain, reveal, and ritual/whisper excerpts. The combined file has spoken option labels and timing metadata. Automated QA never substitutes for listening.

See `references/local-engine.md` and `references/quality-review.md`.
