# Attribution and license

## Adapted source

- Project: `fredfortier/ai-audiobook-generator`
- Revision: `8e074847118a7c23fed562a251beb49e0ed7c3b7`
- Source URL: https://github.com/fredfortier/ai-audiobook-generator
- License: MIT

Adapted material includes the source-exact adaptation and rendering workflow, source/hash/span lineage, audition-before-render gate, pronunciation review, seed/request-scoped recovery, progressive quality review, native-sample assembly, chapter metadata, and encoded-delivery verification patterns. The quality-review reference also draws from `skills/chatterbox/references/quality-review.md` at the same revision.

## Adaptations

This repository replaced the upstream English Chatterbox runtime with a user-authorized local route after Edge-TTS proved unreachable. The first local route, Kokoro + IndicXlit, produced six pilot clips that the user explicitly rejected. The active candidate is now Supertonic 3 with native Devanagari Hindi audition text and a separately tagged English mantra segment. The workflow retains the canonical Docs payload/tab gate, source-scoped pronunciation review, explicit user approval before full production, project loudness/output targets, and chapter-plus-combined WAV/MP3 delivery. Upstream model-specific controls and M4B-only assumptions are not carried into this workflow.

## MIT License

Copyright (c) 2026 Frederic Fortier

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
