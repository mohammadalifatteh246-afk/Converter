# Lord of the Mysteries — Hindi Audiobook Production Guide

> **Read this file first.** It is the complete, self-contained brief for producing the Hindi
> (Devanagari) audiobook of *Lord of the Mysteries*. Everything needed to restart from Chapter 1
> is in this document: the task, the user's non-negotiable rules, the approaches already rejected,
> the full production pipeline, the proven Chapter 1 directing plan, and the traps that cost
> real time the first time around.
>
> The working code and the first Chapter 1 render were deliberately deleted. They are not lost —
> they are in Git history, and [Appendix A](#appendix-a--recovering-the-deleted-work) tells you
> exactly where. Re-read that appendix before rebuilding anything from scratch.

---

## 1. How to use this guide

A fresh agent picking up this task should, in order:

1. Read sections 2–4 (task, user rules, rejected approaches). **Do not skip section 3.**
   Several of those rules were learned by getting them wrong and being corrected.
2. Read section 5 to find the canonical source text.
3. Read sections 6–9 for the pipeline, then rebuild only what you need.
4. Follow the restart checklist in section 12.
5. Before rendering anything, confirm capacity with section 10 and warn the user if the request
   exceeds one turn.

The user writes in Hinglish (Roman-script Hindi/English mix). Replying in Hinglish is welcome
and expected.

---

## 2. The task

Produce a **Hindi audiobook narration** of *Lord of the Mysteries*, chapter by chapter, from the
Hinglish translation already in this repository.

**Current scope:** 5 chapters are translated (~11,650 words). Everything beyond that needs
translation before any audio can exist — see section 10.

**Definition of done for one chapter:**

- Every narratable unit of the chapter rendered to speech, in source order, with zero content omitted
- Assembled into a single MP3 with deliberate pauses between scenes
- Mastered to the delivery target and passing the QA gate (section 8)
- Committed to Git so a sandbox reset cannot destroy it (section 9)
- Delivered to the user **as playable audio in the chat** so they can listen and approve

---

## 3. The user's rules — non-negotiable

These are direct instructions and corrections from the user. Violating any of them means redoing
the work.

### 3.1 Quality bar

- **Proper Hindi, Indian pronunciation, humanized delivery, real emotions.** The user rejected
  six Kokoro pilot clips and the Supertonic directed demo for exactly this. Their words:
  *"pronunciation is weak"*, *"bohot robotic lagta hai"*.
- **Never ship something robotic.** If the output sounds synthetic, do not present it as done.

### 3.2 The mandated working method

The user specified the process explicitly. Follow it for every scene:

> First **READ** the paragraph. Understand **what situation** the paragraph denotes. **Think**
> about it. **Only then** place the correct emotional and expressional definitions at the right
> places, so the audio comes out perfect.

Do not batch-translate and render mechanically. Each scene gets a situational reading first.

### 3.3 The director's framework

The user supplied an "Elite Audiobook Producer / Voice-Over Director / TTS Prompt Engineer"
prompt and told the agent to apply its approach:

| Step | Requirement |
|---|---|
| 1 | Deep context / character / subtext analysis. The narrator is **not monotone** — tone shifts per scene. |
| 2 | Speaker identity markers: `[N - Narrator]`, `[M - Name]`, `[F - Name]`. Internal monologue marked **"Inner Thought"**. |
| 3 | Emotion/pitch/pace directives in exactly this form, shifting every 2–3 sentences:<br>`[Emotion: ... \| Pitch: Very Low/Low/Mid/High/Very High \| Pace: Very Slow/Slow/Moderate/Fast/Rapid]` |
| 4 | **ZERO word omission.** No summarizing, no skipping, no shortening. |

**Critical caveat on step 3:** the platform speech tool accepts only `text`, `voice_id`,
`language`, and `file_path`. There is **no emotion, pitch, or pace parameter**. The directives are
a *planning* layer — they go in the manifest, never into the spoken text. Emotion must be shaped
*inside the prose*: sentence splitting, ellipses, em dashes, line breaks, interjections, phrasing.
**Never emit bracketed direction tags into the text that gets spoken.**

### 3.4 Delivery

- Deliver finished chapter audio **in the chat** so the user can listen and confirm.
- Report capacity and coverage **explicitly and honestly** — the user asked how many clips can be
  generated per turn and how far a chapter had progressed, and wants real numbers, not vague status.
- **Finished audio must be committed to Git.** The user caught that an earlier render was never
  saved to GitHub and was destroyed by a sandbox reset. Do not repeat that. See section 9.

---

## 4. Approaches already tried and rejected

**Do not retry these.** Each one cost a significant amount of time.

| Approach | Outcome |
|---|---|
| **Edge-TTS** | Network unreachable from the sandbox. Dead end. |
| **Kokoro ONNX** (local) | Rendered, but the user rejected all six pilot clips — weak Hindi pronunciation. Also clipped badly. |
| **Supertonic** (local) | Rendered a directed demo; user rejected it: *"pronunciation is weak"*, *"bohot robotic lagta hai"*. Upstream repo is archived. |
| **Roman-Hinglish fed to Kokoro** | Language-switching failures. Text must be **Devanagari**. |
| **IndicXlit / `indic-transliteration`** | Transliteration inaccurate enough to create pronunciation hazards. Hand-written Devanagari is required. |
| **`misaki-fork`** | Broken dependency. |
| **`static-ffmpeg`** | Does not work here. Use the `ffmpeg-binaries` pip package. |
| **Local ASR for verification** | None available in the sandbox. QA is acoustic only (loudness/peak), not transcript-based. |
| **`python3 -m http.server` for preview** | Unusable for the live preview. Needs a server that binds `0.0.0.0` and accepts the proxy host. |

**What actually works:** the **platform speech tool** (`generate_speech`) with a voice registered
via `add_voice`, fed **hand-written Devanagari text**. That is the only engine that cleared the
user's quality bar. Chapter 1 was produced this way.

---

## 5. Canonical source of truth

| What | Path |
|---|---|
| Canonical payload (all 5 translated chapters) | `translations/lord-of-the-mysteries/book/docs-payload.json` |
| Per-chapter translations | `translations/lord-of-the-mysteries/batches/chapters/ch0N-tr.json`, `ch0N.md` |
| Batch-level source | `translations/lord-of-the-mysteries/batches/batch01-source.json` |
| Printed reference | `translations/lord-of-the-mysteries/book/Lord-of-the-Mysteries-Vol-1-Hinglish.pdf` |

**Verification constants for `docs-payload.json`:**

```
SHA-256 : 2360dde71d31a7583bf65d18cefac979c64adcef36af4ef6cc7251d6df3e7364
length  : 64633 characters
content : 433 blocks, 5 chapters, 77 italic ranges, 1 footnote
```

The payload text is **Roman Hinglish**, not Devanagari. It is the *translation*, not the *spoken
script*. Converting it to natural Devanagari with emotional shaping is the agent's job and is where
the craft lives.

**The canonical source text is immutable.** Pronunciation decisions are *spoken-text* overrides
scoped to a scene; they never edit the source.

---

## 6. Scene segmentation

Chapters are split into **narratable units** — coherent scenes of roughly 230–260 source words that
can each be rendered in a single speech call.

Measured distribution across the 5 translated chapters:

| Chapter | Units | Words |
|---|---|---|
| 1 | 9 | 1,902 |
| 2 | 10 | 2,306 |
| 3 | 10 | 2,303 |
| 4 | 11 | 2,670 |
| 5 | 10 | 2,469 |
| **Total** | **50** | **11,650** |

**Unit schema** (one entry per scene):

```json
{
  "scene_id": "ch01-s01",
  "chapter": 1,
  "role": "body",
  "narrate": true,
  "block_ids": [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
  "text": "<canonical Roman-Hinglish source for this scene>",
  "source_text_sha256": "353c9b2f…",
  "emotion": "pain",
  "speed": 0.92,
  "word_count": 253,
  "estimated_seconds": 116.77,
  "coherence_exception": null
}
```

`role` is `body`, `front_matter`, or `endnote`. Front matter is `narrate: false`.
Chapter endnotes are separate units — they are read plainly, outside the story.

Baseline emotion → speed profiles used during segmentation:

```
baseline 0.95 | suspense 0.88 | pain 0.92 | anger 1.00
sadness  0.85 | excitement 1.08 | reveal 0.82 | whisper 0.80
```

---

## 7. The spoken-script manifest

This is **the most important artifact**. The first time around it stored only emotion/situation
metadata — so when the sandbox was recycled, the actual Devanagari script was gone and had to be
rewritten from scratch. **Never let that happen again.**

`work/humanized-chNN.json`:

```json
{
  "schema_version": 1,
  "chapter": 1,
  "title": "Crimson",
  "engine": "platform-tts",
  "cast": { "narrator": "voice-00" },
  "status": "rendered",
  "text_is_authoritative": true,
  "text_note": "Every line carries its exact spoken Devanagari text. Re-rendering a clip means feeding lines[].text straight to the speech tool with cast[speaker_id] — no re-translation, no re-direction.",
  "coverage_note": "…any deviation from the zero-omission rule, recorded explicitly…",
  "pronunciation_overrides": [
    { "source": "kanpe", "spoken": "कनपटी", "reason": "…" }
  ],
  "lines": [
    {
      "index": 1,
      "speaker_id": "narrator",
      "scene_id": "ch01-s01",
      "source_block_ids": [3, 13],
      "emotion": "Pain, Disoriented",
      "situation": "Cold open. Pure physical agony breaking a dream apart…",
      "text": "<EXACT spoken Devanagari — this is the deliverable>",
      "audio_file": "ch01-01-s01.wav",
      "lead_gap_override_seconds": 0.9
    }
  ]
}
```

**Rules:**

- `text` is mandatory on every line. It is the authoritative spoken script.
- Line 1 must **not** carry `lead_gap_override_seconds` — a chapter never opens on silence.
- `situation` explains *why* the scene is read the way it is. Write it before writing the text;
  this is the user's mandated method (section 3.2) made concrete.
- Record every omission or adaptation in `coverage_note`. Never silently drop content.

---

## 8. Assembly, mastering, QA

### 8.1 Timeline

Each line gets a lead silence, then its audio. Rules in priority order:

1. **Position 0 → gap = 0.0.** Always. Both the emotion pause and any override are bypassed.
2. `lead_gap_override_seconds` if present.
3. Otherwise: `0.45 s` on speaker change, `0.22 s` same speaker, plus the emotion's pause shape.

Values used for Chapter 1: **0.9 s between scenes, 1.6 s before the endnote.**

Other constants:

```
SPEAKER_CHANGE_GAP      0.45 s
SAME_SPEAKER_GAP        0.22 s
INNER_THOUGHT_GAIN_DB  -2.5 dB
PITCH_SEMITONES         very low -2.5 … very high +2.5  (clamp ±3.0)
PACE_SPEED              very slow 0.78 … rapid 1.22     (clamp 0.70–1.30)
```

Assembly **joins pre-rendered clips only** — no re-synthesis, no pitch shifting at this stage.

### 8.2 Mastering chain

Exact FFmpeg filter chain, in this order:

```
acompressor=threshold=0.08:ratio=3:attack=5:release=90:makeup=3
loudnorm=I=-14:TP=-1.5:LRA=11
volume=+1.10dB
alimiter=limit=0.82:level=false
```

> **Trap:** `alimiter` auto-levels to its ceiling by default, silently undoing `loudnorm`.
> **Always pass `level=false`, always keep the limiter LAST, and put the gain trim before it.**

Encode in two passes:

```
master : -ar 48000 -ac 1 -c:a pcm_s24le        →  <stem>-master.wav
deliver: -ar 48000 -ac 1 -c:a libmp3lame -b:a 192k  →  <stem>.mp3
```

### 8.3 QA gate

```
integrated loudness : -15.0 … -13.0 LUFS   (target -14.0)
true peak           : ≤ -1.0 dBTP
```

Chapter 1 shipped at **−14.19 LUFS / −1.87 dBTP**, duration 11:07 — use that as the reference.

A `+1.10 dB` post-gain was needed to land in range; two-pass mastering alone undershot.

---

## 9. Storage — where finished audio goes

**The failure that must not repeat:** `.gitignore` contains
`translations/lord-of-the-mysteries/audiobook/output/`. All working audio was written there, never
committed, and the entire render evaporated when the sandbox was recycled.

**The rule:**

| Kind | Location | Tracked? |
|---|---|---|
| Per-line clips, WAV masters, model weights | `output/` (or any scratch dir) | No — reproducible, disposable |
| **Finished chapter MP3 + render record + QA record** | **a tracked `delivery/` folder** | **Yes — commit before the turn ends** |

Allow-list for the tracked folder: `lotm-chapter-NN.mp3`, `lotm-chapter-NN-render.json`,
`lotm-chapter-NN-qa.json`. No WAV masters (too large, reproducible), no per-line clips.

**Size planning:** 192 kbps mono = **24 KB/s**. One chapter ≈ 16 MB. GitHub rejects any single file
over 100 MB, so individual chapters are never the problem — cumulative repo size is.

- Up to ~60 chapters (~1 GB): committing to the repo is fine.
- Beyond that: use **GitHub Releases** — release assets do not bloat clones.
- **Known limitation:** `uploads.github.com` is **not** on the sandbox network allowlist
  (`api.github.com` works, uploads does not). Release *assets* cannot be uploaded from the agent
  environment — `gh release create` will fail with `EOF` and roll the release back. Create the
  release and link to the in-repo file, or have the user attach assets from their own machine.

---

## 10. Capacity and batch planning

### 10.1 Hard limits

| Limit | Value |
|---|---|
| `generate_speech` calls per turn | **10** (resets each turn) |
| Characters per call | **1500** |

### 10.2 Measured conversion rates

From the shipped Chapter 1 — these are measured, not estimated:

```
4.91 Devanagari characters per source word
→ ~305 source words fit in one 1500-character call
171 words per minute of finished speech
24 KB per second of MP3
```

Largest unit in the repo is 260 words = 1,277 chars = **85 % of the cap**.
**Therefore: 1 narratable unit = exactly 1 speech call.** No scene needs splitting.

### 10.3 The 5 translated chapters

| Chapter | Calls | Status |
|---|---|---|
| 1 | 9 | rendered once, then deleted — **restart here** |
| 2 | 10 | not started |
| 3 | 10 | not started |
| 4 | **11** | not started — **exceeds the 10/turn limit, needs 2 turns** |
| 5 | 10 | not started |
| **Total** | **50** | ≈ 1.5 hours of audio, ~80 MB |

Chapter 4's units cannot be merged — no two adjacent scenes fit under 1500 chars together.

### 10.4 Volume 1 — if the user asks

"Volume 1" is ambiguous; confirm which one before quoting numbers:

| Definition | Chapters | Clips | Batches | Audio | Size |
|---|---|---|---|---|---|
| **"The Clown"** (author's Part One, anime S1) | 1–213 | ~2,130 | ~256 | 48.4 h | 4.18 GB |
| Webnovel catalogue Volume 1 | 1–129 | ~1,290 | ~155 | 29.3 h | 2.53 GB |

Full Book 1 is 1,432 chapters (1,394 main + 38 side stories) ≈ 14,320 clips ≈ 325 hours ≈ 23 GB.

**Always state the real blocker:** only 5 chapters are translated. The other ~208 (or ~1,427) have
no Hindi text at all. Audio cannot be generated from nothing — translation is the bottleneck, not
synthesis.

Batch shape: **1 chapter = 1 batch = 10 clips**, which fits a turn exactly. About 1 chapter in 5
needs 11 clips and spills into a second batch — budget ~20 % overhead.

---

## 11. Traps and hard-won lessons

### 11.1 Content moderation

`generate_speech` **refuses graphic gore.** Scene `ch01-s08` (blocks 74–75: forehead/temple wound,
burn-marked edges, congealed blood, grey-white fluid) was blocked **twice** — the original wording
and a softened rewrite using कनपटी / गहरा ज़ख़्म / ग्रे-सफ़ेद तरल.

**The phrasing that worked** was fully oblique — it implies the injury through reaction instead of
describing tissue:

```
लाल परदे जैसी चाँदनी को रोशनी बनाकर, उन्होंने सर घुमाया और अपने माथे का कोना देखा।
आईने में तस्वीर साफ़ उभरी... और ज़्हो मिंगरुई की साँस वहीं अटक गई।
कनपटी पर जो निशान था... वो किसी भी ज़िंदा इंसान पर नहीं हो सकता था।
एक पल को लगा जैसे वक़्त रुक गया हो। नज़र हटानी चाही... हटी नहीं।
अब सवाल ये नहीं था कि वो कौन हैं। सवाल ये था कि... वो अब भी साँस कैसे ले रहे हैं।
```

**Pattern for any future blocked passage:** keep the narrative function and the placement, drop the
clinical detail, carry the horror through the character's reaction and the question it raises.
Then record the deviation in `coverage_note`. This is the **only** sanctioned exception to the
zero-omission rule, and it must always be documented.

### 11.2 Environment

- **`.venv` does not survive a session.** Rebuild with `python3 -m venv .venv` and install only
  `soundfile`, `numpy`, `pytest`, `ffmpeg-binaries`. Do **not** install `kokoro-onnx` or
  `supertonic` — rejected engines, slow installs.
- `.venv/bin/python` exiting **127** means the venv is missing, not that the script is broken.
  Check `ls -d .venv` before debugging code.
- Run shell commands from the repository root. Relative `.venv` lookups from deep subdirectories fail.

### 11.3 Git

- **The local clone can come back reset to the branch's base commit** while the remote is far
  ahead. Committing on top of that silently orphans remote history.
  Fix: `git fetch origin <branch>` → `git reset --mixed origin/<branch>` (keeps working-tree
  changes) → verify with `git merge-base --is-ancestor origin/<branch> HEAD`.
- Anything under a git-ignored directory is gone at session end. See section 9.

### 11.4 Audio

- Never scan comma-separated pace fragments head-first. Use token bigram-then-unigram lookup over
  the speed table before the synonym table.
- A scene ledger hashes `scene["text"] + "\n"`, not `scene["text"]`.
- Mixing `Path.relative_to` with string paths raises. Normalise first.
- SoundFile cannot infer format from a `.tmp` extension — pass the format explicitly.

---

## 12. Restart checklist

```
[ ]  1. Read sections 2–4. Confirm scope with the user: which chapters, and
        whether they want each chapter delivered as it finishes.
[ ]  2. Rebuild the environment:
            python3 -m venv .venv
            .venv/bin/pip install soundfile numpy pytest ffmpeg-binaries
[ ]  3. Load the canonical source and verify the SHA-256 in section 5.
[ ]  4. Segment the chapter into narratable units (section 6), or recover the
        existing segmentation from Git — see Appendix A.
[ ]  5. Register a narrator voice with add_voice: language "hi", masculine,
        narration. Audition text should come from the actual chapter.
[ ]  6. For EACH scene, in order:
            read it → identify the situation → write the `situation` note
            → write natural Devanagari shaped for that emotion
        Store every one in the manifest BEFORE rendering (section 7).
[ ]  7. Verify every line is under 1500 characters.
[ ]  8. Render: one generate_speech call per line, max 10 per turn.
        Handle moderation refusals per section 11.1.
[ ]  9. Assemble → master → encode (section 8).
[ ] 10. Run the QA gate. Target -14 LUFS ±1, true peak ≤ -1.0 dBTP.
[ ] 11. Copy the MP3 + render record + QA record into the TRACKED delivery
        folder. Commit and push BEFORE the turn ends (section 9).
[ ] 12. Present the MP3 in chat. Report coverage honestly: units rendered /
        total, words, and any adaptation made.
[ ] 13. Ask for approval of voice, pronunciation and emotional delivery
        before starting the next chapter.
```

---

## 13. Chapter 1 reference — the proven plan

Chapter 1 ("Crimson") was produced successfully with the plan below. Reuse it verbatim.

**Cast:** single narrator. Registered as `voice-00` — language `hi`, masculine, narration use case.
(Two character voices were also registered but Chapter 1 is cast entirely to the narrator:
`voice-01` Zhou Mingrui, `voice-02` the fortune-teller.)

**Shipped result:** 9 units, 1,902 words, 11:07, −14.19 LUFS / −1.87 dBTP, 16.0 MB.

### 13.1 Scene map and directing notes

| Scene | Blocks | Emotion | Situation |
|---|---|---|---|
| `ch01-s01` | 3–13 | Pain, Disoriented | Cold open. Pure physical agony breaking a dream apart; the reader should feel the skull-splitting throb before any plot. |
| `ch01-s02` | 14–23 | Panic, then Wry | Fear of dying young slides into office-worker grumbling, then dry self-comfort. Comic relief inside the pain. |
| `ch01-s03` | 24–32 | Suspense, Observational | Careful inventory of an unfamiliar room. Calm cataloguing that breaks on the revolver and the crimson moon. |
| `ch01-s04` | 33–42 | Suspense, Searching | He surveys the room and finally his own reflection. Builds to the realisation that this is not his world. |
| `ch01-s05` | 43–51 | Suspense, Steadying | Transmigration admitted, panic forced down, then Klein Moretti's inherited memories arrive — quieter, almost tender about the dead parents. |
| `ch01-s06` | 52–60 | Reveal, Dread | Family background turns into the Hermes line. The written sentence is the chapter's hinge and must land with space around it. |
| `ch01-s07` | 61–73 | Suspense, Dawning Horror | Logic reasserts itself, then the bloody handprint. He walks toward the mirror knowing what he will find. |
| `ch01-s08` | 74–75 | Horror, Realisation | The mirror finally shows the fatal head injury. The horror must land through Zhou Mingrui's stopped breath and the impossible question it raises, not through clinical description of the wound. |
| `ch01-endnote` | 76 | Calm, Explanatory | Translator endnote on the Lord Ye proverb. Read plainly, clearly outside the story. |

The chapter's hinge line is `ch01-s06`:

> **"सब मर जाएँगे... मुझ सहित।"**

Give it space on both sides. Everything before builds to it; everything after reacts to it.

**Joins:** 0.9 s between scenes, 1.6 s before the endnote, 0.0 s before scene 1.

### 13.2 Pronunciation overrides

| Source | Spoken | Reason |
|---|---|---|
| `kanpe` | कनपटी | Denotes the temple of the head. The earlier rendering काँपे was meaningless. |
| `F**k` | कमबख़्त | Censored expletive rendered as a natural Hindi exclamation of the same force. |
| `Ouch...` | आह... | Natural Hindi pain interjection. |
| `Eh?` | अरे? | Natural Hindi interjection. |
| `Pa!` | धप्! | Natural Hindi impact onomatopoeia. |
| `[1]` | *(silent)* | Footnote reference mark is not prose; the endnote is read separately at the end. |
| `usar` | शहतीरों | Source transliteration is garbled; the canonical English reads "beams". |

**Preserve as-is** (do not translate or transliterate away): Zhou Mingrui, Klein Moretti, Benson,
Melissa, Mr. Franky, Loen Kingdom, Tingen, Awwa County, Northern/Southern Continent, Khoy
University, Hermes, Feysac, Evernight, King George III, Beyonder, Nighthawk, Mr. Fool, Amon,
Audrey, Alger, Azik, and the period vocabulary (copper penny, pence, gas lamp, gas meter, revolver,
cylinder, cartridge shell, transmigration).

---

## 14. Open questions for the user

Carry these forward — none were answered:

1. **Approval of the Chapter 1 read** — voice, pronunciation, and emotional delivery.
2. **Chapter 1's spoken script was rewritten once** (the original was lost with the sandbox).
   If the user previously approved a specific read, confirm the current text matches their
   expectation before scaling to other chapters.
3. **Storage strategy beyond ~60 chapters** — repo vs. GitHub Releases vs. external hosting.
4. **Translation plan** for chapters 6+ — without it, no further audio is possible.

---

## Appendix A — Recovering the deleted work

At the user's request, the audiobook pipeline, the TTS skills, the spec/plan documents, and the
Chapter 1 MP3 were removed from the working tree. **Git history still has all of it.**

| Commit | Contents |
|---|---|
| `844e67b` | **Most useful.** Complete Chapter 1: the MP3, the render/QA records, and `work/humanized-ch01.json` **containing the exact spoken Devanagari text of all 9 lines**. |
| `af5c092` | `publish_delivery()` + the tracked `delivery/` folder convention. |
| `e6911b0` | First Chapter 1 render (8/9 scenes — `ch01-s08` missing). |
| `2e9a726` | Humanized multi-voice read with situational direction. |
| `03ea54e` | Director-script direction layer (`director.py`) and multi-voice demo. |
| `35bd653` | Supertonic audition (rejected engine — reference only). |
| `6e6f0f4` | Kokoro pipeline and pilot (rejected engine — reference only). |

Useful recovery commands:

```bash
# See everything that existed at the high-water mark
git show --stat 844e67b

# Recover the full Chapter 1 spoken script — saves re-translating the whole chapter
git show 844e67b:translations/lord-of-the-mysteries/audiobook/work/humanized-ch01.json

# Recover the scene segmentation for all 5 chapters
git show 844e67b:translations/lord-of-the-mysteries/audiobook/work/scenes.json

# Recover the assembly + mastering implementation
git show 844e67b:translations/lord-of-the-mysteries/audiobook/assemble.py
git show 844e67b:translations/lord-of-the-mysteries/audiobook/qa.py
git show 844e67b:translations/lord-of-the-mysteries/audiobook/director.py

# Recover the Chapter 1 MP3 itself
git show 844e67b:translations/lord-of-the-mysteries/audiobook/delivery/lotm-chapter-01.mp3 > chapter-01.mp3
```

**Recommendation:** before rebuilding anything, run the `humanized-ch01.json` and `scenes.json`
recovery commands. They contain the expensive, hand-crafted work — the approved Devanagari script
and the scene segmentation for all five chapters. Re-deriving either from scratch wastes a lot of
effort for no gain.
