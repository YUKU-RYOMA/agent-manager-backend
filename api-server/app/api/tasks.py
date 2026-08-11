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

@router.get('/api/v1/workspaces/{workspace_id}')
def workspace(workspace_id: str):
    return repository.get('workspaces', workspace_id) or new('workspaces', id=workspace_id, name='Workspace')

@router.post('/api/v1/boards')
async def create_board(body: CreateRequest, context: AccessContext = Depends(access_context)):
    ensure_workspace(context, body.workspace_id)
    board = new('boards', workspace_id=body.workspace_id, name=body.name or 'Board', columns=[])
    await emit(body.workspace_id, 'board.created', board['id'], board); return board
@router.get('/api/v1/boards/{board_id}')
def board(board_id: str): return get('boards', board_id)
@router.patch('/api/v1/boards/{board_id}')
async def patch_board(board_id: str, body: PatchRequest):
    b=get('boards',board_id); b.update({k:v for k,v in body.model_dump().items() if v is not None}); b['updated_at']=now(); return b
@router.get('/api/v1/boards/{board_id}/tasks')
def board_tasks(board_id: str): return [t for t in repository.list('tasks') if t.get('board_id') == board_id]

@router.post('/api/v1/tasks')
async def create_task(body: CreateRequest, context: AccessContext = Depends(access_context)):
    ensure_workspace(context, body.workspace_id)
    task=new('tasks', workspace_id=body.workspace_id, board_id=body.board_id, title=body.title or 'Untitled', description=body.description, column_id=body.column_id, status='todo')
    await emit(body.workspace_id,'task.created',task['id'],task); return task
@router.get('/api/v1/tasks/{task_id}')
def task(task_id: str): return get('tasks',task_id)
@router.patch('/api/v1/tasks/{task_id}')
async def patch_task(task_id: str, body: PatchRequest):
    t=get('tasks',task_id); t.update({k:v for k,v in body.model_dump().items() if v is not None}); t['updated_at']=now(); await emit(t['workspace_id'],'task.updated',task_id,t); return t
@router.post('/api/v1/tasks/{task_id}/move')
async def move_task(task_id: str, body: CreateRequest):
    t=get('tasks',task_id); t['column_id']=body.column_id; t['updated_at']=now(); await emit(t['workspace_id'],'task.moved',task_id,t); return t
