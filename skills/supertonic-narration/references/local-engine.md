# Local Supertonic engine provenance and limits

## Synthesis

- SDK: `supertonic 1.3.1` (MIT)
- Model: Supertonic 3 INT8 ONNX (OpenRAIL-M)
- Mirror: <https://github.com/matesola/bookitca-voice>
- Pinned commit: `65c49575c7d84432472af35de0951811d6bd475f`
- Setup: `.venv/bin/python translations/lord-of-the-mysteries/audiobook/setup_supertonic.py`
- Installed directory: `translations/lord-of-the-mysteries/audiobook/output/models/supertonic-3/`

The mirror filenames end in `.int8.onnx`; setup verifies their bytes and renames them to the SDK-expected `duration_predictor.onnx`, `text_encoder.onnx`, `vector_estimator.onnx`, and `vocoder.onnx`. Configs, all ten F/M voice styles, the license, and source receipt are copied under the same verified directory.

Key model SHA-256 values:

| SDK file | SHA-256 |
| --- | --- |
| `duration_predictor.onnx` | `c3eb91414d5ff8a7a239b7fe9e34e7e2bf8a8140d8375ffb14718b1c639325db` |
| `text_encoder.onnx` | `c7befd5ea8c3119769e8a6c1486c4edc6a3bc8365c67621c881bbb774b9902ff` |
| `vector_estimator.onnx` | `20cd86fa5c6effedfda0e7cffe5b0569ca401c440a0c3a1d72bf39286c0db3fd` |
| `vocoder.onnx` | `e923d60f53f95eb1ce235f1dc33ec56d9c057823c96fa6f8acf98f32b0da6152` |

The complete verified file list is recorded in `work/environment.json` and `output/pilot-supertonic/pilot-render.json`.

## Language and voices

- Hindi language code: `hi`
- English language code: `en`
- Male presets: `M1`–`M5`
- Output: 44.1 kHz mono before mastering

The active pilot uses native Devanagari candidate text. It does not use the rejected Roman-Hinglish IndicXlit preprocessing path. The canonical English mantra remains verbatim and is synthesized as a separate `en` segment.

## Supported controls

Documented SDK controls: text, voice style, language, speed, sampling steps, maximum chunk length, silence duration, and `<laugh>`, `<breath>`, `<sigh>` expression tags. The pilot uses only `<breath>`.

Not exposed or not claimed: direct emotion selection, pitch, volume, arbitrary SSML, custom voice cloning, and word-boundary timestamps. Emotional delivery must be judged by listening; punctuation, speed, and documented tags are not proof of a particular emotion.

## Resource observations

The five-voice pilot rendered on two CPU threads in about 170 seconds. The initial model-load/smoke process peaked at about 349 MiB RSS. Keep models and generated media under ignored `output/`.
