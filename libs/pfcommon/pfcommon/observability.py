"""Health probes, Prometheus metrics and JSON logging shared by every service.

Kubernetes contract:
  /healthz  -> liveness: process is up (never checks dependencies)
  /readyz   -> readiness/startup: model loaded and able to serve
  /metrics  -> Prometheus scrape target
"""

from __future__ import annotations

import json
import logging
import sys
import time
from collections.abc import Callable

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

_PROBE_PATHS = {"/healthz", "/readyz", "/metrics"}

REQUESTS = Counter(
    "pf_requests_total", "HTTP requests", ["service", "route", "method", "status"]
)
LATENCY = Histogram(
    "pf_request_duration_seconds",
    "HTTP request latency",
    ["service", "route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30),
)
IN_FLIGHT = Gauge("pf_requests_in_flight", "Requests currently being served", ["service"])
MODEL_LOADED = Gauge("pf_model_loaded", "1 when the model is loaded", ["service", "model_version"])


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)


def instrument(app: FastAPI, service: str, is_ready: Callable[[], bool]) -> None:
    """Attach probes, /metrics and a latency/traffic middleware to a FastAPI app."""

    @app.middleware("http")
    async def _metrics_middleware(request: Request, call_next):
        if request.url.path in _PROBE_PATHS:
            return await call_next(request)
        start = time.perf_counter()
        status = 500
        IN_FLIGHT.labels(service).inc()
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            IN_FLIGHT.labels(service).dec()
            route = getattr(request.scope.get("route"), "path", "unmatched")
            REQUESTS.labels(service, route, request.method, str(status)).inc()
            LATENCY.labels(service, route).observe(time.perf_counter() - start)

    @app.get("/healthz", include_in_schema=False)
    def healthz():
        return {"status": "ok"}

    @app.get("/readyz", include_in_schema=False)
    def readyz():
        if is_ready():
            return {"status": "ready"}
        return JSONResponse({"status": "loading"}, status_code=503)

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
