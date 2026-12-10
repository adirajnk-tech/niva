"""
================================================================================
 NIVA  ·  src/storage/journey_store.py  ·  JourneyStore implementation
================================================================================
 Owner        : @Pankaj  (Part 2 · storage)
 Responsibility: Implements contracts.JourneyStore on top of the WAL:
                assign sequence numbers, persist events, keep an in-memory
                snapshot per journey, publish live updates to the EventBus.
 Inputs       : (journey_id, EventType, actor, payload) from the engine
 Outputs      : JourneyEvent (persisted), JourneySnapshot (derived)
 Depends on   : src.contracts, src.core (codec, reducer, ids), storage.wal
 Used by      : engine/orchestrator.py through the JourneyStore Protocol;
                interface/api.py for dashboard reads
 Status       : SKELETON. Implement the TODO(Part2) methods.

 IN-MEMORY LAYOUT
   self._snaps  : dict[journey_id, JourneySnapshot]      O(1) get()
   self._events : dict[journey_id, list[JourneyEvent]]   O(1) append, O(k) events(after_seq)
   One WAL file holds ALL journeys interleaved; each record carries journey_id.

 WRITE PATH  (must hold self._lock for steps 1-5 so seq numbers never collide)
   1. snap = self._snaps[journey_id]            (NotFound if missing)
   2. ev = JourneyEvent(seq=snap.last_seq+1, ts_ms=clock.now_ms(), ...)
   3. wal.append(codec.encode(ev), durable = ev.type in DURABLE_EVENTS)
   4. self._snaps[id] = reducer.apply_event(snap, ev); self._events[id].append(ev)
   5. (outside the lock) bus.publish(TOPIC_DASHBOARD, ev.model_dump(mode="json"))
      and, for ALERT_* events, also bus.publish(TOPIC_ALERTS, ...)
   Order matters: disk BEFORE memory BEFORE bus. If we crash after step 3 the
   event is replayed on restart; we never show staff something not on disk.
================================================================================
"""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from src.contracts import (
    DURABLE_EVENTS, TOPIC_ALERTS, TOPIC_DASHBOARD,
    Actor, Clock, EventBus, EventType, JourneyEvent, JourneySnapshot, Lang, NotFound,
)
from src.core import codec, reducer
from src.storage.wal import WriteAheadLog


class FileJourneyStore:
    """contracts.JourneyStore backed by a single WAL file."""

    def __init__(self, wal_path: str | Path, bus: EventBus, clock: Clock) -> None:
        """TODO(Part2):
          self._wal = WriteAheadLog(wal_path); self._bus = bus; self._clock = clock
          self._lock = threading.Lock(); self._snaps = {}; self._events = {}
          for ev in self._wal.recover():          # rebuild state after restart
              group by ev.journey_id, then reducer.replay(...) per journey
        Edge case: a journey whose JOURNEY_STARTED was lost but later events
        exist cannot happen (start is durable and written first). If it does,
        raise StorageCorrupted.
        """
        self._lock = threading.Lock()
        raise NotImplementedError("Part 2 @Pankaj: FileJourneyStore.__init__")

    def start(self, journey_id: str, lang: Lang) -> JourneySnapshot:
        """Create the journey and append JOURNEY_STARTED {"lang": lang} (durable).
        TODO(Part2). Raise InvalidInput if journey_id already exists."""
        raise NotImplementedError("Part 2 @Pankaj: FileJourneyStore.start")

    def append(self, journey_id: str, type: EventType, actor: Actor,
               payload: dict[str, Any] | None = None) -> JourneyEvent:
        """Follow the WRITE PATH box above exactly. TODO(Part2)."""
        raise NotImplementedError("Part 2 @Pankaj: FileJourneyStore.append")

    def get(self, journey_id: str) -> JourneySnapshot:
        """TODO(Part2): return self._snaps[journey_id] or raise NotFound."""
        raise NotImplementedError("Part 2 @Pankaj: FileJourneyStore.get")

    def events(self, journey_id: str, after_seq: int = 0) -> list[JourneyEvent]:
        """TODO(Part2): events with seq > after_seq. seq starts at 1 and has no
        gaps, so this is a list slice: self._events[id][after_seq:]."""
        raise NotImplementedError("Part 2 @Pankaj: FileJourneyStore.events")

    def active(self) -> list[JourneySnapshot]:
        """TODO(Part2): snapshots whose state is not in TERMINAL_STATES, newest
        first, EMERGENCY tier always on top (the dashboard relies on this order)."""
        raise NotImplementedError("Part 2 @Pankaj: FileJourneyStore.active")

    def close(self) -> None:
        raise NotImplementedError("Part 2 @Pankaj: FileJourneyStore.close")


_ = (DURABLE_EVENTS, TOPIC_ALERTS, TOPIC_DASHBOARD, JourneyEvent, NotFound, codec, reducer)

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py + src/core/reducer.py
#                          + src/core/codec.py + src/storage/wal.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Pankaj implement FileJourneyStore in
# src/storage/journey_store.py for Niva. It must satisfy the JourneyStore
# Protocol in src/contracts.py exactly (same method names, args, return types).
# Follow the WRITE PATH box: lock -> seq -> WAL append (fsync only for
# DURABLE_EVENTS) -> reducer.apply_event -> release lock -> bus.publish.
# Rules: import only src.contracts, src.core.*, src.storage.wal; never compute
# state yourself (always call reducer.apply_event); raise NotFound/InvalidInput
# from contracts; publishing to the bus must never raise into the caller
# (catch and log). Keep it thread-safe: the voice pipeline and the dashboard
# API call this from different threads.
# Then explain what a dashboard would see if the process crashed between the
# WAL append and the bus.publish, and why that is acceptable.
