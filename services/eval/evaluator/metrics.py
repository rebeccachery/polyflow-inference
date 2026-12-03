from __future__ import annotations

import math

import jiwer
import sacrebleu


def chrf(hypotheses: list[str], references: list[str]) -> float:
    """Corpus chrF (0-100). Character-level, robust for morphologically rich / low-resource text."""
    if not hypotheses:
        return 0.0
    return float(sacrebleu.corpus_chrf(hypotheses, [references]).score)


def wer(hypotheses: list[str], references: list[str]) -> float:
    """Word error rate (0 = perfect). Used for ASR."""
    if not hypotheses:
        return 1.0
    return float(jiwer.wer(references, hypotheses))


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = max(0, math.ceil(p / 100 * len(ordered)) - 1)
    return ordered[k]
