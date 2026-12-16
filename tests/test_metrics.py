def test_metrics_endpoint(client):
    client.get("/health")
    client.get("/api/tasks/999")
    resp = client.get("/metrics")
    assert resp.status_code == 200
    text = resp.get_data(as_text=True)
    assert "http_requests_total" in text
    assert "http_request_duration_seconds_bucket" in text
    assert 'endpoint="/health"' in text
    assert 'status="404"' in text
    assert "tasks_total" in text
