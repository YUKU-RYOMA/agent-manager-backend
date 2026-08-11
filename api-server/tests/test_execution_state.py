import pytest
from fastapi import HTTPException

from app.core.execution_state import transition


def test_execution_can_move_from_queued_to_running_and_complete():
    execution = {"status": "queued"}

    transition(execution, "running", "2026-08-11T00:00:00+00:00")
    transition(execution, "completed", "2026-08-11T00:01:00+00:00")

    assert execution["status"] == "completed"
    assert execution["started_at"] == "2026-08-11T00:00:00+00:00"
    assert execution["finished_at"] == "2026-08-11T00:01:00+00:00"


def test_execution_rejects_transition_from_completed():
    with pytest.raises(HTTPException) as error:
        transition({"status": "completed"}, "running", "2026-08-11T00:00:00+00:00")

    assert error.value.status_code == 409


def test_execution_rejects_unknown_status():
    with pytest.raises(HTTPException) as error:
        transition({"status": "queued"}, "unknown", "2026-08-11T00:00:00+00:00")

    assert error.value.status_code == 422
