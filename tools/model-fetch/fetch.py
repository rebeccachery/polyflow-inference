"""Populate the shared model volume. Idempotent: skips models already present.

Runs as a Kubernetes Job (Helm post-install/upgrade hook) that mounts the
RWX model PVC at /models. Serving pods mount the same PVC read-only.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

log = logging.getLogger("model-fetch")


def fetch_nllb(out: Path, hf_name: str) -> None:
    if (out / "model.bin").exists():
        log.info("nllb already present at %s", out)
        return
    from ctranslate2.converters import TransformersConverter
    from transformers import AutoTokenizer

    log.info("converting %s -> %s (int8)", hf_name, out)
    TransformersConverter(hf_name).convert(str(out), quantization="int8", force=True)
    AutoTokenizer.from_pretrained(hf_name).save_pretrained(out)


def fetch_whisper(out: Path, hf_repo: str) -> None:
    if (out / "model.bin").exists():
        log.info("whisper already present at %s", out)
        return
    from huggingface_hub import snapshot_download

    log.info("downloading %s -> %s", hf_repo, out)
    snapshot_download(hf_repo, local_dir=str(out))


def main() -> None:
    logging.basicConfig(level="INFO", format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path("/models"))
    p.add_argument("--nllb", default="facebook/nllb-200-distilled-600M")
    p.add_argument("--whisper", default="Systran/faster-whisper-small")
    p.add_argument("--only", choices=["nllb", "whisper"], default=None)
    a = p.parse_args()
    if a.only in (None, "nllb"):
        fetch_nllb(a.root / "nllb-200-distilled-600M-ct2", a.nllb)
    if a.only in (None, "whisper"):
        fetch_whisper(a.root / "faster-whisper-small", a.whisper)
    log.info("done")


if __name__ == "__main__":
    main()
