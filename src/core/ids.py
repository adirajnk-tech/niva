"""
================================================================================
 NIVA  ·  src/core/ids.py  ·  IDs and clocks
================================================================================
 Owner        : @Adiraj  (Part 1 · core)
 Responsibility: Sortable unique IDs and an injectable clock.
 Inputs       : none · Outputs: str IDs, int milliseconds
 Depends on   : src.contracts ONLY (+ stdlib)
 Used by      : everyone
 Status       : COMPLETE (small enough to ship on Day 0 so nobody is blocked).

 WHY an injectable clock: tests must be deterministic. The system test passes
 FakeClock so "slot at 10:00 tomorrow" means the same thing on every run.
================================================================================
"""
from __future__ import annotations

import os
import threading
import time

from src.contracts import Clock


class SystemClock:
    def now_ms(self) -> int:
        return time.time_ns() // 1_000_000


class FakeClock:
    """Starts at a fixed instant; advance() moves it. Thread-safe."""

    def __init__(self, start_ms: int = 1_798_000_000_000) -> None:  # ~2026-12-23
        self._t = start_ms
        self._lock = threading.Lock()

    def now_ms(self) -> int:
        with self._lock:
            return self._t

    def advance(self, ms: int) -> None:
        with self._lock:
            self._t += ms


def new_id(prefix: str, clock: Clock | None = None) -> str:
    """'j_018f3a2b4c5d_9f2e1a' style: 12 hex chars of ms time + 6 random hex.
    Time-first means IDs sort by creation time (handy in logs and dashboards)."""
    ms = (clock or SystemClock()).now_ms()
    return f"{prefix}_{ms:012x}_{os.urandom(3).hex()}"

# AI CODING AGENT PROMPT: this file is complete. If you change it, keep
# new_id() sortable and keep FakeClock deterministic; import only src.contracts.
