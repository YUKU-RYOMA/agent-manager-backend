from __future__ import annotations

from typing import Final

from fastapi import HTTPException

ExecutionStatus: Final = {
    "queued",
    "running",
    "waiting_for_approval",
    "completed",
    "failed",
    "cancelled",
}

AllowedTransitions: Final = {
    "queued": {"running", "cancelled"},
    "running": {"waiting_for_approval", "completed", "failed", "cancelled"},
    "waiting_for_approval": {"running", "cancelled"},
    "completed": set(),
    "failed": set(),
    "cancelled": set(),
}


def transition(execution: dict, status: str, now: str) -> dict:
    current = execution.get("status")
    if status not in ExecutionStatus:
        raise HTTPException(422, f"Unknown execution status: {status}")
    if current == status:
        return execution
    if status not in AllowedTransitions.get(current, set()):
        raise HTTPException(409, f"Invalid execution transition: {current} -> {status}")

    execution["status"] = status
    execution["updated_at"] = now
    if status == "running":
        execution.setdefault("started_at", now)
    if status in {"completed", "failed", "cancelled"}:
        execution["finished_at"] = now
    return execution
