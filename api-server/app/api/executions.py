from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from typing import Any, AsyncIterator
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from ..core.store import store, events
from ..core.time import utc_now
from ..schemas.common import CreateRequest

router = APIRouter()
subscribers: dict[str, list[asyncio.Queue]] = defaultdict(list)

def now() -> str: return utc_now()
def new(kind: str, **data: Any) -> dict[str, Any]:
    item = {"id": str(uuid4()), "created_at": now(), "updated_at": now(), **data}
    store[kind][item["id"]] = item
    return item
async def emit(workspace_id: str, event_type: str, entity_id: str, payload: Any = None):
    event = {"event_id": str(uuid4()), "event_type": event_type, "workspace_id": workspace_id, "entity_id": entity_id, "occurred_at": now(), "payload": payload}
    events[workspace_id].append(event)
    return event
def get(kind: str, ident: str):
    obj = store[kind].get(ident)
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

@router.post('/api/v1/tasks/{task_id}/executions')
async def execution(task_id: str, body: CreateRequest, request: Request):
    t=get('tasks',task_id); key=request.headers.get('Idempotency-Key')
    for e in store['executions'].values():
        if key and e.get('idempotency_key')==key: return e
    e=new('executions',workspace_id=t['workspace_id'],task_id=task_id,agent_id=body.agent_id,status='queued',idempotency_key=key, input=body.input)
    await emit(t['workspace_id'],'execution.queued',e['id'],e); return e
@router.get('/api/v1/executions/{execution_id}')
def execution_get(execution_id: str): return get('executions',execution_id)
@router.get('/api/v1/tasks/{task_id}/executions')
def task_executions(task_id: str): return [e for e in store['executions'].values() if e['task_id']==task_id]
@router.post('/api/v1/executions/{execution_id}/cancel')
async def cancel(execution_id: str):
    e=get('executions',execution_id)
    if e['status'] in ('completed', 'failed', 'cancelled'):
        raise HTTPException(409, 'Execution is already finished')
    e['status']='cancelled'; e['finished_at']=now()
    await emit(e['workspace_id'], 'execution.cancelled', execution_id, e)
    return e
@router.post('/api/v1/executions/{execution_id}/retry')
async def retry(execution_id: str):
    original=get('executions',execution_id)
    if original['status'] not in ('failed', 'cancelled'):
        raise HTTPException(409, 'Only failed or cancelled executions can be retried')
    e=new('executions', workspace_id=original['workspace_id'], task_id=original['task_id'],
          agent_id=original.get('agent_id'), status='queued', idempotency_key=None,
          retry_of=execution_id, input=original.get('input', {}))
    await emit(e['workspace_id'], 'execution.queued', e['id'], e)
    return e
