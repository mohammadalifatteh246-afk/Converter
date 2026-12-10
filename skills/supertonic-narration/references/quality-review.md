# Supertonic narration quality review

## Automated checks

- Canonical payload hash and length match the approved source receipt.
- Every pilot source excerpt is extracted from the canonical scene and hashed unchanged.
- Candidate spoken text is stored separately with its own hash and unapproved status.
- Every WAV/MP3 decodes and has positive duration.
- Raw sample peaks are checked and final sample peaks retain headroom.
- Delivered MP3 integrated loudness is `-14.0 LUFS ±1.0`.
- Delivered MP3 true peak is `<= -1.0 dBTP`.
- No unexpected long silence, clipped consonants, dropped lines, duplicated paragraphs, or abrupt joins are accepted without review.

## Listening checks

Audition at least:

- one pain/panic scene,
- one supernatural reveal,
- one quiet ritual/whisper-like scene,
- one warmer domestic scene before full production,
- one faster investigative scene before full production,
- every difficult proper name and mantra in a full phrase.

Ask specifically about Hindi naturalness, Indian pronunciation, emotional range, pacing, name clarity, mantra clarity, and scene joins. Regenerate failed scenes; do not hide a flat or robotic take behind mastering.

## Honest limitations

Supertonic does not provide word-boundary timestamps in this pipeline. Text coverage is proven by the source/scene ledger and hashes, not fabricated alignment. ASR may be used as a spot-check only. Automated metrics do not approve pronunciation, naturalness, or emotion.
