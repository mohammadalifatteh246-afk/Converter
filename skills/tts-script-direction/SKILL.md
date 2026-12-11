---
name: tts-script-direction
description: Turn a raw Hinglish chapter into an emotion-mapped, speaker-tagged TTS director script and compile it into controls the local engine actually has. Use for casting, per-line emotion/pitch/pace direction, inner-thought treatment, and the zero-omission gate before any audiobook render.
---

# TTS script direction

A director script is the layer between canonical prose and a text-to-speech
engine. It records **who speaks**, **what they feel**, and **how fast and how
low** each short block is read — then a compiler turns that into parameters the
engine really supports. Direction is never passed to the model as free text.

Implementation: `translations/lord-of-the-mysteries/audiobook/director.py`
(parser, gates, control compiler) and `render_directed.py` (synthesis).

## The four rules

1. **Analyse subtext first.** Read the scene before tagging. Label the real
   emotion, including masks: `Fake Casual, Hiding Fear` beats `Casual`. The
   narrator is a performer too; its tone shifts with the scene.
2. **Tag every block with a speaker.** `[N - Narrator]`, `[M - Name]`,
   `[F - Name]`. Add `(Inner Thought)` for interior monologue and a
   parenthetical alias such as `(Maa)` or `(Echo)` where the novel uses one.
3. **Shift direction every 2–3 sentences** with
   `[Emotion: ... | Pitch: ... | Pace: ...]`. A whole paragraph on one setting
   is what makes synthetic narration sound flat.
4. **Zero word omission.** Never summarise, shorten, reorder, or drop a line.
   The compiler re-checks the script against the canonical payload word by word
   and refuses to render on any mismatch.

## Honest control mapping

The engine has no emotion knob, so emotion is produced by controls that exist:

| Script field | Real control |
| --- | --- |
| Speaker tag | cast voice style (`M1`–`M5`, `F1`–`F5`) |
| `Pace` | native engine `speed` |
| `Pitch` | post-synthesis semitone shift (FFmpeg `asetrate`/`aresample`/`atempo`) |
| `Emotion` | small speed/pitch offsets, lead silence, optional documented `<breath>` |
| `(Inner Thought)` | lower level, slight darkening, gentle low-pass |
| Blank between speakers | directed lead silence, longer on a speaker change |

Never claim emotion tokens, SSML, volume automation, or word-boundary
timestamps. Record in the render ledger that direct emotion control is `false`.

## Vocabulary

- **Pitch:** `Very Low`, `Low`, `Mid-Low`, `Mid`, `Mid-High`, `High`, `Very High`.
- **Pace:** `Very Slow`, `Slow`, `Moderate`, `Fast`, `Very Fast`, `Rapid`.
- Director shorthand (`Flat`, `Steady`, `Sharp`, `Bouncy`, `Loud and Fast`,
  `Theatrical`, `Accelerating`, `Emphasized`, …) resolves onto that vocabulary;
  a real pace word always wins over a loudness word. Anything unrecognised is a
  hard error, never a silent default.
- `[cite: n]` research artifacts are stripped before synthesis.

## Workflow

1. Write the script in canonical Roman script, one speaker tag per block.
2. Run the zero-omission gate against the canonical scene text.
3. Keep the spoken Devanagari rendering in a sidecar file with its own hash;
   canonical text stays untouched.
4. Compile the plan, review the per-line table, then render.
5. Render an undirected single-voice baseline of the same scene and A/B it.
6. Master, encode, remeasure the encoded file, and obtain listening approval
   before any full-chapter render.

See [references/format.md](references/format.md) for the grammar and tables.
