# Edge narration quality review

Adapted for this project from the pinned audiobook-production workflow cited in [audiobook-production/NOTICE.md](../../audiobook-production/NOTICE.md). The pilot is a mandatory human approval gate for this book.

## Complete mechanical checks

For every rendered scene and delivered chapter:

- verify source hash, scene order, and exact-once block coverage;
- require a non-empty file that decodes from beginning to end without errors;
- record codec, sample rate, channels, duration, frame/sample count, and SHA-256;
- compare captured boundaries with requested text and flag missing, duplicated, or truncated phrases;
- inspect duration and silence outliers against the source rather than assuming every outlier is a defect;
- measure integrated loudness and true peak after MP3 encoding, not only on the WAV master.

Project delivery targets: 48 kHz/24-bit mono WAV, 192 kbps mono MP3, `-14.0 LUFS ±1.0`, and true peak `<= -1.0 dBTP`.

## Pilot review

Render three emotional excerpts with both approved candidate voices:

1. Chapter 1 pain/panic opening.
2. Chapter 1 Hermes/notebook revelation.
3. Chapter 5 chant/waiting sequence.

The user must hear all six files and approve one voice plus the emotional delivery before full production. Do not infer approval from successful synthesis or automated QA.

Judge intelligibility, natural Hinglish rhythm, canonical-name pronunciation, emotional contrast, sentence endings, breath/decay, and scene joins. Record actual findings and limitations. ASR or boundary data cannot establish emotional quality.

## Progressive review

Before bulk rendering, review the approved pilot and the first few minutes of full output. During production, sample roughly every 15–20 minutes of generated listening time, using 20–40 second complete phrases spread across chapters. Include difficult names, dialogue, ritual language, scene boundaries, and repaired defects. Record selected scene IDs, intervals, audio hashes, and the random seed when selection is random.

A credible defect triggers targeted review of the complete affected phrase, its neighbors, and a few examples from the same settings or scene category. Preserve the failed take, diagnose the cause, regenerate only the affected scope, and rerun its QA and join checks.

## Final delivery review

- Verify chapter and combined-book source order and complete coverage.
- Decode every delivered WAV and MP3 and remeasure the encoded MP3s.
- Check beginnings, endings, chapter seams, representative emotion profiles, and repaired passages.
- Report sampled coverage honestly; do not claim exhaustive listening when only samples were reviewed.
- Hold delivery for unresolved material defects, clipping, loudness failures, missing source coverage, or missing required pilot approval.
