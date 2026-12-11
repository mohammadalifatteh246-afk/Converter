# Lord of the Mysteries Hinglish Audiobook Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a verified Hinglish narration source, integrate open-source local TTS/audiobook workflows, and produce an approved Indian-male pilot before rendering Chapters 1–5.

**Architecture:** A small Python pipeline under `translations/lord-of-the-mysteries/audiobook/` converts the canonical Docs payload into an ordered block/scene ledger, renders candidate scenes locally with Supertonic 3 INT8 ONNX using native Devanagari Hindi audition text, and verifies/masters output with FFmpeg. A clean tab in the existing Google Doc is populated deterministically from the same payload; the corrupted `t.0` tab is never overwritten.

**Tech Stack:** Python 3.11, `supertonic 1.3.1`, ONNX Runtime, FFmpeg/ffprobe, Google Docs connector, pytest, JSON ledgers.

> **Amendment 2026-12-09:** Edge-TTS was blocked by the sandbox network (`speech.platform.bing.com:443`), and the user authorized a free open-source local engine. The first local route, Kokoro-82M with `hm_omega`/`hm_psi`, produced six clips that the user explicitly rejected. The active replacement is Supertonic 3 with male presets `M1`–`M5`; no production voice is approved yet.

**Spec:** `docs/superpowers/specs/2026-12-09-lord-of-the-mysteries-hinglish-audiobook-design.md`

## Global Constraints

- Scope is translated Chapters 1–5 only.
- Canonical source is `translations/lord-of-the-mysteries/book/docs-payload.json`.
- Payload text SHA-256 must remain `2360dde71d31a7583bf65d18cefac979c64adcef36af4ef6cc7251d6df3e7364`.
- Clean narration tab end index must be exactly `64635`.
- Existing corrupted tab `t.0` must not be overwritten.
- Language is Hindi-first Roman-script Hinglish; glossary names/core terms/mantras remain exact.
- No full-chapter rendering before the user approves the pilot voice, pronunciation, and emotion.
- Final WAV and MP3 targets are `-14.0 LUFS ±1.0` and True Peak `<= -1.0 dBTP`.
- Generated audio and model files stay under `translations/lord-of-the-mysteries/audiobook/output/` and are ignored by Git.
- No model weights or large audio files are committed.
- The active local engine must pass model-hash, Hindi-voice, native-script synthesis and short-render gates before rendering. Edge-TTS remains blocked; rejected Kokoro voices are not substituted silently.

## Review Focus

- **Connector truncation:** full-document reads are truncated, so verification must use deterministic insertion records, end-index checks and targeted searches.
- **Roman-Hinglish pronunciation:** names, core terms and mantras must be piloted in full phrases and recorded in a pronunciation ledger.
- **Unsupported local controls:** the renderer may use only Supertonic's documented `<laugh>`, `<breath>`, and `<sigh>` tags; it must not claim direct emotion, pitch, volume, arbitrary SSML, or word-boundary timestamps.
- **Text coverage:** every canonical block must map to exactly one scene with no omission, duplication or reordering.
- **Direction fidelity:** director scripts must pass the zero-omission word gate, and every direction must compile to a real control (cast voice, engine speed, semitone shift, level, silence) rather than being sent to the model as text.
- **Encoded-audio loudness:** MP3 must be measured after encoding because lossy encoding can raise true peak.

---

### Task 1: Audiobook workspace and canonical source ledger

**Files:**
- Create: `translations/lord-of-the-mysteries/audiobook/__init__.py`
- Create: `translations/lord-of-the-mysteries/audiobook/source.py`
- Create: `translations/lord-of-the-mysteries/audiobook/tests/test_source.py`
- Create: `translations/lord-of-the-mysteries/audiobook/work/`
- Modify: `.gitignore`

**Interfaces:**
- Consumes: `docs-payload.json`
- Produces:
  - `load_payload(path: Path) -> dict`
  - `verify_payload(payload: dict, expected_text_sha256: str) -> dict`
  - `build_block_ledger(payload: dict) -> list[dict]`
  - `build_insertion_plan(payload: dict, max_chars: int = 4000) -> list[dict]`

- [x] **Step 1: Write failing tests**
  - `test_payload_hash_length_and_counts`: assert text SHA-256, length `64633`, 5 chapter ranges, 77 italic ranges and 1 footnote range.
  - `test_block_ledger_preserves_order_and_text`: assert ledger block IDs are sequential and concatenated block text equals payload text with canonical newlines.
  - `test_insertion_plan_is_lossless`: assert joining chunk `text` values reconstructs payload text exactly and no chunk exceeds `max_chars`.

- [x] **Step 2: Run tests and verify failure**
  - Run: `python3 -m pytest translations/lord-of-the-mysteries/audiobook/tests/test_source.py -v`
  - Expected: FAIL because `source.py` does not exist.

- [x] **Step 3: Implement source ledger**
  - Load and validate the payload.
  - Build ordered block records with `block_id`, `kind`, `text`, `start_index`, `end_index`, `chapter`, `italic`, and `footnote`.
  - Build lossless insertion chunks at paragraph boundaries.

- [x] **Step 4: Run tests and verify pass**
  - Run: `python3 -m pytest translations/lord-of-the-mysteries/audiobook/tests/test_source.py -v`
  - Expected: PASS.

- [x] **Step 5: Add output ignore and checkpoint**
  - Add `translations/lord-of-the-mysteries/audiobook/output/` to `.gitignore`.
  - Run: `git diff --check`
  - Expected: no whitespace errors.

### Task 2: Integrate attributed open-source skills

**Files:**
- Create: `skills/edge-tts-narration/SKILL.md`
- Create: `skills/edge-tts-narration/references/edge-tts.md`
- Create: `skills/edge-tts-narration/references/quality-review.md`
- Create: `skills/edge-tts-narration/NOTICE.md`
- Create: `skills/audiobook-production/SKILL.md`
- Create: `skills/audiobook-production/references/production-ledger.md`
- Create: `skills/audiobook-production/NOTICE.md`

**Interfaces:**
- Consumes: approved design and upstream MIT-licensed workflows
- Produces: repository-local skills that the renderer and QA tasks must follow

- [x] **Step 1: Fetch and inspect pinned upstream sources**
  - Edge-TTS skill: `pauldx/claudifying` at `cd9e8b2689b5327098bae2582b1c0282d1e521b9`.
  - Audiobook workflow: `fredfortier/ai-audiobook-generator` at `8e074847118a7c23fed562a251beb49e0ed7c3b7`.
  - Preserve source URLs, revisions and MIT notices.

- [x] **Step 2: Write adapted skills**
  - Edge skill: supported CLI/Python interface, Indian voices, rate/pitch/volume only, word-boundary capture, retry and verification rules.
  - Audiobook skill: source hash, block/scene ledger, pronunciation table, audition-before-render, regeneration and delivery review.
  - Explicitly prohibit custom SSML and unapproved engine substitution.

- [x] **Step 3: Validate skill structure**
  - Check each `SKILL.md` has `name` and `description`.
  - Check all local reference links resolve.
  - Run: `git diff --check`
  - Expected: no broken local links or whitespace errors.

### Task 3: Create and verify the clean Google Docs narration tab

**Files:**
- Create: `translations/lord-of-the-mysteries/audiobook/work/narration-tab-insertion-plan.json`
- Create: `translations/lord-of-the-mysteries/audiobook/work/narration-tab-verification.json`

**Interfaces:**
- Consumes: Task 1 insertion plan and canonical payload
- Produces: verified tab ID and verification report for narration

- [x] **Step 1: Generate insertion plan**
  - Use Task 1 `build_insertion_plan()` and save the JSON plan.
  - Assert total planned text equals payload text exactly.

- [x] **Step 2: Create clean tab**
  - Use Google Docs `create_tab` on document `14mlNBH2jJYkkdtOXtCwHDdAM4PNPQLtLEmB3EftnJ_w`.
  - Title: `Hinglish Narration Source — Verified`.
  - Record returned tab ID.

- [x] **Step 3: Insert canonical text deterministically**
  - Insert chunks in order at the current end index.
  - After each insertion, record prior index, inserted length, observed end index and payload offset.
  - Do not modify `t.0`.

- [x] **Step 4: Apply canonical formatting**
  - Restore title/subtitle, chapter headings, body style, 77 italic ranges and the muted footnote paragraph from the payload ranges.

- [x] **Step 5: Verify source gate**
  - Assert clean-tab end index is `64635`.
  - Assert all five chapter headings are at canonical positions.
  - Assert `Ouch... Hosh ki seema par pade` occurs exactly once.
  - Assert `ghuma di gayi hOuch` is absent.
  - Assert title and final paragraph match payload.
  - Save `narration-tab-verification.json` with tab ID, checks and timestamps.

### Task 4: Dependency and local-engine feasibility gate

**Files:**
- Create: `translations/lord-of-the-mysteries/audiobook/requirements.txt`
- Create: `translations/lord-of-the-mysteries/audiobook/setup_local_engine.py`
- Create: `translations/lord-of-the-mysteries/audiobook/work/environment.json`

**Interfaces:**
- Consumes: user-approved open-source local route
- Produces: verified local toolchain, pinned model provenance, Hindi voice catalog and transliteration smoke test

- [x] **Step 1: Write requirements**
  - Pin `kokoro-onnx==0.6.1`, `onnxruntime>=1.20,<2`, `soundfile>=0.13,<0.15`, `numpy>=2,<3`.
  - Add `pytest>=8,<9` and `ffmpeg-binaries>=1.1,<2`.

- [x] **Step 2: Install Python dependencies**
  - Install into `.venv` and verify imports.

- [x] **Step 3: Install and verify FFmpeg/ffprobe**
  - Prefer system binaries; otherwise use the repository-approved `ffmpeg-binaries` wheel.
  - Verify both `-version` commands.

- [x] **Step 4: Fetch and verify local models**
  - Fetch Kokoro v1.0 INT8 ONNX and voice bank from the pinned GitHub mirror; verify known SHA-256 values.
  - Fetch the Hindi IndicXlit INT8 ONNX model from the pinned GitHub source; record all file hashes.
  - Keep model files only under ignored `output/models/`.

- [x] **Step 5: Verify voices, transliteration and synthesis**
  - Assert `hm_omega` and `hm_psi` exist in the voice bank.
  - Assert Roman Hinglish samples such as `kya`, `kaise`, `hai` transliterate to `क्या`, `कैसे`, `है`.
  - Synthesize a short Devanagari sample with both male voices and verify non-empty 24 kHz WAV output.

- [x] **Step 6: Record environment**
  - Save Python/package/FFmpeg versions, model paths and hashes, voice availability, transliteration results, synthesis results and the superseded Edge blockage to `environment.json`.

### Task 5: Scene and prosody manifest

**Files:**
- Create: `translations/lord-of-the-mysteries/audiobook/scene_manifest.py`
- Create: `translations/lord-of-the-mysteries/audiobook/tests/test_segments.py`
- Create: `translations/lord-of-the-mysteries/audiobook/work/scenes.json`
- Create: `translations/lord-of-the-mysteries/audiobook/work/pronunciation.json`

**Interfaces:**
- Consumes: Task 1 block ledger and approved chapter emotion map
- Produces:
  - `build_scenes(blocks: list[dict], chapter_rules: dict) -> list[dict]`
  - `validate_scene_coverage(blocks: list[dict], scenes: list[dict]) -> dict`
  - `load_pronunciation(path: Path) -> dict`

- [x] **Step 1: Write failing tests**
  - `test_scene_coverage_is_exact`: every block ID appears once and scene order is monotonic.
  - `test_scene_target_length`: ordinary scenes are 60–120 seconds unless a documented coherence exception exists.
  - `test_emotion_profiles_are_allowed`: every scene emotion is in the approved profile registry.
  - `test_pronunciation_preserves_source`: pronunciation overrides store `source_text`, `spoken_text`, `block_id` and `reason` without modifying canonical text.

- [x] **Step 2: Run tests and verify failure**
  - Run: `python3 -m pytest translations/lord-of-the-mysteries/audiobook/tests/test_segments.py -v`
  - Expected: FAIL because `scene_manifest.py` does not exist.

- [x] **Step 3: Implement scene builder**
  - Split only at paragraph/sentence boundaries.
  - Apply the five chapter emotion arcs from the design.
  - Use starting prosody ranges from the design; final values are calibrated after the pilot.
  - Write `scenes.json` and `pronunciation.json`.

- [x] **Step 4: Run tests and verify pass**
  - Run: `python3 -m pytest translations/lord-of-the-mysteries/audiobook/tests/test_segments.py -v`
  - Expected: PASS.

### Task 6: Kokoro renderer and pilot manifest

**Files:**
- Create: `translations/lord-of-the-mysteries/audiobook/hinglish.py`
- Create: `translations/lord-of-the-mysteries/audiobook/render_kokoro.py`
- Create: `translations/lord-of-the-mysteries/audiobook/tests/test_hinglish.py`
- Create: `translations/lord-of-the-mysteries/audiobook/tests/test_render_kokoro.py`
- Create: `translations/lord-of-the-mysteries/audiobook/work/pilot.json`

**Interfaces:**
- Consumes: Task 5 scenes, pronunciation ledger and verified local model/voice catalog
- Produces:
  - `to_devanagari(text: str, model_dir: Path, preserve_phrases: list[str] | None = None) -> str`
  - `render_scene(scene: dict, voice: str, output_path: Path, record_path: Path) -> dict`
  - `build_pilot_manifest(scenes: list[dict], voices: list[str]) -> list[dict]`

- [x] **Step 1: Write failing tests with a mocked Kokoro client**
  - `test_hinglish_transliterates_roman_hindi`: `kya kaise hai` becomes `क्या कैसे है`.
  - `test_hinglish_preserves_english_mantra_phrase`: quoted English mantra remains Latin while surrounding Hindi is transliterated.
  - `test_renderer_uses_only_supported_parameters`: calls contain text, voice and speed; no SSML, emotion, pitch or volume arguments.
  - `test_renderer_writes_audio_and_record`: assert non-empty audio and valid JSON record.
  - `test_renderer_retries_transient_failure_once`: assert one retry and no duplicate output on success.
  - `test_pilot_manifest_has_three_excerpts_two_voices`: assert six entries with stable IDs.

- [x] **Step 2: Run tests and verify failure**
  - Run: `python3 -m pytest translations/lord-of-the-mysteries/audiobook/tests/test_hinglish.py translations/lord-of-the-mysteries/audiobook/tests/test_render_kokoro.py -v`
  - Expected: FAIL because the modules do not exist.

- [x] **Step 3: Implement Hinglish preprocessing**
  - Use the pinned IndicXlit Hindi ONNX encoder/decoder with deterministic greedy decoding.
  - Apply source-scoped overrides from the pronunciation ledger.
  - Preserve explicitly listed English phrases such as mantras.
  - Keep canonical source text unchanged; store spoken text separately.

- [x] **Step 4: Implement renderer**
  - Use `kokoro_onnx.Kokoro.create` with supported parameters only.
  - Write atomic WAV output and a render record containing source hash, spoken-text hash, model/voice/speed, duration, sample rate and attempt number.
  - Record that the selected graph does not expose word-boundary timestamps.

- [x] **Step 5: Build pilot manifest**
  - Excerpt 1: Chapter 1 pain/panic opening.
  - Excerpt 2: Chapter 1 Hermes/notebook revelation.
  - Excerpt 3: Chapter 5 chant/waiting sequence.
  - Voices: `hm_omega`, `hm_psi`.

- [x] **Step 6: Run tests and verify pass**
  - Run the same pytest command.
  - Expected: PASS.

### Task 7: QA, mastering and delivery verification

**Files:**
- Create: `translations/lord-of-the-mysteries/audiobook/qa.py`
- Create: `translations/lord-of-the-mysteries/audiobook/tests/test_qa.py`

**Interfaces:**
- Consumes: rendered WAV files and FFmpeg measurements
- Produces:
  - `measure_audio(path: Path) -> dict`
  - `master_audio(input_path: Path, output_path: Path, target_lufs: float = -14.0, true_peak: float = -1.0) -> dict`
  - `qa_audio(path: Path, min_lufs: float = -15.0, max_lufs: float = -13.0, max_true_peak: float = -1.0) -> dict`

- [x] **Step 1: Write failing tests using fixture FFmpeg output**
  - `test_measure_audio_parses_loudness_and_peak`.
  - `test_qa_fails_when_true_peak_exceeds_minus_one`.
  - `test_qa_fails_when_integrated_loudness_outside_tolerance`.
  - `test_master_audio_targets_two_pass_loudnorm`.
  - `test_missing_file_fails_clearly`.

- [x] **Step 2: Run tests and verify failure**
  - Run: `python3 -m pytest translations/lord-of-the-mysteries/audiobook/tests/test_qa.py -v`
  - Expected: FAIL because `qa.py` does not exist.

- [x] **Step 3: Implement QA and mastering**
  - Use FFmpeg `loudnorm`/`ebur128` measurements.
  - Master WAV to 48 kHz, 24-bit mono.
  - Encode MP3 at 192 kbps and remeasure the encoded file.
  - Fail on missing files, decode errors, clipping or loudness outside tolerance.

- [x] **Step 4: Run tests and verify pass**
  - Run: `python3 -m pytest translations/lord-of-the-mysteries/audiobook/tests/test_qa.py -v`
  - Expected: PASS.

### Task 8: Render and review the local pilot

**Historical Kokoro result:**
- Six files were rendered and automated QA passed.
- The user explicitly rejected all six clips for Hindi pronunciation, Indian naturalness, humanization, and emotion.
- Preserve those files and records as rejected history only.

**Active Supertonic files:**
- Create: `translations/lord-of-the-mysteries/audiobook/output/pilot-supertonic/`
- Create: `translations/lord-of-the-mysteries/audiobook/render_supertonic.py`
- Create: `translations/lord-of-the-mysteries/audiobook/setup_supertonic.py`
- Create: `translations/lord-of-the-mysteries/audiobook/work/pilot-approval.json`

**Interfaces:**
- Consumes: canonical payload, scene ledger, verified Supertonic model
- Produces: five voice-comparison MP3s, one labeled combined MP3, WAV QA masters, HTML player, ZIP pack, render/QA records

- [x] **Step 1: Verify and render the Supertonic pilot**
  - Verify the pinned mirror and all model/config/style hashes.
  - Render three canonical excerpts × five voices (`M1`–`M5`).
  - Keep canonical Roman source and candidate Devanagari spoken text separately hashed.

- [x] **Step 2: Run automated pilot QA**
  - Decode every delivered MP3.
  - Check duration, non-empty audio, integrated LUFS and true peak.
  - Confirm no unexpected long silence in voice clips.

- [ ] **Step 3: Present pilot for user review**
  - Provide the combined audio and each voice clip directly.
  - Ask the user to select one voice or reject all, and approve or correct pronunciation and emotion.
  - Do not start full-chapter rendering until approval is recorded.

### Task 9: Full Chapters 1–5 production after pilot approval

**Files:**
- Create: `translations/lord-of-the-mysteries/audiobook/output/chapters/`
- Create: `translations/lord-of-the-mysteries/audiobook/output/book/`
- Create: `translations/lord-of-the-mysteries/audiobook/work/full-render.json`
- Create: `translations/lord-of-the-mysteries/audiobook/work/final-qa.json`

**Interfaces:**
- Consumes: approved pilot voice/prosody and all scene records
- Produces: five chapter WAV/MP3 pairs, combined book WAV/MP3 and final QA report

- [ ] **Step 1: Freeze approved voice and prosody**
  - Record user-selected voice and any pilot calibration changes.
  - Revalidate scene coverage and source hash.

- [ ] **Step 2: Render all scenes**
  - Render in source order with the approved voice.
  - Preserve failed takes separately and regenerate only diagnosed failures.

- [ ] **Step 3: Assemble chapter masters**
  - Preserve source order and natural decays.
  - Add only reviewed silence at scene/chapter joins.
  - Treat the Chapter 1 footnote as an endnote after the chapter body without changing source text.

- [ ] **Step 4: Master and encode**
  - Produce 48 kHz/24-bit mono WAV and 192 kbps MP3 for each chapter.
  - Produce combined book WAV and MP3.

- [ ] **Step 5: Run final QA**
  - Verify every source block is covered exactly once.
  - Measure final WAV and MP3 loudness/true peak.
  - Sample every chapter and every emotion profile.
  - Regenerate failed, flat or robotic scenes and rerun affected QA.

- [ ] **Step 6: Deliver report**
  - State actual coverage, durations, measurements, voice/engine identities and unresolved limitations.
  - Present final files without committing generated audio.

## Self-review

- **Spec coverage:** source verification, clean tab, skills, pilot, full rendering, output contract, QA, regeneration and non-goals all map to tasks.
- **Step scan:** each code task has a failing test, implementation step, passing test and checkpoint; connector/audio tasks have explicit observable checks.
- **Type consistency:** `build_block_ledger`, `build_scenes`, `render_scene`, `measure_audio`, `master_audio` and `qa_audio` names are stable across tasks.
- **Review Focus:** connector truncation is handled in Task 3; pronunciation in Tasks 5 and 8; unsupported SSML in Task 6; text coverage in Tasks 1, 5 and 9; encoded loudness in Tasks 7 and 9.
- **Proportion:** the plan locks interfaces, files, tests and gates without embedding full implementation bodies.
