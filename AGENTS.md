# Converter Agent Rules (STRICT & COMPULSORY)

> **CRITICAL DIRECTIVE:** These rules are **NON-NEGOTIABLE** and apply to every agent, assistant, or model (including Arena, Antigravity, Claude Code, Codex, and Gemini) operating in this repository.

---

## 1. Compulsory Brainstorming Rule (ALL Conversations)

**YOU MUST ALWAYS USE THE BRAINSTORMING SKILL (`skills/brainstorming/SKILL.md`) BEFORE REPLYING TO ANY QUESTION, PROMPT, OR CONVERSATION.**

- Never skip brainstorming, even for simple questions or quick tasks.
- Always analyze intent, edge cases, hidden assumptions, and approach options using `skills/brainstorming/SKILL.md` before forming your final response.

---

## 2. Compulsory 6-Skill Pipeline for Translation & Transcription Tasks

Whenever the user requests **ANY translation or transcription task** (in any language — text, audio, video, book, chapter, or novel), you **MUST COMPULSORILY** invoke and apply **ALL 6** of the following skills in coordination:

1. **Brainstorming:** `skills/brainstorming/SKILL.md` — Clarify target audience, tone, language nuances, and creative direction before starting.
2. **Bug Finding:** `skills/bug-finding/SKILL.md` — Hunt down and eliminate translation errors, mistranslations, continuity breaks, formatting bugs, missing segments, and encoding issues.
3. **Strategy:** `skills/strategy/SKILL.md` — Plan the end-to-end execution strategy, chunking, glossary consistency, and quality gates.
4. **Transcription & Translation (Any Language):** `skills/transcription-and-translation/SKILL.md` (and `references/speech-to-text-transcription.md` when transcribing speech/audio/video) — Perform accurate, context-aware transcription and translation across any language.
5. **Book Formatting & Chapter Structure:** `skills/book-formatting-chapter-structure/SKILL.md` — Enforce clean book layout, chapter hierarchy, headings, pacing, and publication-ready formatting.
6. **Novel Writer:** `skills/novel-writer/SKILL.md` — Preserve literary voice, narrative flow, character consistency, dialogue naturalness, and storytelling polish.

**Failure to apply all 6 skills on a translation or transcription task is a rule violation.**

---

## 3. Repository Skills Directory (`skills/`)

All 12 skills live together in `skills/`:
- **Core & Literary / Conversion Skills (6):**
  - `skills/brainstorming/`
  - `skills/bug-finding/`
  - `skills/strategy/`
  - `skills/transcription-and-translation/`
  - `skills/book-formatting-chapter-structure/`
  - `skills/novel-writer/`
- **Media & Automation Skills (6, migrated from Arena-agent):**
  - `skills/youtube-director/`
  - `skills/storytelling-and-retention/`
  - `skills/beyondsumi-visual-engine/`
  - `skills/audio-synthesis-and-mastering/`
  - `skills/lmarena-agent-bridge/`
  - `skills/video-editing-and-assembly/`
