"""
================================================================================
 NIVA  ·  src/storage/bus.py  ·  Live update fan-out (EventBus)
================================================================================
 Owner        : @Pankaj  (Part 2 · storage)
 Responsibility: Implements contracts.EventBus. In-process pub/sub for the MVP;
                Redis pub/sub adapter is a stretch goal with the same interface.
 Inputs       : publish(topic, dict) from FileJourneyStore
 Outputs      : callbacks into interface/api.py, which forwards to WebSockets
 Depends on   : src.contracts ONLY
 Status       : SKELETON. Implement InProcessBus.

 WHY a bus at all: the staff dashboard must see an emergency within ~1 s of
 the caller saying it, without polling. The store publishes; the API layer
 subscribes and pushes over WebSocket. Neither knows the other exists.
================================================================================
"""
from __future__ import annotations

import threading
from collections import defaultdict
from typing import Any, Callable

Callback = Callable[[dict[str, Any]], None]


class InProcessBus:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subs: dict[str, list[Callback]] = defaultdict(list)

    def publish(self, topic: str, message: dict[str, Any]) -> None:
        """TODO(Part2): copy the subscriber list under the lock, then call each
        callback OUTSIDE the lock (a slow subscriber must not block publishers).
        A callback that raises must not stop the others: catch, log, continue."""
        raise NotImplementedError("Part 2 @Pankaj: InProcessBus.publish")

    def subscribe(self, topic: str, callback: Callback) -> Callable[[], None]:
        """TODO(Part2): add under the lock; return a function that removes it
        (and is safe to call twice)."""
        raise NotImplementedError("Part 2 @Pankaj: InProcessBus.subscribe")


class RedisBus:
    """STRETCH (post-MVP): same interface over Redis PUBLISH/SUBSCRIBE so the
    voice worker and the API can run as separate processes. Do not start this
    until `make system-test` is green."""

    def __init__(self, url: str) -> None:
        raise NotImplementedError("Stretch goal: RedisBus")


_ = threading

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Pankaj implement InProcessBus in src/storage/bus.py for
# Niva. It must satisfy the EventBus Protocol in src/contracts.py. Rules:
# stdlib only; thread-safe; callbacks run outside the lock; one failing
# callback never affects others or the publisher; unsubscribe is idempotent.
# Leave RedisBus as a stub. Then explain why calling callbacks while holding
# the lock could deadlock if a callback itself calls publish().
