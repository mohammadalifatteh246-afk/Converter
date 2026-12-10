# Kokoro narration quality review — rejected pilot history

> The user rejected all six Kokoro clips. Retain this checklist as failure evidence only; use the Supertonic quality-review reference for the active candidate.

## Automated checks

- Every canonical block ID appears exactly once and in source order.
- Scene text hash and spoken-text hash are recorded.
- Every WAV/MP3 decodes successfully and has positive duration.
- Raw render peak is checked; final sample peak retains headroom.
- Integrated loudness is -14.0 LUFS ±1.0.
- True peak is ≤ -1.0 dBTP on WAV and on the encoded MP3.
- No unexpected long silence, clipped consonants, dropped lines, duplicated paragraphs, or abrupt joins are accepted without review.

## Listening checks

Audition at least:

- one pain/panic scene,
- one supernatural reveal,
- one quiet ritual/whisper-like scene,
- one warmer domestic scene,
- one faster investigative scene,
- every difficult proper name and mantra in a full phrase.

Ask specifically about naturalness, emotional range, pacing, pronunciation, and scene joins. Regenerate failed scenes; do not hide a flat or robotic take behind mastering.

## Honest limitations

The selected Kokoro graph has no word-boundary timestamps. Text coverage is proven by the source/scene ledger and hashes, not by fabricated alignment data. ASR may be used as a spot-check only.
