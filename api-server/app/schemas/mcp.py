from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, model_validator

MCPTransport = Literal["stdio", "sse", "streamable_http"]


class MCPConnectionRequest(BaseModel):
    workspace_id: str
    name: str
    transport: MCPTransport
    endpoint: str | None = None
    command: str | None = None
    capabilities: list[str] = []

    @model_validator(mode="after")
    def validate_transport_config(self):
        if self.transport == "stdio" and not self.command:
            raise ValueError("stdio transport requires command")
        if self.transport in {"sse", "streamable_http"} and not self.endpoint:
            raise ValueError(f"{self.transport} transport requires endpoint")
        if self.endpoint and self.command:
            raise ValueError("endpoint and command cannot be used together")
        return self


class MCPConnectionPatch(BaseModel):
    name: str | None = None
    transport: MCPTransport | None = None
    endpoint: str | None = None
    command: str | None = None
    capabilities: list[str] | None = None
