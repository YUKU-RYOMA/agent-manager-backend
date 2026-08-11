from app.core.audit import record_activity, record_tool_call
from app.core.repositories import repository


def test_tool_call_is_recorded_and_creates_activity():
    call = record_tool_call(
        workspace_id="ws-audit",
        task_id="task-audit",
        execution_id="exec-audit",
        tool_name="read_web",
        input_summary={"query": "example"},
        output_summary={"count": 1},
    )

    assert repository.get("execution_tool_calls", call["id"])["execution_id"] == "exec-audit"
    activities = [a for a in repository.list("activities") if a["task_id"] == "task-audit"]
    assert activities[-1]["type"] == "tool.call"


def test_execution_activity_records_minimal_metadata():
    activity = record_activity(
        workspace_id="ws-audit",
        task_id="task-audit",
        activity_type="execution.queued",
        content={"execution_id": "exec-audit"},
    )

    assert activity["content"] == {"execution_id": "exec-audit"}
