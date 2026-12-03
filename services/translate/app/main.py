from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from pfcommon import MODEL_LOADED, configure_logging, instrument

from .backends import SUPPORTED_LANGS, TranslationBackend, load_backend

SERVICE = "translate"
MODEL_BACKEND = os.getenv("MODEL_BACKEND", "stub")
MODEL_PATH = os.getenv("MODEL_PATH", "/models/nllb-200-distilled-600M-ct2")
MODEL_VERSION = os.getenv("MODEL_VERSION", "stub-v0")
MODEL_TRACK = os.getenv("MODEL_TRACK", "stable")
THREADS = int(os.getenv("INFERENCE_THREADS", "0"))

configure_logging(os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger(SERVICE)
state: dict[str, TranslationBackend | None] = {"backend": None}


@asynccontextmanager
async def lifespan(_: FastAPI):
    state["backend"] = load_backend(MODEL_BACKEND, MODEL_PATH, THREADS)
    MODEL_LOADED.labels(SERVICE, MODEL_VERSION).set(1)
    log.info("ready backend=%s version=%s track=%s", MODEL_BACKEND, MODEL_VERSION, MODEL_TRACK)
    yield
    MODEL_LOADED.labels(SERVICE, MODEL_VERSION).set(0)
    state["backend"] = None


app = FastAPI(title="polyflow-translate", version="0.1.0", lifespan=lifespan)
instrument(app, SERVICE, lambda: state["backend"] is not None)


class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    source_lang: str = "eng_Latn"
    target_lang: str = "hat_Latn"


class TranslateResponse(BaseModel):
    translation: str
    model_version: str
    track: str


@app.post("/v1/translate", response_model=TranslateResponse)
def translate(req: TranslateRequest) -> TranslateResponse:
    # sync def -> runs in FastAPI's threadpool, so CPU-bound inference doesn't block the loop
    backend = state["backend"]
    if backend is None:
        raise HTTPException(503, "model not loaded")
    for lang in (req.source_lang, req.target_lang):
        if lang not in SUPPORTED_LANGS:
            raise HTTPException(422, f"unsupported language {lang!r}")
    out = backend.translate(req.text, req.source_lang, req.target_lang)
    return TranslateResponse(translation=out, model_version=MODEL_VERSION, track=MODEL_TRACK)
