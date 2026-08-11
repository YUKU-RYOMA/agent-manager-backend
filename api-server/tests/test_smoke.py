import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.main import app


client = TestClient(app)


def test_app_imports_and_exposes_openapi():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/tasks" in paths
    assert "/api/v1/agents" in paths
    assert "/api/v1/tasks/{task_id}/executions" in paths


def test_workspace_board_and_task_flow():
    workspace = client.get("/api/v1/workspaces/ws-1")
    assert workspace.status_code == 200
    assert workspace.json()["id"] == "ws-1"

    board = client.post(
        "/api/v1/boards",
        json={"workspace_id": "ws-1", "name": "Main"},
    )
    assert board.status_code == 200

    task = client.post(
        "/api/v1/tasks",
        json={
            "workspace_id": "ws-1",
            "board_id": board.json()["id"],
            "title": "Smoke test task",
        },
    )
    assert task.status_code == 200
    assert task.json()["workspace_id"] == "ws-1"


def test_agent_and_execution_routes_are_callable():
    agent = client.post(
        "/api/v1/agents",
        json={"workspace_id": "ws-1", "name": "Test agent"},
    )
    assert agent.status_code == 200

    task = client.post(
        "/api/v1/tasks",
        json={"workspace_id": "ws-1", "title": "Execution task"},
    )
    execution = client.post(
        f"/api/v1/tasks/{task.json()['id']}/executions",
        json={"workspace_id": "ws-1", "agent_id": agent.json()["id"]},
    )
    assert execution.status_code == 200
    assert execution.json()["status"] == "queued"
