# Local engine provenance and limits

> **Rejected pilot history:** the user rejected all six outputs. These notes preserve provenance only; the active candidate is Supertonic 3.

## Synthesis

- Model: Kokoro-82M v1.0 INT8 ONNX
- Model license: Apache-2.0
- Runtime: `kokoro-onnx 0.6.1`, MIT
- Model file: `kokoro-v1.0.int8.onnx`
- SHA-256: `6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb`
- Voice bank: `voices-v1.0.bin`
- SHA-256: `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`
- Verified mirror commit: `c6a92c48119c554e94d269c6f578e111fcd8aba2`
- Upstream project: <https://github.com/thewh1teagle/kokoro-onnx>

## Roman-Hinglish preprocessing

- Model: AI4Bharat IndicXlit Hindi INT8 ONNX
- License: MIT
- Export source: <https://github.com/parikshitpanchal/language_transliteration>
- Source commit: `34972985155e0b2028da0dc431abaa7d030bf572`
- Upstream project: <https://github.com/AI4Bharat/IndicXlit>

The decoder is deterministic greedy ONNX inference. Raw transliteration is not production-ready for every name or colloquial spelling; difficult phrases require source-scoped overrides and audition.

## Supported controls

The selected graph supports text, voice, speed, and language selection. It does not expose custom SSML, emotion tags, direct pitch/volume controls, or word-boundary timestamps. Records must state these limits rather than inventing metadata.

## Resource observations

The six-file pilot rendered on 2 CPU threads in about 123 seconds with approximately 1.31 GiB maximum RSS. Model files occupy about 121 MiB; the Python environment is large because optional phonemizer dependencies pulled Torch/CUDA packages. Keep generated models and audio under ignored `output/`.
