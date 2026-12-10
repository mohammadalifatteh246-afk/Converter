# Production ledger contract

Keep machine-readable evidence under `translations/lord-of-the-mysteries/audiobook/work/` and generated media under the ignored `output/` directory.

## Required records

| Record | Required identity and evidence |
| --- | --- |
| Source receipt | Payload path, text SHA-256, length, chapter/style counts, verification timestamp |
| Docs tab receipt | Document/tab IDs, insertion chunks, observed end indexes, canonical heading positions, corruption-pattern checks |
| Environment receipt | Python, active Supertonic/ONNX Runtime/FFmpeg versions, pinned model hashes, local voice availability, synthesis and resource measurements; rejected Kokoro evidence retained separately |
| Scene manifest | Stable scene ID, ordered source block IDs, source span, text hash, chapter, emotion profile, supported speed control, coherence exception if any |
| Pronunciation ledger | `source_text`, `spoken_text`, `block_id`, `reason`, review status; canonical source remains unchanged |
| Pilot manifest | Three canonical excerpts × five Supertonic voices, stable IDs, source/spoken hashes, output paths, render status; six rejected Kokoro IDs preserved as history |
| Render record | Scene/request identity, voice/speed/language, engine/model hashes, attempt, source/spoken/audio hashes, retry reason, status, explicit boundary-metadata limitation |
| QA record | Decode result, codec/rate/channels/duration, loudness, true peak, coverage result, reviewed intervals and findings |
| Final manifest | Chapter and combined WAV/MP3 paths, hashes, durations, source coverage, approval record, unresolved limitations |

## Identity rules

- A changed source hash invalidates dependent scene, render, and QA records.
- A changed voice, prosody, pronunciation override, segmentation, or engine version creates a new render identity.
- Reuse audio only when its complete generation request and waveform hash still match.
- Never edit a recorded hash to make stale audio appear current.
- Preserve failed takes separately; successful replacement does not erase the failure evidence.

## Coverage rules

- Concatenated canonical block text must equal the payload exactly.
- Scene block IDs must cover every narrated block exactly once and in monotonic order.
- Render and assembly records must reconcile every planned scene exactly once.
- Chapter footnote handling must be explicit and source-preserving.
- Final QA must report both mechanical coverage and the limits of sampled listening review.
