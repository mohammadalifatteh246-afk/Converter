# Lord of the Mysteries — Hinglish Audiobook Design

- **Date:** 2026-12-09
- **Status:** Approved — 2026-12-09; local-engine amendment approved; six-file pilot generated and awaiting user listening approval
- **Selected approach:** Local Kokoro-82M ONNX Indian-male pilot with AI4Bharat IndicXlit Roman-Hinglish preprocessing, then calibrated full production
- **Superseded approach:** Edge-TTS Indian-male pilot; blocked because `speech.platform.bing.com:443` is unreachable from the sandbox
- **Implementation plan:** `docs/superpowers/plans/2026-12-09-lord-of-the-mysteries-hinglish-audiobook.md`
- **Scope:** Translated Chapters 1–5 only
- **Repository branch:** `arena/4da174a8-converter`

## 1. Intent

Create an intense, emotional, natural Indian-male audiobook of the repository's Hinglish translation of *Lord of the Mysteries*, Volume 1: *Clown*, Chapters 1–5.

The narration must feel like one consistent human storyteller: deep/warm baritone, smooth Roman-script Hinglish, controlled suspense, anger, sadness, excitement, dramatic drops and whisper-like tension. The result must not sound rushed, monotone or glitchy.

Success means:

1. A verified clean Google Docs narration source exists and matches the canonical repository payload.
2. A short pilot proves the selected Indian voice and emotional range before full rendering.
3. Every translated block is represented exactly once in the narration ledger.
4. Every chapter passes text-coverage, pronunciation, glitch, pacing, clipping and loudness QA.
5. Delivery includes chapter-wise WAV masters and MP3 listening copies at the required loudness.

## 2. Current facts and constraints

### 2.1 Source and live Doc

- Canonical payload: `translations/lord-of-the-mysteries/book/docs-payload.json`
- Payload text SHA-256: `2360dde71d31a7583bf65d18cefac979c64adcef36af4ef6cc7251d6df3e7364`
- Payload file SHA-256: `872b2f96a770bc9696bb3519ac3b95444c9da32caf62b9ef399895eb279257b6`
- Payload text length: **64,633 characters**
- Expected Google Docs end index: **64,635**
- Canonical inventory: **5 chapters, 433 paragraphs/blocks, 77 italic ranges, 1 footnote**
- Google Doc ID: `14mlNBH2jJYkkdtOXtCwHDdAM4PNPQLtLEmB3EftnJ_w`
- Existing tab: `t.0`
- Credentials: validated successfully
- Live existing tab end index: **65,989**, which is **1,354** above expected
- Confirmed corruption in `t.0`:
  - Chapter 1 opening paragraphs are merged/truncated.
  - `Ouch... Hosh ki seema par pade` occurs **3 times** instead of once.
  - Chapter start positions are shifted: Chapter 2 at `11912` instead of expected `10521`; Chapter 5 at `52305` instead of expected `50912`.

Therefore `t.0` is **not safe as the narration source**.

### 2.2 Hardware and tooling

- Sandbox: 2 CPU threads, 3.8 GiB RAM, no NVIDIA GPU
- FFmpeg/ffprobe 6.0-static are available through the `ffmpeg-binaries` wheel
- Edge-TTS 7.4.2 installed, but its mandatory service gate failed: `speech.platform.bing.com:443` is unreachable
- The user explicitly approved selecting a free open-source local engine after that failure
- Selected local stack: Kokoro-82M v1.0 INT8 ONNX (82M parameters, Apache-2.0 model; MIT `kokoro-onnx` runtime) plus an AI4Bharat IndicXlit Hindi INT8 ONNX transliterator (MIT model)
- Kokoro Hindi voices verified in the local voice bank: `hm_omega`, `hm_psi`, `hf_alpha`, `hf_beta`; male pilot voices are `hm_omega` and `hm_psi`
- A short local synthesis smoke test succeeded on CPU for both male voices
- Chatterbox Hindi remains a possible later premium route but needs substantially more RAM/GPU and an authorized reference voice
- Fish-Speech S2-Pro is not feasible here; its documented inference requirement is approximately 24 GB VRAM and its license needs separate review
- AI4Bharat Indic Parler-TTS is not practical here: roughly 0.9B parameters, multi-GB gated weights, and very slow CPU inference

### 2.3 Language rules

- Hindi-first natural prose in Roman script
- Preserve canonical names and core terms from `glossary.json`
- Preserve mantras exactly as written
- Do not translate, summarize, modernize or silently rewrite the approved text
- Any pronunciation respelling must be source-scoped, recorded and auditioned; the canonical source text remains unchanged

## 3. Approaches considered

### A. Edge-TTS Indian neural voices — blocked

- Primary candidate: `en-IN-PrabhatNeural`
- Comparison candidate: `hi-IN-MadhurNeural`
- Strengths: fast, free, online, Indian accent, practical on current hardware, good Roman-Hinglish baseline
- Limits: custom SSML and discrete emotion tags are not supported by current `edge-tts`; the service is unreachable from this sandbox
- Decision: retain as a documented alternative, but do not use it for this production unless the network gate is fixed and the user asks to switch back

### B. Kokoro-82M ONNX with IndicXlit — selected local route

- Model: Kokoro-82M v1.0 INT8 ONNX, Apache-2.0; runtime: `kokoro-onnx`, MIT
- Hindi voices: `hm_omega` and `hm_psi` for the pilot; female voices exist but are out of scope
- Roman-Hinglish preprocessing: AI4Bharat IndicXlit Hindi INT8 ONNX, MIT, with source-scoped overrides for known transliteration errors and preserved English mantra phrases
- Strengths: fully local after setup, no API key or cloud synthesis, small model, CPU-feasible, permissive model/runtime licenses, verified short synthesis
- Limits: the current ONNX graph exposes speed but not direct pitch/volume or word-boundary timestamps; emotional range is weaker than the original Edge brief and must be accepted or rejected through the pilot
- Decision: use for the pilot; no full production before explicit user approval of voice and delivery

### C. Chatterbox Multilingual Hindi

- Strengths: Hindi support, MIT-licensed code, voice cloning, `exaggeration` and `cfg_weight` controls
- Limits: requires an authorized Indian-male reference voice; current 3.8 GiB RAM is below practical requirements; CPU rendering is very slow; upstream is retired research
- Decision: retain as an upgrade path if Edge-TTS sounds too flat after the pilot

### D. Fish-Speech S2-Pro

- Strengths: strongest documented natural-language emotion/prosody tags and long-form controls
- Limits: approximately 24 GB VRAM, large model stack, restrictive community license and separate model-weight licensing
- Decision: not viable in this sandbox; reconsider only if suitable hardware and license approval are provided

Kokoro was originally not selected because its Hindi delivery and dramatic range may be weaker for this brief. It became the selected route only after the Edge service failed and the user explicitly approved a free open-source local engine. The pilot remains a hard quality gate. XTTS-v2 remains removed because Hindi is not in its official supported-language list.

## 4. Google Docs source strategy

### 4.1 Do not overwrite the corrupted tab

The existing `t.0` tab will remain untouched. It is useful evidence of the current book formatting, but it is unsafe for narration.

### 4.2 Create a clean verified narration tab in the same Doc

Create a new tab in the same Google Doc titled:

`Hinglish Narration Source — Verified`

Populate it only from `docs-payload.json`:

- title, subtitle and label
- all five chapter headings
- every body paragraph in canonical order
- the Chapter 1 footnote as a clearly marked endnote-style paragraph
- italic ranges restored from the payload

The clean tab intentionally omits decorative cover art so the text indices remain exact and auditable.

### 4.3 Verification gate

Narration may start only when all of these pass:

- clean-tab end index is exactly **64,635**
- all five chapter headings are found at canonical positions
- `Ouch... Hosh ki seema par pade` occurs exactly once
- known merged fragments such as `ghuma di gayi hOuch` are absent
- title and final paragraph match the payload
- insertion ledger records every inserted chunk, its payload offset and the observed end index after insertion
- a verification report is saved under the audiobook workspace

The connector's full-document read is truncated for a document this large, so verification will combine deterministic chunked insertion, end-index checks, targeted searches and saved insertion records rather than claiming a full-document JSON diff that the connector cannot provide.

## 5. Chapter and scene structure

The source contains approximately **11,530 chapter words**, excluding front matter and the footnote. At 130–140 WPM this is roughly **82–89 minutes** before structural pauses.

Each chapter will have:

- one final chapter master
- ordered scene clips used for generation and repair
- a chapter ledger mapping every source block to exactly one scene
- a scene-level emotion/prosody record

Scenes will follow meaningful changes in POV, location, tension or emotional turn. Ordinary target length is 60–120 seconds, but coherence takes priority over a fixed duration. Paragraphs and sentences will not be cut arbitrarily.

### Chapter emotion map

| Chapter | Arc | Narration treatment |
|---|---|---|
| 1 — Crimson | Pain/panic → confusion → room discovery → memory intake → supernatural horror | Close, slow, physical; short breaths/pauses; major pitch drop on “Sab mar jayenge, mujh sahit.” |
| 2 — Situation | Body-horror shock → methodical investigation → relief → hope | Measured and analytical; slightly quicker through clues; warm lift at the end |
| 3 — Melissa | Introspection → memory → domestic warmth → humour → homesickness | Softer baritone, affectionate pacing, restrained smile in the voice |
| 4 — Divination | Mundane preparation → wry humour → street vitality → historical/tarot intrigue | Conversational start; gradually slower and more mysterious |
| 5 — Ritual | Scepticism → banter → ritual focus → cosmic horror → multi-POV cliffhanger | Whisper-like chant, long pauses, controlled climax, sharp scene changes |

## 6. Voice and prosody design

### 6.1 Narrator

- One consistent Indian male narrator
- Deep, warm baritone; educated, intimate audiobook delivery
- No cartoonish character voices
- Dialogue and inner monologue differ through pace, pitch and emphasis, not through separate speakers

### 6.2 Starting prosody ranges

These are starting points for the pilot, not final values:

| Emotion | Relative rate | Pitch | Pause/emphasis approach |
|---|---:|---:|---|
| Baseline narration | -5% | -2 Hz | Natural sentence cadence |
| Suspense | -12% | -4 Hz | Longer clause and reveal pauses |
| Pain/panic | -8% | -2 Hz | Short, controlled breaths; avoid shouting |
| Anger | +0% | -6 Hz | Hard consonants, firm emphasis |
| Sadness | -15% | -3 Hz | Slower endings, softer transitions |
| Excitement | +8% | +2 Hz | Brighter, slightly quicker |
| Dramatic reveal | -18% | -8 Hz | Slow down, drop pitch, leave space after the line |
| Whisper-like tension | -20% | -4 Hz | Lower volume and close delivery; not a true whisper if the engine cannot produce one |

Kokoro ONNX does not support custom SSML, discrete emotion tags, direct pitch/volume controls, or reliable word-boundary timestamps in the selected graph. The pipeline will therefore use scene-level speed, punctuation, coherent segmentation, and silence added only at reviewed assembly boundaries. It will not inject unsupported `[emotion]` tags or claim unavailable boundary metadata.

## 7. Pilot

Generate three emotional excerpts with both candidate voices, for six pilot files total:

1. **Pain/panic:** Chapter 1 opening through the first attempt to wake
2. **Supernatural reveal:** Chapter 1 Hermes/notebook revelation
3. **Ritual tension:** Chapter 5 chant and waiting sequence

Each excerpt will be approximately 20–35 seconds. Deliver MP3 listening copies and WAV QA masters.

The user will select:

- preferred voice
- whether the emotional range is acceptable
- whether the narrator sounds natural rather than robotic

No full-chapter rendering starts before this pilot is approved.

## 8. Skills to integrate

After design approval, adapt and attribute the following open-source workflows under `skills/`:

1. `skills/edge-tts-narration/`
   - Edge-TTS invocation, Indian voice handling, segment-level rate/pitch, word-boundary capture, retries and output verification
   - Based on the MIT-licensed Edge-TTS skill workflow and the upstream `edge-tts` interface

2. `skills/audiobook-production/`
   - source hashes, ordered block/scene ledger, pronunciation table, audition-before-render, regeneration, assembly and delivery review
   - Adapted from the MIT-licensed `fredfortier/ai-audiobook-generator` workflow, with Hinglish/Edge-TTS changes

3. `skills/edge-tts-narration/references/quality-review.md`
   - text coverage, pronunciation, glitch, pacing, clipping and loudness checks

4. `skills/kokoro-narration/`
   - local CPU setup, pinned model provenance and hashes, Hindi voice handling, IndicXlit preprocessing, supported speed-only prosody, atomic rendering and honest metadata limits
   - Kokoro model Apache-2.0; `kokoro-onnx` MIT; AI4Bharat IndicXlit model MIT

Third-party license and attribution notices will be preserved. No model weights or large generated audio will be committed to Git.

## 9. Production pipeline

1. Build the clean narration tab and pass the source-verification gate.
2. Extract an ordered block ledger from the canonical payload.
3. Apply glossary and pronunciation rules.
4. Split blocks into coherent scenes.
5. Assign each scene an emotion profile and starting Kokoro speed/pause parameters.
6. Render the six pilot files with `hm_omega` and `hm_psi`.
7. Collect user voice/emotion approval.
8. Render all remaining scenes with the approved voice.
9. Assemble chapters in source order.
10. Master and encode WAV/MP3 deliverables.
11. Run automated and sampled perceptual QA.
12. Regenerate every failed or flat/robotic scene.
13. Re-run final QA on the actual delivered files.

## 10. Output contract

Production code, ledgers and reports will live under:

`translations/lord-of-the-mysteries/audiobook/`

Generated audio will live under:

`translations/lord-of-the-mysteries/audiobook/output/`

The output directory will be added to `.gitignore`; large audio files will not be committed.

For each chapter:

- `chapter-NN.wav` — 48 kHz, 24-bit, mono master
- `chapter-NN.mp3` — 192 kbps mono listening copy
- scene-level WAV/MP3 files retained for repair
- ledger and QA report

For the book:

- `lord-of-the-mysteries-hinglish-ch01-05.wav`
- `lord-of-the-mysteries-hinglish-ch01-05.mp3`
- chapter metadata/ledger

Mastering targets:

- Integrated loudness: **-14.0 LUFS ±1.0**
- True Peak: **≤ -1.0 dBTP**
- No clipping, dropped lines, duplicated paragraphs or unexplained silence
- MP3 must be measured after encoding, not only before encoding

## 11. QA and regeneration gates

### Text coverage

- Every canonical block ID appears exactly once in the scene ledger
- Scene order matches source order
- Chapter headings and final lines are present
- Kokoro timing metadata is checked where the selected graph exposes it; the current v1.0 INT8 graph does not, so the renderer records that limitation instead of fabricating boundaries
- Known duplicate/corruption strings are absent

### Pronunciation

- Glossary names, core terms and mantras are auditioned in the pilot
- Full-phrase checks are used for difficult names
- Any respelling is recorded with source block ID and reason
- ASR may be used as a spot-check, never as sole proof of pronunciation

### Glitch and pacing checks

- Decode every generated file with `ffmpeg`
- Check duration, silence anomalies, peak/RMS and word rate
- Flag unnatural rush, monotone delivery, clicks, clipped consonants and abrupt joins
- Regenerate failed scenes with reviewed parameter or punctuation changes

### Loudness and clipping

- Two-pass loudness normalization to the target
- Verify integrated LUFS and true peak on WAV and encoded MP3
- Regenerate or remaster any file outside tolerance

### Perceptual review

- User auditions the pilot before bulk rendering
- Representative scenes from every chapter and every emotion are reviewed during production
- Automated metrics do not replace listening; unresolved perceptual issues are reported honestly

## 12. Pre-mortem: what could break this

| Risk | Impact | Mitigation |
|---|---|---|
| Kokoro emotion ceiling | Voice may sound flat despite correct text | Pilot first; keep Chatterbox or a future approved engine as upgrade path |
| Roman-Hinglish mispronunciation | Names/terms sound wrong | Glossary, full-phrase auditions, word-boundary/ASR spot checks |
| Corrupted live Doc | Missing or duplicated narration | Do not use `t.0`; create and verify a clean tab |
| Connector read truncation | Cannot perform a naive full-JSON diff | Deterministic insertion ledger + end-index and targeted search verification |
| Network/service limits | Failed or partial renders | Retry policy, cached verified segments, no blind duplicate generation |
| MP3 overshoot | True peak exceeds target after encoding | Measure and adjust the encoded file |
| Scene joins sound unnatural | Audiobook feels stitched | Review joins, preserve natural decays, add only reviewed silence |

## 13. Non-goals

- Chapters 6–213
- Background music or sound effects
- Voice cloning of a real person
- Multiple character voices
- Uploading or publishing the audiobook
- Silent rewriting of the approved translation
- Overwriting the existing corrupted `t.0` tab

## 14. Acceptance criteria

The task is complete only when:

- the clean narration tab passes all source-verification checks
- the user has approved the pilot voice and emotional delivery
- all five chapters are rendered from the verified source
- every chapter has WAV and MP3 deliverables
- no source block is missing, duplicated or reordered
- pronunciation, glitch, pacing and clipping checks pass
- final WAV and MP3 measure -14.0 LUFS ±1.0 and ≤ -1.0 dBTP
- failed/flat/robotic scenes have been regenerated
- the delivery report states actual coverage, measurements and any unresolved limitations

## 15. Decisions intentionally left to the production stage

- Final choice between Kokoro `hm_omega` and `hm_psi` after the pilot
- Exact scene boundaries within the approved chapter arcs
- Final numerical rate/pitch values after audition
- Whether any specific name needs a source-scoped pronunciation respelling
- Exact silence lengths at scene and chapter joins after listening

These are builder calibration decisions within the approved constraints, not permission to change the text or scope.
