def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "healthy"  # intentionally broken to demonstrate failing CI
    assert "version" in body


def test_index(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.get_json()["service"] == "task-tracker"


def test_list_tasks_empty(client):
    resp = client.get("/api/tasks")
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_create_and_get_task(client):
    resp = client.post("/api/tasks", json={"title": "Write CI", "description": "GitHub Actions"})
    assert resp.status_code == 201
    task = resp.get_json()
    assert task["id"] == 1
    assert task["title"] == "Write CI"
    assert task["done"] is False

    resp = client.get(f"/api/tasks/{task['id']}")
    assert resp.status_code == 200
    assert resp.get_json()["description"] == "GitHub Actions"


def test_create_task_validation(client):
    assert client.post("/api/tasks", json={}).status_code == 400
    assert client.post("/api/tasks", json={"title": "   "}).status_code == 400
    assert client.post("/api/tasks", json={"title": "x", "done": "yes"}).status_code == 400
    assert client.post("/api/tasks", data="not json").status_code == 400


def test_update_task(client):
    client.post("/api/tasks", json={"title": "Dockerize"})
    resp = client.put("/api/tasks/1", json={"done": True})
    assert resp.status_code == 200
    assert resp.get_json()["done"] is True
    assert resp.get_json()["title"] == "Dockerize"


def test_update_missing_task(client):
    assert client.put("/api/tasks/42", json={"done": True}).status_code == 404


def test_delete_task(client):
    client.post("/api/tasks", json={"title": "Temp"})
    assert client.delete("/api/tasks/1").status_code == 204
    assert client.get("/api/tasks/1").status_code == 404
    assert client.delete("/api/tasks/1").status_code == 404


def test_filter_by_done(client):
    client.post("/api/tasks", json={"title": "a", "done": True})
    client.post("/api/tasks", json={"title": "b"})
    assert len(client.get("/api/tasks?done=true").get_json()) == 1
    assert len(client.get("/api/tasks?done=false").get_json()) == 1
    assert client.get("/api/tasks?done=maybe").status_code == 400


def test_unknown_route_returns_json_404(client):
    resp = client.get("/does-not-exist")
    assert resp.status_code == 404
    assert resp.get_json()["error"] == "Not Found"
