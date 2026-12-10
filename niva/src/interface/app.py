"""
================================================================================
 NIVA  ·  src/interface/app.py  ·  Composition root (the ONLY file that wires all 4 parts)
================================================================================
 Owner        : @Aashish  (Part 4 · interface)
 Responsibility: Build concrete objects and inject them through the contract
                Protocols. Nothing else in the repo may import across modules.
 Inputs       : environment variables (see .env.example)
 Outputs      : Container(clock, bus, store, his, llm, engine)
 Depends on   : contracts, core, storage, engine (allowed ONLY here)
 Used by      : interface/api.py, interface/text_cli.py, scripts/system_test.py
 Status       : COMPLETE (wiring only; it works as soon as the parts it wires work).

 WHY a composition root: swapping SQLite for Postgres, or FakeLLM for the real
 model, is a one-line change HERE. The engine never knows. This is plain
 dependency injection, no framework needed.
================================================================================
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from src.contracts import Clock, EventBus, HospitalSystem, JourneyStore
from src.core.ids import FakeClock, SystemClock
from src.engine.llm import LLMClient, make_llm
from src.engine.orchestrator import NivaEngine
from src.storage.bus import InProcessBus
from src.storage.his_mock import SQLiteHospitalSystem
from src.storage.journey_store import FileJourneyStore


@dataclass
class Container:
    clock: Clock
    bus: EventBus
    store: JourneyStore
    his: HospitalSystem
    llm: LLMClient
    engine: NivaEngine


def build(data_dir: str | Path | None = None, fake_clock: bool | None = None) -> Container:
    data = Path(data_dir or os.environ.get("NIVA_DATA_DIR", "data"))
    data.mkdir(parents=True, exist_ok=True)
    use_fake = fake_clock if fake_clock is not None else os.environ.get("NIVA_FAKE_CLOCK") == "1"
    clock: Clock = FakeClock() if use_fake else SystemClock()
    bus = InProcessBus()
    store = FileJourneyStore(data / "journeys.wal", bus=bus, clock=clock)
    his = SQLiteHospitalSystem(data / "his.sqlite3", clock=clock)
    llm = make_llm()
    engine = NivaEngine(store=store, his=his, llm=llm, clock=clock)
    return Container(clock, bus, store, his, llm, engine)

# AI CODING AGENT PROMPT: this file is complete. If you add a component (e.g.
# RedisBus, a Postgres HospitalSystem), construct it here behind its contract
# Protocol and pick it with an environment variable. No logic in this file.
