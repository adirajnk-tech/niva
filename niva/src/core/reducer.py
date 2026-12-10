"""
================================================================================
 NIVA  ·  src/core/reducer.py  ·  Event-sourcing reducer (events -> state)
================================================================================
 Owner        : @Adiraj  (Part 1 · core)
 Responsibility: The ONE place that decides how a journey's state changes when
                an event happens. Pure function: no I/O, no clock, no randomness.
 Inputs       : JourneySnapshot (current state) + JourneyEvent (new fact)
 Outputs      : a NEW JourneySnapshot (the old one is frozen and untouched)
 Depends on   : src.contracts ONLY
 Used by      : storage.journey_store (rebuilds state on startup by replaying
                the log), and anyone who needs "state after these events".
 Status       : SKELETON. Implement apply_event().

 WHY event sourcing?
   The log of what happened IS the database. State = fold(apply_event, events).
   That gives us three things for free:
     1. Crash recovery: replay the log and you are back where you were.
     2. An audit trail for every emergency call (who said what, when, what
        Niva did); the pitch promises this to hospitals.
     3. Time travel while debugging: replay events 1..N to see state at turn N.
   Redux (frontend), Kafka-based systems and many databases use the same idea.
================================================================================
"""
from __future__ import annotations

from src.contracts import (
    EventType, JourneyEvent, JourneySnapshot, Tier,
)


def initial(journey_id: str) -> JourneySnapshot:
    """State before any event. Provided."""
    return JourneySnapshot(journey_id=journey_id)


def apply_event(snap: JourneySnapshot, ev: JourneyEvent) -> JourneySnapshot:
    """Return the snapshot AFTER `ev`. Never mutate `snap` (it is frozen anyway).

    TODO(Part1) implement with a `match ev.type:` block. Use
    `snap.model_copy(update={...})` to build the new snapshot. ALWAYS update
    last_seq=ev.seq and updated_ts_ms=ev.ts_ms.

    Payload shapes (the engine writes these; agree them with @Hardik):
      JOURNEY_STARTED        {"lang": "en"}             -> lang, started_ts_ms=ev.ts_ms
      UTTERANCE_RECEIVED     {"text": str, ...}         -> turns += 1
      FIELD_COLLECTED        {"key": str, "value": str} -> collected[key] = value (copy the dict!)
      STATE_CHANGED          {"to": "<JourneyState>", "kind": "<JourneyKind>"?}
                                                        -> state (and kind if present)
      TIER_CHANGED           {"to": int}                -> tier = max(snap.tier, Tier(to))
                                                           (monotonic: NEVER lower it)
      SLOTS_OFFERED          {"slots": [Slot dicts]}    -> offered_slots
      APPOINTMENT_BOOKED     {"appointment_id", "slot_id", "patient": PatientRef dict}
                                                        -> appointment_id, chosen_slot_id, patient
      APPOINTMENT_RESCHEDULED same keys                 -> same fields
      TOOL_RESULT            {"name": "find_patient"|"register_patient", "ok": true, "data": PatientRef dict}
                                                        -> patient (only for those two tools)
      ALERT_RAISED           {"alert": EmergencyAlert dict} -> alert_id, tier=EMERGENCY
      ALERT_ACKNOWLEDGED     {"staff_name": str}        -> alert_acknowledged_by
      every other type                                  -> only last_seq/updated_ts_ms

    Edge cases / failure modes:
      * ev.journey_id != snap.journey_id -> raise ContractViolation
      * ev.seq != snap.last_seq + 1      -> raise ContractViolation (gap or duplicate)
      * Unknown payload keys             -> ignore (forward compatibility)
      * Must be deterministic: replaying the same events twice gives equal snapshots.
    """
    raise NotImplementedError("Part 1 @Adiraj: core.reducer.apply_event")


def replay(journey_id: str, events: list[JourneyEvent]) -> JourneySnapshot:
    """Fold a full event list into a snapshot. Provided."""
    snap = initial(journey_id)
    for ev in events:
        snap = apply_event(snap, ev)
    return snap


def raise_tier(current: Tier, proposed: Tier) -> Tier:
    """Monotonic tier helper used by reducer AND engine. Provided."""
    return current if proposed <= current else proposed


# Keep the import visible for readers of the TODO above.
_ = EventType

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Adiraj implement apply_event() in src/core/reducer.py for
# Niva (Python 3.12, pydantic v2, frozen models). Follow the payload table in
# the TODO(Part1) docstring exactly; it is a contract with the engine module.
# Rules: pure function, no I/O; use snap.model_copy(update=...); copy dicts and
# lists before changing them; tier may only go up (use raise_tier); raise
# ContractViolation (from src.contracts) for wrong journey_id or non-consecutive
# seq; ignore unknown payload keys. Import only from src.contracts.
# Then give me 3 example event sequences (new booking, reschedule, emergency)
# as Python lists I can pass to replay(), with the expected final state/tier.
