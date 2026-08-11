import asyncio

from app.core.realtime import publish, subscribers


def test_publish_delivers_event_to_workspace_subscribers():
    async def scenario():
        queue = asyncio.Queue()
        subscribers["ws-realtime"].append(queue)
        event = {
            "event_id": "evt-1",
            "event_type": "task.updated",
            "workspace_id": "ws-realtime",
            "entity_id": "task-1",
            "occurred_at": "2026-08-11T00:00:00+00:00",
        }

        await publish(event)

        assert await queue.get() == event
        subscribers["ws-realtime"].remove(queue)

    asyncio.run(scenario())
