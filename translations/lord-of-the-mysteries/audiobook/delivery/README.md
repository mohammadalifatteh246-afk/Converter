# Delivered audiobook audio

Finished, QA-passed chapter MP3s live here and **are tracked in Git**.

Why this folder exists: `../output/` is ignored by Git and is not preserved
between sessions, so a chapter rendered there is lost as soon as the workspace
is recycled. That already happened once to the Chapter 1 render. Anything the
user is meant to keep must land here.

## What belongs here

- `lotm-chapter-NN.mp3` — mastered 192 kbps mono delivery file
- `lotm-chapter-NN-render.json` — line-by-line cast, emotion, situation, timing
- `lotm-chapter-NN-qa.json` — measured loudness and true peak of that MP3

## What does not belong here

WAV masters, per-line clips, and model files. They are large and fully
reproducible from the manifests in `../work/`.

`assemble.py` copies these files automatically; `--delivery-dir` overrides the
destination.

## Delivery target

`-14.0 LUFS ±1.0` integrated, true peak `<= -1.0 dBTP`, measured on the encoded
MP3 rather than the master.
