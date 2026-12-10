#!/usr/bin/env python3
"""Fetch and verify the small local Kokoro + IndicXlit model files.

The model files are generated assets and stay under the ignored output/models
directory. The Kokoro bytes are mirrored in a GitHub repository because the
upstream release-asset host is not reachable from the execution sandbox; the
mirror is accepted only when its SHA-256 matches the published upstream file.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL_DIR = ROOT / "output" / "models"

KOKORO_SOURCE = {
    "repo": "https://github.com/Ismaelbarrosbr/Ismael-kokoro-tts.git",
    "commit": "c6a92c48119c554e94d269c6f578e111fcd8aba2",
    "files": {
        "kokoro/kokoro-v1.0.int8.onnx": (
            "kokoro-v1.0.int8.onnx",
            "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
        ),
        "kokoro/voices-v1.0.bin": (
            "voices-v1.0.bin",
            "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
        ),
    },
    "upstream": {
        "model": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx",
        "voices": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin",
        "model_license": "Apache-2.0 (Kokoro-82M)",
        "runtime_license": "MIT (kokoro-onnx)",
    },
}

XLIT_SOURCE = {
    "repo": "https://github.com/parikshitpanchal/language_transliteration.git",
    "commit": "34972985155e0b2028da0dc431abaa7d030bf572",
    "files": {
        "onnx_models/hi/decoder.int8.onnx": (
            "decoder.int8.onnx",
            "4569aae6a8eeee5a7c4e725b190492bbb4f1642f412d774e2bfaef37f04e03f8",
        ),
        "onnx_models/hi/encoder.int8.onnx": (
            "encoder.int8.onnx",
            "9fbde82e1c6269fdf5aa49e109aee2181ab15ca1d2742f4c85bed5155e335cdf",
        ),
        "onnx_models/hi/model_config.json": (
            "model_config.json",
            "10f4e8b7ceea38c773c5e2cfefedbfce3f321d388c2d1c25dcc266ed4c3bbbde",
        ),
        "onnx_models/hi/src_vocab.json": (
            "src_vocab.json",
            "77a8b1679f5b997c9e4582281918f1ab8b86607e5627951f7d7c9de037565660",
        ),
        "onnx_models/hi/tgt_vocab.json": (
            "tgt_vocab.json",
            "8e966333b4891626f8f0d896fb4a2eca54a26d2c8db761add038c64b20efeae8",
        ),
    },
    "upstream": {
        "project": "https://github.com/AI4Bharat/IndicXlit",
        "license": "MIT (AI4Bharat IndicXlit code and models)",
    },
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_commit(repo: str, commit: str, destination: Path) -> None:
    subprocess.run(["git", "init", "-q", str(destination)], check=True)
    subprocess.run(
        ["git", "-C", str(destination), "remote", "add", "origin", repo], check=True
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(destination),
            "fetch",
            "--depth",
            "1",
            "origin",
            commit,
        ],
        check=True,
    )
    subprocess.run(
        ["git", "-C", str(destination), "checkout", "-q", "--detach", "FETCH_HEAD"],
        check=True,
    )
    observed = subprocess.run(
        ["git", "-C", str(destination), "rev-parse", "HEAD"],
        check=True,
        text=True,
        capture_output=True,
    ).stdout.strip()
    if observed != commit:
        raise RuntimeError(f"commit mismatch for {repo}: expected {commit}, got {observed}")


def copy_verified(source_root: Path, spec: dict, destination: Path) -> list[dict]:
    destination.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    for relative, (filename, expected_hash) in spec["files"].items():
        source = source_root / relative
        if not source.is_file():
            raise FileNotFoundError(source)
        observed_hash = sha256(source)
        if observed_hash != expected_hash:
            raise RuntimeError(
                f"hash mismatch for {relative}: expected {expected_hash}, got {observed_hash}"
            )
        target = destination / filename
        shutil.copy2(source, target)
        if sha256(target) != expected_hash:
            raise RuntimeError(f"copied file failed hash verification: {target}")
        records.append(
            {
                "file": filename,
                "bytes": target.stat().st_size,
                "sha256": expected_hash,
            }
        )
    return records


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR)
    parser.add_argument("--keep-temp", action="store_true")
    args = parser.parse_args()
    model_dir = args.model_dir.resolve()

    with tempfile.TemporaryDirectory(prefix="converter-local-tts-") as temp:
        temp_root = Path(temp)
        kokoro_repo = temp_root / "kokoro-mirror"
        xlit_repo = temp_root / "indicxlit"
        fetch_commit(KOKORO_SOURCE["repo"], KOKORO_SOURCE["commit"], kokoro_repo)
        fetch_commit(XLIT_SOURCE["repo"], XLIT_SOURCE["commit"], xlit_repo)
        kokoro_records = copy_verified(kokoro_repo, KOKORO_SOURCE, model_dir)
        xlit_records = copy_verified(
            xlit_repo, XLIT_SOURCE, model_dir / "indicxlit-hi"
        )

    print(f"Verified {len(kokoro_records) + len(xlit_records)} model files in {model_dir}")
    for record in kokoro_records + xlit_records:
        print(f"  {record['file']}: {record['bytes']} bytes {record['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
