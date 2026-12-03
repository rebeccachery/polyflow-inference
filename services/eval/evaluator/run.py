"""Evaluate a deployed translate service against a reference set.

Runs as a Kubernetes CronJob (scheduled quality tracking) and as a one-off Job
during canary rollouts:  exit code != 0 means "do not promote".

    python -m evaluator.run --target-url http://polyflow-translate-canary:8000 --min-chrf 35
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path

import httpx

from .metrics import chrf, percentile

log = logging.getLogger("eval")
DEFAULT_DATASET = Path(__file__).resolve().parent.parent / "data" / "sample_eng_hat.jsonl"

SCHEMA = """
CREATE TABLE IF NOT EXISTS eval_runs (
  id            BIGSERIAL PRIMARY KEY,
  ran_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
  task          TEXT NOT NULL,
  target_url    TEXT NOT NULL,
  model_version TEXT,
  track         TEXT,
  dataset       TEXT NOT NULL,
  n             INT NOT NULL,
  failures      INT NOT NULL,
  chrf          DOUBLE PRECISION,
  p50_ms        DOUBLE PRECISION,
  p95_ms        DOUBLE PRECISION
);
"""


def load_dataset(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def evaluate_translation(target_url: str, rows: list[dict], timeout: float = 30.0) -> dict:
    hyps, refs, latencies = [], [], []
    failures, model_version, track = 0, None, None
    with httpx.Client(base_url=target_url, timeout=timeout) as client:
        for row in rows:
            t0 = time.perf_counter()
            try:
                r = client.post(
                    "/v1/translate",
                    json={
                        "text": row["source"],
                        "source_lang": row.get("source_lang", "eng_Latn"),
                        "target_lang": row.get("target_lang", "hat_Latn"),
                    },
                )
                r.raise_for_status()
            except httpx.HTTPError as exc:
                failures += 1
                log.warning("request failed id=%s err=%s", row.get("id"), exc)
                continue
            latencies.append((time.perf_counter() - t0) * 1000)
            body = r.json()
            model_version, track = body.get("model_version"), body.get("track")
            hyps.append(body["translation"])
            refs.append(row["reference"])
    return {
        "task": "translate",
        "target_url": target_url,
        "model_version": model_version,
        "track": track,
        "n": len(rows),
        "failures": failures,
        "chrf": round(chrf(hyps, refs), 2),
        "p50_ms": round(percentile(latencies, 50), 1),
        "p95_ms": round(percentile(latencies, 95), 1),
    }


def write_result(database_url: str, result: dict) -> None:
    import psycopg

    cols = list(result.keys())
    with psycopg.connect(database_url) as conn, conn.cursor() as cur:
        cur.execute(SCHEMA)
        cur.execute(
            f"INSERT INTO eval_runs ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))})",
            [result[c] for c in cols],
        )


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target-url", default=os.getenv("TARGET_URL", "http://localhost:8001"))
    p.add_argument("--dataset", type=Path, default=Path(os.getenv("DATASET", DEFAULT_DATASET)))
    p.add_argument("--min-chrf", type=float, default=float(os.getenv("MIN_CHRF", "0")))
    p.add_argument("--max-failure-rate", type=float, default=float(os.getenv("MAX_FAILURE_RATE", "0.05")))
    args = p.parse_args(argv)

    rows = load_dataset(args.dataset)
    result = evaluate_translation(args.target_url, rows)
    result["dataset"] = args.dataset.name
    print(json.dumps(result))

    if db := os.getenv("DATABASE_URL"):
        write_result(db, result)
        log.info("result written to postgres")

    if result["n"] and result["failures"] / result["n"] > args.max_failure_rate:
        log.error("failure rate above %.0f%%", args.max_failure_rate * 100)
        return 3
    if result["chrf"] < args.min_chrf:
        log.error("chrF %.2f below gate %.2f", result["chrf"], args.min_chrf)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
