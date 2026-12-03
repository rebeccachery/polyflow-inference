from __future__ import annotations

import logging
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from prometheus_client import Histogram
from pydantic import BaseModel

from pfcommon import MODEL_LOADED, configure_logging, instrument

from .backends import ASRBackend, load_backend

SERVICE = "asr"
MODEL_BACKEND = os.getenv("MODEL_BACKEND", "stub")
MODEL_PATH = os.getenv("MODEL_PATH", "/models/faster-whisper-small")
MODEL_VERSION = os.getenv("MODEL_VERSION", "stub-v0")
MODEL_TRACK = os.getenv("MODEL_TRACK", "stable")
THREADS = int(os.getenv("INFERENCE_THREADS", "0"))
MAX_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(25 * 1024 * 1024)))

# Real-time factor: processing seconds / audio seconds. < 1.0 means faster than real time.
RTF = Histogram("pf_asr_real_time_factor", "ASR real-time factor", buckets=(0.1, 0.25, 0.5, 1, 2, 4))

configure_logging(os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger(SERVICE)
state: dict[str, ASRBackend | None] = {"backend": None}


@asynccontextmanager
async def lifespan(_: FastAPI):
    state["backend"] = load_backend(MODEL_BACKEND, MODEL_PATH, THREADS)
    MODEL_LOADED.labels(SERVICE, MODEL_VERSION).set(1)
    log.info("ready backend=%s version=%s track=%s", MODEL_BACKEND, MODEL_VERSION, MODEL_TRACK)
    yield
    MODEL_LOADED.labels(SERVICE, MODEL_VERSION).set(0)
    state["backend"] = None


app = FastAPI(title="polyflow-asr", version="0.1.0", lifespan=lifespan)
instrument(app, SERVICE, lambda: state["backend"] is not None)


class TranscribeResponse(BaseModel):
    text: str
    language: str
    audio_seconds: float
    model_version: str
    track: str


@app.post("/v1/transcribe", response_model=TranscribeResponse)
def transcribe(file: UploadFile = File(...), language: str = Form("ht")) -> TranscribeResponse:
    backend = state["backend"]
    if backend is None:
        raise HTTPException(503, "model not loaded")
    audio = file.file.read(MAX_BYTES + 1)
    if not audio:
        raise HTTPException(422, "empty upload")
    if len(audio) > MAX_BYTES:
        raise HTTPException(413, f"audio exceeds {MAX_BYTES} bytes")
    start = time.perf_counter()
    text, duration = backend.transcribe(audio, language)
    if duration > 0:
        RTF.observe((time.perf_counter() - start) / duration)
    return TranscribeResponse(
        text=text,
        language=language,
        audio_seconds=duration,
        model_version=MODEL_VERSION,
        track=MODEL_TRACK,
    )
