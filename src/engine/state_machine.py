"""
================================================================================
 NIVA  ·  src/engine/state_machine.py  ·  Journey state machine + planner
================================================================================
 Owner        : @Hardik  (Part 3 · engine)
 Responsibility: Given (current snapshot, parsed intent, danger matches),
                decide the NEXT state, which tools to call, and which reply
                template to speak. Pure function: no I/O, no LLM.
 Inputs       : JourneySnapshot, ParsedIntent, list[DangerSignMatch]
 Outputs      : Plan (new_state, kind, tool_calls, reply_key, reply_vars)
 Depends on   : src.contracts
 Used by      : engine/orchestrator.py (step 3); executor runs plan.tool_calls
 Status       : SKELETON. TRANSITIONS table is the design; plan() is TODO(Part3).

 THE THREE MVP JOURNEYS AS A STATE CHART
   GREETING ──BOOK──▶ IDENTIFYING ──phone+name──▶ COLLECTING ──dept+day──▶
            OFFERING_SLOTS ──choose──▶ CONFIRMING ──affirm──▶ BOOKED
   GREETING ──RESCHEDULE──▶ IDENTIFYING ──phone (existing)──▶ OFFERING_SLOTS
            ──choose──▶ CONFIRMING ──affirm──▶ RESCHEDULED
   ANY STATE ──danger sign (EMERGENCY)──▶ FAST_TRACK   (pre-empts everything)
   ANY STATE ──ASK_HUMAN, or 3 UNKNOWNs in a row──▶ HANDED_OFF
   CONFIRMING ──deny──▶ OFFERING_SLOTS (offer next 3)

 WHY an explicit table instead of if/else spaghetti: you can print it, draw
 it, review it with a doctor, and the system test can assert that no code
 path ever leaves FAST_TRACK except to HANDED_OFF/ENDED.
================================================================================
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from src.contracts import (
    DangerSignMatch, Intent, JourneyKind, JourneySnapshot, JourneyState as S,
    ParsedIntent, ToolCall,
)

# (state, intent) -> next state, for the happy paths. plan() adds the guards.
TRANSITIONS: dict[tuple[S, Intent], S] = {
    (S.GREETING, Intent.BOOK): S.IDENTIFYING,
    (S.GREETING, Intent.RESCHEDULE): S.IDENTIFYING,
    (S.IDENTIFYING, Intent.PROVIDE_INFO): S.IDENTIFYING,   # stays until phone (+ name if new)
    (S.COLLECTING, Intent.PROVIDE_INFO): S.COLLECTING,     # stays until dept (+ day)
    (S.OFFERING_SLOTS, Intent.CHOOSE_SLOT): S.CONFIRMING,
    (S.CONFIRMING, Intent.AFFIRM): S.BOOKED,               # or RESCHEDULED if kind==RESCHEDULE
    (S.CONFIRMING, Intent.DENY): S.OFFERING_SLOTS,
}

# FAST_TRACK may only move to these. Asserted by scripts/system_test.py.
FAST_TRACK_EXITS = frozenset({S.FAST_TRACK, S.HANDED_OFF, S.ENDED})
MAX_UNKNOWN_TURNS = 3


class Plan(BaseModel):
    new_state: S
    kind: JourneyKind | None = None             # set when the journey type becomes known
    tool_calls: list[ToolCall] = Field(default_factory=list)
    reply_key: str                              # key into engine/replies.py TEMPLATES
    reply_vars: dict[str, str] = Field(default_factory=dict)
    raise_alert: bool = False                   # orchestrator builds + persists EmergencyAlert
    end_call: bool = False


def plan(snap: JourneySnapshot, parsed: ParsedIntent | None,
         dangers: list[DangerSignMatch], unknown_streak: int) -> Plan:
    """HOW IT IS CALLED (planner loop, see orchestrator step 4-6):
      The orchestrator calls plan() up to 6 times per turn. Call #1 gets the
      caller's `parsed` intent and `dangers`. If the plan has tool_calls, the
      orchestrator runs them, folds the results into the journey (events), and
      calls plan() AGAIN with parsed=None and dangers=[] ("continue"). The loop
      stops at the first plan with no tool_calls; that plan's reply is spoken.
      So plan() reads "what is missing?" from the SNAPSHOT (an agenda), which
      makes re-planning safe: once a tool's result is in the snapshot, the
      same step is not planned again.

    Snapshot keys the agenda relies on (written as FIELD_COLLECTED events):
      collected["phone"], ["name"], ["department"], ["day"], ["slot_index"],
      ["location"], ["lookup"]="miss" (find_patient found nobody),
      ["reschedule_from"]=<appointment_id> or "none".

    find_slots args must be JSON-safe and DETERMINISTIC (no clock here):
      {"department": ..., "on_or_after": <ISO string>, "limit": 3}
      where on_or_after = snap.updated_ts_ms as an Asia/Kolkata datetime,
      moved to 00:00 the next day if collected["day"] == "tomorrow".

    TODO(Part3) implement, guards in THIS order:

      G1 EMERGENCY pre-emption: if any d.tier == Tier.EMERGENCY in dangers
            -> Plan(new_state=FAST_TRACK, kind=EMERGENCY, raise_alert=True
                    unless snap.alert_id already set, reply_key="fast_track",
                    tool_calls=[] )  # NO booking, NO insurance, NO registration
         SELF_HARM_RISK -> same, reply_key="self_harm_support".
      G2 Already in FAST_TRACK -> stay; reply_key="fast_track_hold"
            (keep caller on the line, ask location if missing, never book).
      G3 URGENT-only matches -> keep the current flow BUT reply_key prefix
            "urgent_" (asks "is this happening right now?") and the orchestrator
            raises the tier. An AFFIRM to that question escalates via G1 next turn.
      G4 (only when parsed is not None) ASK_HUMAN or unknown_streak >=
            MAX_UNKNOWN_TURNS -> HANDED_OFF, reply "handoff" (interface transfers).
      G5 Intent-driven moves (only when parsed is not None):
            GREETING + BOOK/RESCHEDULE -> kind NEW_BOOKING/RESCHEDULE, go to agenda
            GREETING + anything else   -> stay, "reprompt_greeting"
            CONFIRMING + AFFIRM -> tool book(patient_id, slot_id) or
               reschedule(appointment_id=collected["reschedule_from"], new_slot_id);
               state stays CONFIRMING until the result is in the snapshot
            CONFIRMING + DENY   -> OFFERING_SLOTS, "offer_slots"
            OFFERING_SLOTS + CHOOSE_SLOT -> CONFIRMING, "confirm"
      G6 Completion: snap.appointment_id set while CONFIRMING ->
            BOOKED (or RESCHEDULED), reply "booked"/"rescheduled", end_call=True.
      G7 Agenda: return a plan for the FIRST missing item:
            no phone                       -> IDENTIFYING, "ask_phone"
            patient None, no lookup yet    -> tool find_patient(phone)
            lookup miss + RESCHEDULE       -> HANDED_OFF (nothing to reschedule)
            lookup miss, no name           -> IDENTIFYING, "ask_name"
            lookup miss, name              -> tool register_patient(name, phone)
            RESCHEDULE, no reschedule_from -> tool upcoming_appointments(patient_id)
            reschedule_from == "none"      -> HANDED_OFF
            no department                  -> COLLECTING, "ask_department"
            no offered_slots               -> tool find_slots(...)
            otherwise                      -> OFFERING_SLOTS, "offer_slots"

    Invariant to keep: once state == FAST_TRACK, new_state in FAST_TRACK_EXITS.
    """
    raise NotImplementedError("Part 3 @Hardik: engine.state_machine.plan")


_ = (DangerSignMatch, JourneyKind, ParsedIntent, JourneySnapshot)

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py + src/engine/replies.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Hardik implement plan() in src/engine/state_machine.py for
# Niva. Implement guards G1-G6 in exactly that order. This is a PURE function:
# no I/O, no LLM, no clock. Every reply_key you return must exist in
# engine/replies.py TEMPLATES (list any you need to add). Never let FAST_TRACK
# exit to anything outside FAST_TRACK_EXITS; never plan booking/registration
# tools on the emergency path. Import only src.contracts and pydantic.
# Then draw the final state chart as a Mermaid stateDiagram-v2 that I can
# paste into ARCHITECTURE.md.
