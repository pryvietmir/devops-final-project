"""Prometheus instrumentation for the Flask application."""

from __future__ import annotations

import time

from flask import Flask, Response, g, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    Info,
    generate_latest,
)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.0005, 0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests currently being processed",
)
TASKS_TOTAL = Gauge("tasks_total", "Number of tasks stored in the service")
APP_INFO = Info("app", "Application information")

EXCLUDED_PATHS = {"/metrics"}


def init_metrics(app: Flask, version: str) -> None:
    APP_INFO.info({"version": version, "env": app.config.get("APP_ENV", "dev")})

    @app.before_request
    def _start_timer() -> None:
        if request.path in EXCLUDED_PATHS:
            return
        g.start_time = time.perf_counter()
        REQUESTS_IN_PROGRESS.inc()

    @app.after_request
    def _record(response: Response) -> Response:
        if request.path in EXCLUDED_PATHS or "start_time" not in g:
            return response
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        elapsed = time.perf_counter() - g.start_time
        REQUEST_LATENCY.labels(request.method, endpoint).observe(elapsed)
        REQUEST_COUNT.labels(request.method, endpoint, str(response.status_code)).inc()
        REQUESTS_IN_PROGRESS.dec()
        return response

    @app.route("/metrics")
    def metrics() -> Response:
        TASKS_TOTAL.set(app.extensions["storage"].count())
        return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
