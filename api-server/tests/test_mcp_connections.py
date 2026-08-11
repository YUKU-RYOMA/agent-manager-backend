from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_stdio_mcp_connection_requires_command():
    response = client.post(
        "/api/v1/mcp-connections",
        json={"workspace_id": "ws-mcp", "name": "Local", "transport": "stdio"},
    )

    assert response.status_code == 422


def test_mcp_connection_can_be_tested_after_valid_configuration():
    response = client.post(
        "/api/v1/mcp-connections",
        json={
            "workspace_id": "ws-mcp",
            "name": "Local",
            "transport": "stdio",
            "command": "mcp-server",
        },
    )
    assert response.status_code == 200

    result = client.post(f"/api/v1/mcp-connections/{response.json()['id']}/test")
    assert result.status_code == 200
    assert result.json()["status"] == "configured"
