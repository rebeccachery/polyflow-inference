"""Speech-to-text backends.

`stub`            - deterministic, no weights.
`faster-whisper`  - CTranslate2 Whisper (int8, CPU). Weights on the model PVC.
"""

from __future__ import annotations

import io
import logging
from typing import Protocol

log = logging.getLogger(__name__)


class ASRBackend(Protocol):
    def transcribe(self, audio: bytes, language: str) -> tuple[str, float]: ...


class StubBackend:
    def transcribe(self, audio: bytes, language: str) -> tuple[str, float]:
        return f"[stub:{language}] {len(audio)} bytes", 0.0


class FasterWhisperBackend:
    def __init__(self, model_path: str, threads: int = 0) -> None:
        from faster_whisper import WhisperModel

        log.info("loading faster-whisper model from %s", model_path)
        self.model = WhisperModel(model_path, device="cpu", compute_type="int8", cpu_threads=threads)

    def transcribe(self, audio: bytes, language: str) -> tuple[str, float]:
        segments, info = self.model.transcribe(
            io.BytesIO(audio), language=language, beam_size=1, vad_filter=True
        )
        text = " ".join(s.text.strip() for s in segments)
        return text, float(info.duration)


def load_backend(kind: str, model_path: str, threads: int = 0) -> ASRBackend:
    if kind == "stub":
        return StubBackend()
    if kind == "faster-whisper":
        return FasterWhisperBackend(model_path, threads)
    raise ValueError(f"unknown MODEL_BACKEND={kind!r}")
