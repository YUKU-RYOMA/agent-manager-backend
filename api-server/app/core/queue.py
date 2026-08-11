from __future__ import annotations

from collections import deque
from typing import Any, Protocol


class QueueClient(Protocol):
    def enqueue(self, job: dict[str, Any]) -> str: ...


class MemoryQueue:
    """Development queue adapter; replaceable with Redis/Celery later."""

    def __init__(self) -> None:
        self.jobs: deque[dict[str, Any]] = deque()

    def enqueue(self, job: dict[str, Any]) -> str:
        self.jobs.append(job)
        return job["execution_id"]

    def pop(self) -> dict[str, Any] | None:
        return self.jobs.popleft() if self.jobs else None


queue: QueueClient = MemoryQueue()
