# Director script grammar and control tables

## Grammar

```
**[N - Narrator]**
[Emotion: Calm, Observational | Pitch: Mid-Low | Pace: Moderate]
Two or three sentences of exact canonical text.

[Emotion: Suspense, Settling | Pitch: Low | Pace: Slow]
The next two or three sentences, same speaker, new direction.

**[F - Fortune-teller]**
[Emotion: Hushed, Inviting | Pitch: Mid-Low | Pace: Slow]
“Exact dialogue, quotation marks included,”

**[M - Zhou Mingrui (Inner Thought)]**
[Emotion: Smug, Guarded | Pitch: Mid-Low | Pace: Fast]
Exact interior line.
```

- Surrounding `**` is optional. Markdown headings and `>` notes are ignored.
- A speaker tag stays in force until the next speaker tag.
- A direction line stays in force until the next direction line.
- Text before any speaker tag and direction is an error.
- `[cite: 1]` style artifacts are removed without touching any word.

## Pitch to semitones

| Pitch | Shift |
| --- | ---: |
| Very Low | -2.50 st |
| Low | -1.50 st |
| Mid-Low | -0.75 st |
| Mid | 0.00 st |
| Mid-High | +0.75 st |
| High | +1.50 st |
| Very High | +2.50 st |

Shifts are clamped to ±3 semitones. Beyond that a resampling shift stops
sounding like the same human.

## Pace to engine speed

| Pace | Speed |
| --- | ---: |
| Very Slow | 0.78 |
| Slow | 0.86 |
| Moderate | 0.95 |
| Fast | 1.08 |
| Very Fast | 1.15 |
| Rapid | 1.22 |

Speed is clamped to 0.70–1.30. Shorthand maps on top: `Steady`/`Flat`/`Firm`/
`Loud` → Moderate, `Emphasized`/`Deliberate` → Slow, `Theatrical` → Very Slow,
`Sharp`/`Bouncy`/`Accelerating`/`Urgent` → Fast, `Frantic`/`Breathless` → Very
Fast. In `Loud and Fast`, `Fast` wins, because `Loud` is loudness, not pace.

## Emotion offsets

Recognised keywords add small deltas on top of Pitch and Pace: speed delta,
semitone delta, extra lead silence, and whether a documented `<breath>` is
appropriate. Examples: `dread` slows and darkens with a long lead pause,
`rage` speeds up and lifts, `sadness` slows and drops, `reveal` adds the pause
before the line lands. Unknown emotion words are allowed and simply add no
offset — only Pitch and Pace are strict.

## Inner thought treatment

Level -2.5 dB, pitch -0.5 st, speed -0.03, low-pass at 7.2 kHz. The goal is
"closer and more private", not an effect.

## Gaps

0.45 s lead on a speaker change, 0.22 s on a direction change within one
speaker, 0 s before the first line, plus any emotion lead. Silence is a
directed value in the ledger, never an accident of concatenation.

## Gates before rendering

1. Canonical payload hash and scene hash match the ledger.
2. Script word sequence equals the canonical scene word sequence exactly.
3. Every directed line has exactly one spoken rendering in the sidecar.
4. Spoken sidecar declares the canonical scene hash it was written against.
