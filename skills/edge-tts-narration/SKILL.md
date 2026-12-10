---
name: edge-tts-narration
description: Render and verify online Microsoft Edge neural-voice narration for the Lord of the Mysteries Hinglish audiobook. Use for scene synthesis, Indian-voice auditions, supported prosody controls, word-boundary capture, and source-scoped retries; never use custom SSML or substitute another engine without approval.
---

# Edge-TTS narration

Follow the approved [audiobook design](../../docs/superpowers/specs/2026-12-09-lord-of-the-mysteries-hinglish-audiobook-design.md) and [implementation plan](../../docs/superpowers/plans/2026-12-09-lord-of-the-mysteries-hinglish-audiobook.md). This skill adapts the pinned upstream workflow listed in [NOTICE.md](NOTICE.md).

> **Historical/superseded:** Edge-TTS is not the active engine for this production. Its service was unreachable, and the user explicitly authorized a free/open-source local replacement. Use `skills/kokoro-narration/` for the selected pipeline; retain this skill only as an alternative if the user asks to switch back.

## Non-negotiable constraints

- Edge-TTS is an online service. A successful installation or cached voice list does not make synthesis offline-capable.
- Use only `text`, `voice`, `rate`, `pitch`, and `volume` as synthesis controls. Current Edge-TTS does not support custom SSML, emotion names, style tags, or authored pause tags.
- Express emotion through reviewed scene-level rate/pitch/volume, punctuation already present in the canonical text, coherent segmentation, and reviewed assembly silence. Never inject markup into source text.
- Primary audition voice: `en-IN-PrabhatNeural`. Comparison: `hi-IN-MadhurNeural`. Full production is blocked until the user approves the pilot voice and emotional delivery.
- Do not silently replace Edge-TTS with another local or hosted engine. Save a blocked environment report and ask for approval instead.

## Preflight

1. Verify the pinned `edge-tts` dependency imports and record its version.
2. Verify `ffmpeg` and `ffprobe` are executable and record their versions.
3. Refresh the live voice catalog and confirm both candidate voices exist.
4. Confirm service reachability with a short synthesis test. A voice-list response alone does not prove synthesis works.
5. Freeze the canonical payload hash, scene IDs, pronunciation overrides, and output paths before rendering.

## Supported interface

Python synthesis uses `edge_tts.Communicate`; stream audio chunks and boundary events. The CLI equivalents are documented in [references/edge-tts.md](references/edge-tts.md). Prefer the repository renderer so every request is recorded and validated.

For each scene, record:

- scene ID, source block IDs, source-text SHA-256, and pronunciation-ledger identity;
- voice, rate, pitch, volume, engine version, request timestamp, and attempt number;
- output path and audio SHA-256 after a complete decode;
- word/sentence boundary metadata, including text, offset, duration, and captured event type;
- retry reason and final status.

## Rendering and retries

- Render the pilot excerpts before any full chapter.
- Write to a temporary file, verify non-empty decodable audio, then atomically rename it into place.
- Retry a transient transport/service failure once with the unchanged scene request. Preserve failed attempts and logs separately.
- For a diagnosed content defect, preserve the failed take and regenerate only the affected scene after a reviewed correction. Do not loop seeds or settings blindly.
- Never concatenate a partially written file or claim success from filename existence.

## Verification gate

After synthesis, verify the file with `ffprobe`, decode it fully, and compare captured boundaries with the requested scene. Check missing or duplicated words, truncation, abnormal duration, clicks, clipping, and pronunciation risks. Automated checks establish integrity, not naturalness; the six-file pilot requires user listening approval.

Read [references/quality-review.md](references/quality-review.md) before accepting audio.
