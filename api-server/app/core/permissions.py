from __future__ import annotations

from dataclasses import dataclass

from fastapi import Header, HTTPException


@dataclass(frozen=True)
class AccessContext:
    workspace_id: str | None = None
    capabilities: frozenset[str] = frozenset()


def access_context(
    x_workspace_id: str | None = Header(default=None),
    x_capabilities: str | None = Header(default=None),
) -> AccessContext:
    capabilities = frozenset(
        item.strip() for item in (x_capabilities or "").split(",") if item.strip()
    )
    return AccessContext(workspace_id=x_workspace_id, capabilities=capabilities)


def ensure_workspace(context: AccessContext, workspace_id: str) -> None:
    if context.workspace_id is not None and context.workspace_id != workspace_id:
        raise HTTPException(403, "Workspace access denied")


def require_capability(context: AccessContext, capability: str) -> None:
    if context.capabilities and capability not in context.capabilities:
        raise HTTPException(403, f"Capability required: {capability}")
