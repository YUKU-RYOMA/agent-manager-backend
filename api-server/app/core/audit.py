from __future__ import annotations

from typing import Any
from uuid import uuid4

from .repositories import repository
from .time import utc_now


def record_activity(
    *, workspace_id: str, task_id: str, activity_type: str, content: dict[str, Any]
) -> dict[str, Any]:
    timestamp = utc_now()
    activity = {
        "id": str(uuid4()),
        "workspace_id": workspace_id,
        "task_id": task_id,
        "type": activity_type,
        "content": content,
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    return repository.create("activities", activity)


def record_tool_call(
    *, workspace_id: str, task_id: str, execution_id: str, tool_name: str,
    input_summary: dict[str, Any], output_summary: Any = None,
    error: str | None = None,
) -> dict[str, Any]:
    timestamp = utc_now()
    call = {
        "id": str(uuid4()),
        "workspace_id": workspace_id,
        "task_id": task_id,
        "execution_id": execution_id,
        "tool_name": tool_name,
        "input_summary": input_summary,
        "output_summary": output_summary,
        "error": error,
        "created_at": timestamp,
    }
    repository.create("execution_tool_calls", call)
    record_activity(
        workspace_id=workspace_id,
        task_id=task_id,
        activity_type="tool.call",
        content={"execution_id": execution_id, "tool_name": tool_name, "error": error},
    )
    return call
