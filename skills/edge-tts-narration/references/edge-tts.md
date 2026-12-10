# Edge-TTS interface reference

This reference reflects the approved `edge-tts>=7.2,<8` route. Confirm the installed version and live catalog before production; upstream behavior can change.

## Python

```python
import edge_tts

communicate = edge_tts.Communicate(
    text=scene_text,
    voice="en-IN-PrabhatNeural",
    rate="-4%",
    pitch="-2Hz",
    volume="+0%",
)

with open(output_path, "wb") as audio_file:
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_file.write(chunk["data"])
        elif chunk["type"] in {"WordBoundary", "SentenceBoundary"}:
            boundaries.append(chunk)
```

Use the actual event payload exposed by the installed version and preserve it in the boundary ledger. Do not assume every release emits both boundary types. Boundary metadata supplements, but does not replace, source-coverage and listening checks.

## CLI

```bash
edge-tts --list-voices
edge-tts \
  --voice en-IN-PrabhatNeural \
  --text "$SCENE_TEXT" \
  --rate=-4% \
  --pitch=-2Hz \
  --volume=+0% \
  --write-media scene.mp3
```

Use an explicit sign for rate and pitch adjustments. The repository renderer should normally be used instead of ad hoc CLI calls so provenance and atomic writes are consistent.

## Approved voices

| Role | Voice | Status |
| --- | --- | --- |
| Primary Indian-male Hinglish candidate | `en-IN-PrabhatNeural` | Pilot required |
| Hindi comparison candidate | `hi-IN-MadhurNeural` | Pilot required |

Roman-script Hinglish pronunciation must be judged from actual pilot audio. A locale tag does not guarantee correct pronunciation of canonical names, mixed Hindi/English wording, or mantras.

## Unsupported and prohibited

- Custom SSML, `<speak>`, `<prosody>`, `<break>`, `<emphasis>`, and emotion/style tags.
- Invented pause markers, breath tokens, or bracket directions in canonical text.
- Offline assumptions: Edge synthesis requires network access to Microsoft's service.
- Unapproved fallback engines or voices.

## Operational notes

- Split synthesis at reviewed scene boundaries rather than sending an entire chapter as one request.
- Preserve canonical text exactly in the source ledger. Any pronunciation respelling is a separate `source_text`/`spoken_text` override tied to a block ID and reason.
- Capture WordBoundary metadata when available; validate it against the requested scene and report unsupported or missing metadata.
- A transient failure may be retried once unchanged. Keep failed takes; do not overwrite evidence.
