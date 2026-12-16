"""Flask application factory and REST API routes."""

from __future__ import annotations

import logging
import os
import time
from typing import Any

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from app import __version__
from app.metrics import init_metrics
from app.storage import TaskStorage

START_TIME = time.time()


def _validate(payload: Any, partial: bool = False) -> tuple[dict[str, Any], str | None]:
    if not isinstance(payload, dict):
        return {}, "Request body must be a JSON object"
    data: dict[str, Any] = {}
    if "title" in payload or not partial:
        title = payload.get("title")
        if not isinstance(title, str) or not title.strip():
            return {}, "Field 'title' is required and must be a non-empty string"
        if len(title) > 200:
            return {}, "Field 'title' must be at most 200 characters"
        data["title"] = title.strip()
    if "description" in payload:
        if not isinstance(payload["description"], str):
            return {}, "Field 'description' must be a string"
        data["description"] = payload["description"]
    if "done" in payload:
        if not isinstance(payload["done"], bool):
            return {}, "Field 'done' must be a boolean"
        data["done"] = payload["done"]
    return data, None


def create_app(config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        APP_ENV=os.getenv("APP_ENV", "dev"),
        APP_VERSION=os.getenv("APP_VERSION", __version__),
    )
    if config:
        app.config.update(config)

    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    storage = TaskStorage()
    app.extensions["storage"] = storage
    init_metrics(app, app.config["APP_VERSION"])

    @app.errorhandler(HTTPException)
    def handle_http_error(err: HTTPException):
        return jsonify(error=err.name, message=err.description), err.code

    @app.get("/")
    def index():
        return jsonify(
            service="task-tracker",
            version=app.config["APP_VERSION"],
            endpoints=["/health", "/api/tasks", "/api/tasks/<id>", "/metrics"],
        )

    @app.get("/health")
    def health():
        return jsonify(
            status="ok",
            version=app.config["APP_VERSION"],
            uptime_seconds=round(time.time() - START_TIME, 2),
        )

    @app.get("/api/tasks")
    def list_tasks():
        done_param = request.args.get("done")
        done = None
        if done_param is not None:
            if done_param.lower() not in {"true", "false"}:
                return jsonify(error="Bad Request", message="'done' must be true or false"), 400
            done = done_param.lower() == "true"
        return jsonify([t.to_dict() for t in storage.list(done)])

    @app.post("/api/tasks")
    def create_task():
        data, error = _validate(request.get_json(silent=True))
        if error:
            return jsonify(error="Bad Request", message=error), 400
        task = storage.create(**data)
        app.logger.info("Task created id=%s", task.id)
        return jsonify(task.to_dict()), 201

    @app.get("/api/tasks/<int:task_id>")
    def get_task(task_id: int):
        task = storage.get(task_id)
        if task is None:
            return jsonify(error="Not Found", message=f"Task {task_id} not found"), 404
        return jsonify(task.to_dict())

    @app.put("/api/tasks/<int:task_id>")
    def update_task(task_id: int):
        data, error = _validate(request.get_json(silent=True), partial=True)
        if error:
            return jsonify(error="Bad Request", message=error), 400
        task = storage.update(task_id, **data)
        if task is None:
            return jsonify(error="Not Found", message=f"Task {task_id} not found"), 404
        return jsonify(task.to_dict())

    @app.delete("/api/tasks/<int:task_id>")
    def delete_task(task_id: int):
        if not storage.delete(task_id):
            return jsonify(error="Not Found", message=f"Task {task_id} not found"), 404
        return "", 204

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=os.getenv("APP_HOST", "0.0.0.0"), port=int(os.getenv("APP_PORT", "8000")))  # noqa: S104
