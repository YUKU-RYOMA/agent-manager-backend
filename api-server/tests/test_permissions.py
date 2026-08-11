import pytest
from fastapi import HTTPException

from app.core.permissions import AccessContext, ensure_workspace, require_capability


def test_workspace_context_rejects_cross_workspace_access():
    with pytest.raises(HTTPException) as error:
        ensure_workspace(AccessContext(workspace_id="ws-a"), "ws-b")

    assert error.value.status_code == 403


def test_capability_context_rejects_missing_capability():
    with pytest.raises(HTTPException) as error:
        require_capability(AccessContext(capabilities=frozenset({"read_web"})), "write_repository")

    assert error.value.status_code == 403
