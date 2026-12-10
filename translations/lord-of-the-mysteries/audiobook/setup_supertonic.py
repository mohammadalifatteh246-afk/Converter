"""Fetch and verify the pinned local Supertonic 3 INT8 model mirror.

The official model hub was unreachable from the sandbox. This script uses the
complete GitHub mirror at the pinned commit below, adapts the SDK's expected
filenames, verifies every copied byte, and keeps all assets under ignored
``output/models/supertonic-3/``.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "output" / "models" / "supertonic-3"
REPO = "https://github.com/matesola/bookitca-voice.git"
COMMIT = "65c49575c7d84432472af35de0951811d6bd475f"

_ONNX = {
    "duration_predictor.int8.onnx": "c3eb91414d5ff8a7a239b7fe9e34e7e2bf8a8140d8375ffb14718b1c639325db",
    "text_encoder.int8.onnx": "c7befd5ea8c3119769e8a6c1486c4edc6a3bc8365c67621c881bbb774b9902ff",
    "vector_estimator.int8.onnx": "20cd86fa5c6effedfda0e7cffe5b0569ca401c440a0c3a1d72bf39286c0db3fd",
    "vocoder.int8.onnx": "e923d60f53f95eb1ce235f1dc33ec56d9c057823c96fa6f8acf98f32b0da6152",
}
_CONFIG = {
    "tts.json": "42078d3aef1cd43ab43021f3c54f47d2d75ceb4e75f627f118890128b06a0d09",
    "unicode_indexer.json": "9bf7346e43883a81f8645c81224f786d43c5b57f3641f6e7671a7d6c493cb24f",
}
_STYLES = {
    "F1.json": "bbdec6ee00231c2c742ad05483df5334cab3b52fda3ba38e6a07059c4563dbc2",
    "F2.json": "7c722c6a72707b1a77f035d67f0d1351ba187738e06f7683e8c72b1df3477fc6",
    "F3.json": "12f6ef2573baa2defa1128069cb59f203e3ab67c92af77b42df8a0e3a2f7c6ab",
    "F4.json": "c2fa764c1225a76dfc3e2c73e8aa4f70d9ee48793860eb34c295fff01c2e032b",
    "F5.json": "45966e73316415626cf41a7d1c6f3b4c70dbc1ba2bee5c1978ef0ce33244fc8d",
    "M1.json": "e35604687f5d23694b8e91593a93eec0e4eca6c0b02bb8ed69139ab2ea6b0a5b",
    "M2.json": "b76cbf62bac707c710cf0ae5aba5e31eea1a6339a9734bfae33ab98499534a50",
    "M3.json": "ea1ac35ccb91b0d7ecad533a2fbd0eec10c91513d8951e3b25fbba99954e159b",
    "M4.json": "ca8eefad4fcd989c9379032ff3e50738adc547eeb5e221b82593a6d7b3bac303",
    "M5.json": "dd22b92740314321f8ae11c5e87f8dd60d060f15dd3a632b5adf77f471f77af2",
}
_LICENSE_SHA256 = "0d944a9110fed9a9602d60e0423a272903e7bd21ab060490774efc77c2275e9f"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verify(path: Path, expected: str) -> None:
    actual = sha256(path)
    if actual != expected:
        raise RuntimeError(f"SHA-256 mismatch for {path}: expected {expected}, got {actual}")


def _already_installed() -> bool:
    checks = {
        DEST / "onnx" / f"{name.removesuffix('.int8.onnx')}.onnx": digest
        for name, digest in _ONNX.items()
    }
    checks.update({DEST / "onnx" / name: digest for name, digest in _CONFIG.items()})
    checks.update({DEST / "voice_styles" / name: digest for name, digest in _STYLES.items()})
    checks[DEST / "OPENRAIL-M-LICENSE.txt"] = _LICENSE_SHA256
    try:
        for path, digest in checks.items():
            _verify(path, digest)
    except (FileNotFoundError, RuntimeError):
        return False
    return True


def main() -> int:
    if _already_installed():
        print(f"Supertonic model already verified at {DEST}")
        return 0

    DEST.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".supertonic-", dir=DEST.parent) as temporary:
        clone = Path(temporary) / "mirror"
        subprocess.run(
            ["git", "clone", "--quiet", "--no-checkout", REPO, str(clone)],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(clone), "checkout", "--quiet", COMMIT], check=True
        )
        observed = subprocess.check_output(
            ["git", "-C", str(clone), "rev-parse", "HEAD"], text=True
        ).strip()
        if observed != COMMIT:
            raise RuntimeError(f"mirror commit mismatch: expected {COMMIT}, got {observed}")

        staging = Path(temporary) / "staging"
        (staging / "onnx").mkdir(parents=True)
        (staging / "voice_styles").mkdir()
        for name, digest in _ONNX.items():
            source = clone / name
            _verify(source, digest)
            target = staging / "onnx" / f"{name.removesuffix('.int8.onnx')}.onnx"
            shutil.copy2(source, target)
        for name, digest in _CONFIG.items():
            source = clone / name
            _verify(source, digest)
            shutil.copy2(source, staging / "onnx" / name)
        for name, digest in _STYLES.items():
            source = clone / "voice_styles" / name
            _verify(source, digest)
            shutil.copy2(source, staging / "voice_styles" / name)
        _verify(clone / "LICENSE", _LICENSE_SHA256)
        shutil.copy2(clone / "LICENSE", staging / "OPENRAIL-M-LICENSE.txt")
        (staging / "SOURCE.json").write_text(
            f'{{\n  "repo": "{REPO}",\n  "commit": "{COMMIT}",\n'
            '  "model_license": "OpenRAIL-M",\n'
            '  "sdk": "supertonic 1.3.1",\n'
            '  "filename_adaptation": "*.int8.onnx renamed to *.onnx for SDK compatibility"\n}\n',
            encoding="utf-8",
        )
        if DEST.exists():
            shutil.rmtree(DEST)
        shutil.move(str(staging), str(DEST))

    print(f"Installed verified Supertonic 3 model at {DEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
