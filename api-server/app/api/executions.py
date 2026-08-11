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
from ..core.queue import queue
from ..core.permissions import AccessContext, access_context, ensure_workspace
from ..core.audit import record_activity
from ..schemas.common import CreateRequest
from ..core.execution_state import transition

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

@router.post('/api/v1/tasks/{task_id}/executions')
async def execution(task_id: str, body: CreateRequest, request: Request, context: AccessContext = Depends(access_context)):
    t=get('tasks',task_id); key=request.headers.get('Idempotency-Key')
    ensure_workspace(context, t['workspace_id'])
    for e in repository.list('executions'):
        if (
            key
            and e.get('idempotency_key') == key
            and e.get('workspace_id') == t['workspace_id']
            and e.get('task_id') == task_id
        ):
            return e
    e=new('executions',workspace_id=t['workspace_id'],task_id=task_id,agent_id=body.agent_id,status='queued',idempotency_key=key, input=body.input)
    queue.enqueue({
        'execution_id': e['id'],
        'task_id': task_id,
        'agent_id': body.agent_id,
        'input': body.input,
    })
    record_activity(
        workspace_id=t['workspace_id'],
        task_id=task_id,
        activity_type='execution.queued',
        content={'execution_id': e['id'], 'agent_id': body.agent_id},
    )
    await emit(t['workspace_id'],'execution.queued',e['id'],e); return e
@router.get('/api/v1/executions/{execution_id}')
def execution_get(execution_id: str): return get('executions',execution_id)
@router.get('/api/v1/tasks/{task_id}/executions')
def task_executions(task_id: str): return [e for e in repository.list('executions') if e['task_id']==task_id]
@router.post('/api/v1/executions/{execution_id}/cancel')
async def cancel(execution_id: str):
    e=get('executions',execution_id)
    transition(e, 'cancelled', now())
    record_activity(
        workspace_id=e['workspace_id'],
        task_id=e['task_id'],
        activity_type='execution.cancelled',
        content={'execution_id': execution_id},
    )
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
    record_activity(
        workspace_id=e['workspace_id'],
        task_id=e['task_id'],
        activity_type='execution.retry_queued',
        content={'execution_id': e['id'], 'retry_of': execution_id},
    )
    return e
