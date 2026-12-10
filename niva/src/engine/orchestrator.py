"""
================================================================================
 NIVA  ·  src/engine/orchestrator.py  ·  NivaEngine (implements contracts.Engine)
================================================================================
 Owner        : @Hardik  (Part 3 · engine)
 Responsibility: Run ONE conversational turn end to end, in a fixed order,
                persisting every step to the JourneyStore.
 Inputs       : Utterance (from interface: voice pipeline or text harness)
 Outputs      : EngineReply (what to say, new state/tier, per-stage timings)
 Depends on   : src.contracts, src.core.ids, engine.{danger_signs,intent,
                state_machine,executor,replies,llm}
                (storage is reached ONLY through the JourneyStore/HospitalSystem
                 Protocols passed into __init__, never imported)
 Used by      : interface/app.py wires it; interface/voice_pipeline.py and
                interface/api.py call handle()
 Status       : SKELETON. Implement handle() and acknowledge_alert().

 ONE TURN = 7 STEPS (each timed into EngineReply.timings_ms)
   1. log      store.append(UTTERANCE_RECEIVED)
   2. safety   dangers = danger_signs.scan(text, lang)          [< 1 ms, ALWAYS FIRST]
               new tier = max(snap.tier, max(d.tier), utt.tone_tier but capped at URGENT)
               -> append DANGER_SIGN_DETECTED / TIER_CHANGED as needed
   3. parse    parsed = intent.parse(utt, snap, llm)  -- SKIPPED if tier == EMERGENCY
               or state == FAST_TRACK. Append INTENT_PARSED, then one
               FIELD_COLLECTED per parsed.fields item. In FAST_TRACK, store the
               first utterance after the alert as collected["location"].
   4-6. PLANNER LOOP (max 6 iterations):
          p = state_machine.plan(snap, parsed if first else None,
                                 dangers if first else [], unknown_streak)
          if p.raise_alert: build EmergencyAlert(reported_symptoms=[utt.text],
               categories, tier, location_text) -> append ALERT_RAISED (durable)
          if state/kind changed: append STATE_CHANGED {"to": state, "kind": kind}
          if no p.tool_calls: break
          results = executor.run(p.tool_calls, ...) and FOLD them:
            find_patient -> None      : FIELD_COLLECTED lookup="miss"
                                        (a found patient is read by the reducer
                                         straight from the TOOL_RESULT event)
            upcoming_appointments     : FIELD_COLLECTED reschedule_from=<first id>
                                        and department=<its department>, or "none"
            find_slots                : SLOTS_OFFERED {"slots": [...]}
            book / reschedule         : APPOINTMENT_BOOKED / _RESCHEDULED
                                        {"appointment_id","slot_id","patient"}
          a failed tool: break and speak a recovery line (e.g. "slot_taken")
   7. reply    say = replies.render(p.reply_key, lang, **vars) where vars come
               from the snapshot (slot_list, doctor, department, when);
               append REPLY_SPOKEN (+ JOURNEY_ENDED if p.end_call); return EngineReply

 LATENCY: steps 1-2-4-5-7 are pure Python + one fsync (~1-5 ms on an SSD).
 The emergency path never touches the LLM (step 3 skipped), which is the
 pitch's "the safety path never waits for the LLM". The system test asserts
 FakeLLM.calls did not increase during the emergency scenario.
================================================================================
"""
from __future__ import annotations

from src.contracts import (
    Clock, EngineReply, HospitalSystem, JourneySnapshot, JourneyStore, Lang, Utterance,
)
from src.core.ids import new_id
from src.engine import danger_signs, executor, intent, replies, state_machine
from src.engine.llm import LLMClient


class NivaEngine:
    def __init__(self, store: JourneyStore, his: HospitalSystem,
                 llm: LLMClient, clock: Clock) -> None:
        self.store, self.his, self.llm, self.clock = store, his, llm, clock
        self._unknown_streak: dict[str, int] = {}

    def start_journey(self, lang: Lang = Lang.EN) -> EngineReply:
        """TODO(Part3): jid = new_id("j", self.clock); store.start(jid, lang);
        say = replies.render("greeting", lang); append REPLY_SPOKEN; return
        EngineReply(journey_id=jid, say=say, lang=lang, state=GREETING, tier=ROUTINE)."""
        raise NotImplementedError("Part 3 @Hardik: NivaEngine.start_journey")

    def handle(self, utterance: Utterance) -> EngineReply:
        """TODO(Part3): implement the 7 steps in the module docstring.
        Failure modes:
          * store.get raises NotFound -> re-raise (interface returns 404)
          * snapshot already terminal  -> reply "handoff"-style goodbye, end_call=True
          * ANY unexpected exception in steps 3/4/6 -> log it, append
            HANDOFF_REQUESTED, return replies "handoff" (never crash a live call)
          * exceptions in step 2 or 5 must ALSO fail safe: if the safety step
            itself breaks, hand off to a human
        Thread-safety: one journey is driven by one pipeline at a time, but
        different journeys run concurrently; keep no per-turn state on self
        except the unknown-streak dict (guard it with a lock)."""
        raise NotImplementedError("Part 3 @Hardik: NivaEngine.handle")

    def acknowledge_alert(self, journey_id: str, staff_name: str) -> JourneySnapshot:
        """TODO(Part3): append ALERT_ACKNOWLEDGED {"staff_name": ...} (actor "staff")
        and return the new snapshot. NotFound if no alert on this journey."""
        raise NotImplementedError("Part 3 @Hardik: NivaEngine.acknowledge_alert")


_ = (new_id, danger_signs, executor, intent, replies, state_machine)

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py + every file in
#                          src/engine/ + src/core/ids.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Hardik implement NivaEngine in src/engine/orchestrator.py
# for Niva, an AI hospital receptionist. It must satisfy the Engine Protocol in
# src/contracts.py. Implement the 7-step turn exactly in the order given.
# Non-negotiable safety rules:
#  1. danger_signs.scan runs first on every utterance; the LLM is never called
#     when tier is EMERGENCY.
#  2. Tier only goes up. Tone (utterance.tone_tier) can raise to URGENT at most
#     and can never trigger the Emergency Fast-Track alone.
#  3. ALERT_RAISED is persisted before the reply is returned.
#  4. EmergencyAlert contains the caller's words + categories only; never a condition.
#  5. Any internal error hands the call to a human instead of crashing.
# Use only the Protocols for storage (do not import src.storage). Record
# per-step timings with time.perf_counter() into timings_ms.
