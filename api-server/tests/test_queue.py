from app.core.queue import MemoryQueue
from app.core.queue import queue as execution_queue
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_memory_queue_preserves_execution_job_payload():
    queue = MemoryQueue()
    job = {"execution_id": "exec-1", "task_id": "task-1", "agent_id": "agent-1", "input": {"x": 1}}

    assert queue.enqueue(job) == "exec-1"
    assert queue.pop() == job
    assert queue.pop() is None


def test_execution_creation_enqueues_worker_job():
    while execution_queue.pop() is not None:
        pass

    task = client.post(
        "/api/v1/tasks",
        json={"workspace_id": "ws-queue", "title": "Queued task"},
    )
    execution = client.post(
        f"/api/v1/tasks/{task.json()['id']}/executions",
        json={"workspace_id": "ws-queue", "input": {"prompt": "run"}},
    )
    job = execution_queue.pop()

    assert execution.status_code == 200
    assert job["execution_id"] == execution.json()["id"]
    assert job["task_id"] == task.json()["id"]
