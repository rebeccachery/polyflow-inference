"""Translation backends.

`stub`  - deterministic, no weights; used in CI, docker compose and kind.
`ct2`   - NLLB-200 converted to CTranslate2 (int8, CPU). Weights live on the
          model PVC, populated by tools/model-fetch.
"""

from __future__ import annotations

import logging
from typing import Protocol

log = logging.getLogger(__name__)

SUPPORTED_LANGS = {"eng_Latn", "hat_Latn", "fra_Latn", "spa_Latn"}


class TranslationBackend(Protocol):
    def translate(self, text: str, source_lang: str, target_lang: str) -> str: ...


class StubBackend:
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        return f"[{source_lang}->{target_lang}] {text}"


class CT2Backend:
    def __init__(self, model_path: str, threads: int = 0) -> None:
        import ctranslate2
        import transformers

        log.info("loading CTranslate2 model from %s", model_path)
        self.translator = ctranslate2.Translator(
            model_path, device="cpu", compute_type="int8", intra_threads=threads
        )
        # tools/model-fetch saves the tokenizer next to the converted weights
        self.tokenizer = transformers.AutoTokenizer.from_pretrained(model_path)

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        self.tokenizer.src_lang = source_lang
        tokens = self.tokenizer.convert_ids_to_tokens(self.tokenizer.encode(text))
        result = self.translator.translate_batch(
            [tokens], target_prefix=[[target_lang]], beam_size=2, max_decoding_length=512
        )
        target = result[0].hypotheses[0][1:]  # drop the language token
        return self.tokenizer.decode(
            self.tokenizer.convert_tokens_to_ids(target), skip_special_tokens=True
        )


def load_backend(kind: str, model_path: str, threads: int = 0) -> TranslationBackend:
    if kind == "stub":
        return StubBackend()
    if kind == "ct2":
        return CT2Backend(model_path, threads)
    raise ValueError(f"unknown MODEL_BACKEND={kind!r}")
