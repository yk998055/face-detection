"""
Thin in-memory registry that coordinates the producer (ingest endpoint)
with one or more consumers (stream/ws endpoints) for the same session.

Design: one asyncio.Queue per session_id holds annotated JPEG bytes.
Consumers subscribe by calling `subscribe(session_id)` and get their
own copy via a fan-out queue.
"""
from __future__ import annotations

import asyncio
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

# session_id -> list of subscriber queues
_subscribers: dict[str, list[asyncio.Queue[bytes | None]]] = defaultdict(list)


def subscribe(session_id: str) -> asyncio.Queue[bytes | None]:
    """Register a new consumer for *session_id*. Returns its dedicated queue."""
    q: asyncio.Queue[bytes | None] = asyncio.Queue(maxsize=30)
    _subscribers[session_id].append(q)
    logger.debug("New subscriber for session %s (total: %d)", session_id, len(_subscribers[session_id]))
    return q


def unsubscribe(session_id: str, queue: asyncio.Queue[bytes | None]) -> None:
    """Remove a consumer queue. Silently ignores missing entries."""
    try:
        _subscribers[session_id].remove(queue)
    except ValueError:
        pass
    if not _subscribers[session_id]:
        _subscribers.pop(session_id, None)


async def publish(session_id: str, frame: bytes | None) -> None:
    """
    Push *frame* to all subscribers for *session_id*.

    Passing ``None`` signals end-of-stream.
    Slow consumers that have a full queue are skipped (drop-frame strategy).
    """
    for q in list(_subscribers.get(session_id, [])):
        try:
            q.put_nowait(frame)
        except asyncio.QueueFull:
            logger.warning("Dropped frame for slow subscriber on session %s", session_id)
