# Converter

**Converter** is a unified AI Agent Skills repository for **high-precision translation, transcription (any language), book formatting, novel writing, strategic planning, systematic bug finding, and media production**.

---

## Strict & Compulsory Rules

See [AGENTS.md](./AGENTS.md), [GEMINI.md](./GEMINI.md), and [.agent/rules/compulsory-skills.md](./.agent/rules/compulsory-skills.md):

1. **Compulsory Brainstorming:** Every agent MUST invoke `skills/brainstorming/SKILL.md` before replying to any question or conversation.
2. **Compulsory 6-Skill Pipeline for Translation & Transcription:** Whenever a task involves **translation** or **transcription** (any language), the agent MUST compulsorily use all 6 skills:
   - `skills/brainstorming/SKILL.md`
   - `skills/bug-finding/SKILL.md`
   - `skills/strategy/SKILL.md`
   - `skills/transcription-and-translation/SKILL.md`
   - `skills/book-formatting-chapter-structure/SKILL.md`
   - `skills/novel-writer/SKILL.md`

---

## All 12 Skills (`skills/`)

### Core Conversion, Writing & Strategy Skills (6)
| Skill | Path | Purpose |
|---|---|---|
| **Brainstorming** | `skills/brainstorming/` | Socratic inquiry, requirement alignment, and design exploration before any reply or action |
| **Bug Finding** | `skills/bug-finding/` | Systematic debugging, root-cause isolation, and error/continuity verification |
| **Strategy** | `skills/strategy/` | High-level strategic planning, architecture, and execution roadmaps |
| **Transcription & Translation** | `skills/transcription-and-translation/` | Multi-language book/text translation and speech-to-text transcription |
| **Book Formatting & Chapter Structure** | `skills/book-formatting-chapter-structure/` | Chapter architecture, book blueprints, formatting, and revision passes |
| **Novel Writer** | `skills/novel-writer/` | Long-form fiction studio, narrative voice, character consistency, and storytelling |

### Media & Production Skills (6, Migrated from Arena-agent)
| Skill | Path | Purpose |
|---|---|---|
| **YouTube Director** | `skills/youtube-director/` | End-to-end storyboard & retention orchestration |
| **Storytelling & Retention** | `skills/storytelling-and-retention/` | Audience retention arcs and emotional pacing |
| **BeyondSumi Visual Engine** | `skills/beyondsumi-visual-engine/` | Sumi-e & SVG visual frame generation |
| **Audio Synthesis & Mastering** | `skills/audio-synthesis-and-mastering/` | Procedural audio & -14 LUFS mastering |
| **LMArena Agent Bridge** | `skills/lmarena-agent-bridge/` | Dual-mode LMArena / GitHub Shared Bus bridge |
| **Video Editing & Assembly** | `skills/video-editing-and-assembly/` | Frame-by-frame assembly, captions, and packaging |
