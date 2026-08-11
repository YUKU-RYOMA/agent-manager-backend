from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_validation_errors_use_common_error_shape():
    response = client.post(
        "/api/v1/mcp-connections",
        json={"workspace_id": "ws-contract", "name": "Broken", "transport": "invalid"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_idempotency_is_scoped_to_task():
    task_a = client.post("/api/v1/tasks", json={"workspace_id": "ws-contract", "title": "A"}).json()
    task_b = client.post("/api/v1/tasks", json={"workspace_id": "ws-contract", "title": "B"}).json()
    headers = {"Idempotency-Key": "same-key"}

    body = {"workspace_id": "ws-contract"}
    first = client.post(f"/api/v1/tasks/{task_a['id']}/executions", json=body, headers=headers)
    duplicate = client.post(f"/api/v1/tasks/{task_a['id']}/executions", json=body, headers=headers)
    other_task = client.post(f"/api/v1/tasks/{task_b['id']}/executions", json=body, headers=headers)

    assert first.json()["id"] == duplicate.json()["id"]
    assert other_task.json()["id"] != first.json()["id"]
