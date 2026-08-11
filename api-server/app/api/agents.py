from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from typing import Any, AsyncIterator
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from ..core.store import events
from ..core.repositories import repository
from ..core.time import utc_now
from ..core.realtime import publish
from ..schemas.common import CreateRequest, PatchRequest
from ..schemas.mcp import MCPConnectionPatch, MCPConnectionRequest
from ..core.permissions import AccessContext, access_context, ensure_workspace

router = APIRouter()
subscribers: dict[str, list[asyncio.Queue]] = defaultdict(list)

def now() -> str: return utc_now()
def new(kind: str, **data: Any) -> dict[str, Any]:
    item = {"id": str(uuid4()), "created_at": now(), "updated_at": now(), **data}
    repository.create(kind, item)
    return item
async def emit(workspace_id: str, event_type: str, entity_id: str, payload: Any = None):
    event = {"event_id": str(uuid4()), "event_type": event_type, "workspace_id": workspace_id, "entity_id": entity_id, "occurred_at": now(), "payload": payload}
    await publish(event)
    return event
def get(kind: str, ident: str):
    obj = repository.get(kind, ident)
    if not obj: raise HTTPException(404, f"{kind[:-1].capitalize()} not found")
    return obj

class CreateRequest(BaseModel):
    workspace_id: str
    name: str | None = None
    title: str | None = None
    description: str | None = None
    board_id: str | None = None
    agent_id: str | None = None
    column_id: str | None = None
    instructions: str | None = None
    capabilities: list[str] = Field(default_factory=list)
    transport: str | None = None
    endpoint: str | None = None
    command: str | None = None
    input: dict[str, Any] = Field(default_factory=dict)

class PatchRequest(BaseModel):
    name: str | None = None; title: str | None = None; description: str | None = None
    status: str | None = None; paused: bool | None = None; column_id: str | None = None

@router.post('/api/v1/agents')
async def create_agent(body: CreateRequest, context: AccessContext = Depends(access_context)):
    ensure_workspace(context, body.workspace_id)
    a=new('agents', workspace_id=body.workspace_id, name=body.name or 'Agent', instructions=body.instructions, capabilities=body.capabilities, paused=False); await emit(body.workspace_id,'agent.created',a['id'],a); return a
@router.get('/api/v1/workspaces/{workspace_id}/agents')
def agents(workspace_id: str): return [a for a in repository.list('agents') if a['workspace_id']==workspace_id]
@router.patch('/api/v1/agents/{agent_id}')
def patch_agent(agent_id: str, body: PatchRequest):
    a=get('agents',agent_id); a.update({k:v for k,v in body.model_dump().items() if v is not None}); return a
@router.post('/api/v1/agents/{agent_id}/pause')
def pause_agent(agent_id: str): a=get('agents',agent_id); a['paused']=True; return a

@router.get('/api/v1/workspaces/{workspace_id}/mcp-connections')
def mcp_connections(workspace_id: str):
    return [c for c in repository.list('mcp_connections') if c['workspace_id'] == workspace_id]

@router.post('/api/v1/mcp-connections')
async def create_mcp_connection(body: MCPConnectionRequest, context: AccessContext = Depends(access_context)):
    ensure_workspace(context, body.workspace_id)
    connection = new('mcp_connections', workspace_id=body.workspace_id,
                     name=body.name or 'MCP connection', transport=body.transport,
                     endpoint=body.endpoint, command=body.command,
                     capabilities=body.capabilities, status='untested')
    await emit(body.workspace_id, 'mcp_connection.created', connection['id'], connection)
    return connection

@router.patch('/api/v1/mcp-connections/{connection_id}')
def patch_mcp_connection(connection_id: str, body: MCPConnectionPatch):
    connection = get('mcp_connections', connection_id)
    connection.update({k: v for k, v in body.model_dump().items() if v is not None})
    connection['updated_at'] = now()
    return connection

@router.post('/api/v1/mcp-connections/{connection_id}/test')
def test_mcp_connection(connection_id: str):
    connection = get('mcp_connections', connection_id)
    if connection['transport'] == 'stdio' and not connection.get('command'):
        connection['status'] = 'invalid'
    elif connection['transport'] in {'sse', 'streamable_http'} and not connection.get('endpoint'):
        connection['status'] = 'invalid'
    else:
        connection['status'] = 'configured'
    connection['tested_at'] = now()
    return {
        'connection_id': connection_id,
        'status': connection['status'],
        'transport': connection['transport'],
        'tested_at': connection['tested_at'],
    }
