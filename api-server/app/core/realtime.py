from __future__ import annotations

import asyncio
from collections import defaultdict

from .store import events

subscribers: dict[str, list[asyncio.Queue]] = defaultdict(list)


async def publish(event: dict) -> None:
    events[event["workspace_id"]].append(event)
    for queue in tuple(subscribers[event["workspace_id"]]):
        await queue.put(event)
