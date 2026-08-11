from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from typing import Any, AsyncIterator
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from ..core.store import events
from ..core.repositories import repository
from ..core.time import utc_now
from ..core.realtime import publish
from ..schemas.common import CreateRequest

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

@router.get('/api/v1/tasks/{task_id}/activities')
def activities(task_id: str): return [a for a in repository.list('activities') if a['task_id']==task_id]
@router.post('/api/v1/tasks/{task_id}/activities')
async def add_activity(task_id: str, body: CreateRequest):
    t=get('tasks',task_id); a=new('activities',workspace_id=t['workspace_id'],task_id=task_id,type=body.name or 'note',content=body.input); await emit(t['workspace_id'],'activity.created',a['id'],a); return a
@router.get('/api/v1/workspaces/{workspace_id}/inbox')
def inbox(workspace_id: str): return [i for i in repository.list('inbox_items') if i['workspace_id']==workspace_id]
@router.post('/api/v1/inbox/{item_id}/{action}')
def inbox_action(item_id: str, action: str):
    if action not in ('approve','reject'): raise HTTPException(404,'Unknown action')
    i=get('inbox_items',item_id); i['status']=action; return i
