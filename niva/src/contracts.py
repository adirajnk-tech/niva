"""
================================================================================
 NIVA  ·  src/contracts.py  ·  THE SHARED CONTRACT (frozen on Day 0)
================================================================================
 Owner        : @Adiraj (Part 1). Any change needs an approving review from
                ALL FOUR members (enforced in .github/CODEOWNERS).
 Responsibility: Every type, enum, error and interface (Protocol) that crosses
                a module boundary lives HERE and nowhere else.
 Inputs       : nothing. This file imports only the Python stdlib and pydantic.
 Outputs      : data models (pydantic, immutable) + Protocols that the four
                modules implement or consume:

                  core     (Part 1, @Adiraj)  -> pure functions: codec, reducer, validators
                  storage  (Part 2, @Pankaj)  -> implements JourneyStore, HospitalSystem, EventBus
                  engine   (Part 3, @Hardik)  -> implements Engine; consumes the storage Protocols
                  interface(Part 4, @Aashish) -> consumes Engine; wires everything in app.py

 Dependency rule (checked by `make check`, see scripts/check_boundaries.py):
      contracts <- core <- storage
      contracts <- core <- engine          (engine NEVER imports storage)
      contracts <- interface               (only interface/app.py imports all four)

 WHY a single contract file?
   Four people code in parallel on four branches. If every boundary type lives
   in one file that is agreed on Day 0, nobody waits for anybody: Hardik can
   build the engine against `JourneyStore` before Pankaj's store exists, using
   the in-memory fake that the system test provides. This is how SQLite's
   pager/btree split and RocksDB's Env abstraction let teams work separately.

 Status       : COMPLETE. Do not add logic here. Types and interfaces only.
================================================================================
"""
from __future__ import annotations

from datetime import datetime
from enum import IntEnum, StrEnum
from typing import Any, Callable, Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

CONTRACT_VERSION = "0.1.0"  # bump on ANY change; the system test prints it


# ──────────────────────────────────────────────────────────────────────────────
# 1. ENUMS  (string values are what goes on disk and over the wire. Never rename.)
# ──────────────────────────────────────────────────────────────────────────────
class Lang(StrEnum):
    EN = "en"
    HI = "hi"
    KN = "kn"


class Tier(IntEnum):
    """Urgency tier. Ordered: a journey's tier may only go UP during a call.

    Safety rule (from the pitch): voice tone may raise a tier but never lower
    one, and tone alone never triggers EMERGENCY. Only the danger-sign rules
    (engine/danger_signs.py) can put a journey on the Emergency Fast-Track.
    """
    ROUTINE = 0
    PRIORITY = 1
    URGENT = 2
    EMERGENCY = 3


class JourneyKind(StrEnum):
    UNKNOWN = "unknown"
    NEW_BOOKING = "new_booking"        # MVP journey 1
    RESCHEDULE = "reschedule"          # MVP journey 2
    EMERGENCY = "emergency"            # MVP journey 3 (Emergency Fast-Track)


class JourneyState(StrEnum):
    GREETING = "greeting"
    IDENTIFYING = "identifying"        # get phone number / name
    COLLECTING = "collecting"          # department, preferred day
    OFFERING_SLOTS = "offering_slots"  # read out up to 3 slots
    CONFIRMING = "confirming"          # "Shall I book ...?"
    BOOKED = "booked"                  # terminal (journey 1)
    RESCHEDULED = "rescheduled"        # terminal (journey 2)
    FAST_TRACK = "fast_track"          # emergency path: alert raised, human takes over
    HANDED_OFF = "handed_off"          # caller asked for a human / Niva gave up safely
    ENDED = "ended"


TERMINAL_STATES = frozenset({
    JourneyState.BOOKED, JourneyState.RESCHEDULED,
    JourneyState.HANDED_OFF, JourneyState.ENDED,
})


class Intent(StrEnum):
    BOOK = "book"
    RESCHEDULE = "reschedule"
    PROVIDE_INFO = "provide_info"      # name, phone, department, day
    CHOOSE_SLOT = "choose_slot"        # "the second one", "10 am"
    AFFIRM = "affirm"
    DENY = "deny"
    ASK_HUMAN = "ask_human"
    UNKNOWN = "unknown"


class DangerCategory(StrEnum):
    """Categories of caller-reported danger signs. NOT diagnoses.

    Niva never names a suspected condition. An alert says WHAT THE CALLER
    SAID and which category of danger sign it matched, nothing more.
    """
    CHEST_PAIN = "chest_pain"
    BREATHING = "breathing_difficulty"
    STROKE_SIGNS = "stroke_signs"              # face droop, slurred speech, one-sided weakness
    HEAVY_BLEEDING = "heavy_bleeding"
    UNRESPONSIVE = "unresponsive"
    SEIZURE = "seizure"
    SEVERE_ALLERGY = "severe_allergy"
    PREGNANCY_EMERGENCY = "pregnancy_emergency"
    POISONING = "poisoning"
    SELF_HARM_RISK = "self_harm_risk"          # immediate human handoff + crisis line


class EventType(StrEnum):
    JOURNEY_STARTED = "journey_started"
    UTTERANCE_RECEIVED = "utterance_received"
    INTENT_PARSED = "intent_parsed"
    DANGER_SIGN_DETECTED = "danger_sign_detected"
    TIER_CHANGED = "tier_changed"
    STATE_CHANGED = "state_changed"
    FIELD_COLLECTED = "field_collected"
    SLOTS_OFFERED = "slots_offered"
    TOOL_CALLED = "tool_called"
    TOOL_RESULT = "tool_result"
    REPLY_SPOKEN = "reply_spoken"
    ALERT_RAISED = "alert_raised"
    ALERT_ACKNOWLEDGED = "alert_acknowledged"
    APPOINTMENT_BOOKED = "appointment_booked"
    APPOINTMENT_RESCHEDULED = "appointment_rescheduled"
    HANDOFF_REQUESTED = "handoff_requested"
    JOURNEY_ENDED = "journey_ended"


# Events that MUST be fsync'ed before Niva speaks the next reply.
# (Losing "booked" or "alert raised" in a crash is unacceptable; losing an
#  interim "intent_parsed" is fine because it can be recomputed.)
DURABLE_EVENTS = frozenset({
    EventType.JOURNEY_STARTED,
    EventType.ALERT_RAISED,
    EventType.ALERT_ACKNOWLEDGED,
    EventType.APPOINTMENT_BOOKED,
    EventType.APPOINTMENT_RESCHEDULED,
    EventType.HANDOFF_REQUESTED,
    EventType.JOURNEY_ENDED,
})

Actor = Literal["caller", "niva", "staff", "system"]

ToolName = Literal[
    "find_patient", "register_patient", "list_departments",
    "find_slots", "book", "upcoming_appointments", "reschedule",
    "raise_alert",
]


# ──────────────────────────────────────────────────────────────────────────────
# 2. DATA MODELS  (immutable; extra fields forbidden so typos fail loudly)
# ──────────────────────────────────────────────────────────────────────────────
class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Utterance(_Frozen):
    """One final transcript from STT (or one typed line in text mode)."""
    journey_id: str
    text: str = Field(min_length=1, max_length=2000)
    lang: Lang = Lang.EN
    ts_ms: int                                  # wall clock ms when STT finalised it
    source: Literal["voice", "text"] = "voice"
    tone_tier: Tier | None = None               # from acoustic model (post-MVP); may only RAISE tier


class PatientRef(_Frozen):
    patient_id: str
    name: str
    phone: str                                  # E.164, e.g. "+919876543210" (see core.validate)


class Slot(_Frozen):
    slot_id: str
    doctor_id: str
    doctor_name: str
    department: str
    start: datetime                             # timezone-aware (Asia/Kolkata)
    duration_min: int = 15


class Appointment(_Frozen):
    appointment_id: str
    patient_id: str
    slot: Slot
    status: Literal["booked", "rescheduled", "cancelled"] = "booked"


class DangerSignMatch(_Frozen):
    category: DangerCategory
    matched_phrase: str                         # the phrase from OUR list that matched
    caller_words: str                           # the caller's own words (the utterance text)
    lang: Lang
    tier: Tier                                  # EMERGENCY for most; URGENT for softer signs


class EmergencyAlert(_Frozen):
    """What the staff dashboard shows on the Emergency Fast-Track.

    Deliberately has NO 'condition' / 'diagnosis' field. extra='forbid'
    makes it impossible to smuggle one in.
    """
    alert_id: str
    journey_id: str
    reported_symptoms: list[str]                # caller's own words, verbatim
    categories: list[DangerCategory]
    tier: Tier
    location_text: str | None = None
    callback_phone: str | None = None
    created_ts_ms: int


class JourneyEvent(_Frozen):
    """One immutable fact in a journey's append-only log (event sourcing).

    The journey's current state is NEVER stored directly; it is always
    rebuilt by folding events through core.reducer.apply_event().
    """
    seq: int = Field(ge=1)                      # 1, 2, 3 ... per journey, no gaps
    journey_id: str
    ts_ms: int
    type: EventType
    actor: Actor
    payload: dict[str, Any] = Field(default_factory=dict)


class JourneySnapshot(_Frozen):
    """Derived state of one call. Produced ONLY by core.reducer."""
    journey_id: str
    kind: JourneyKind = JourneyKind.UNKNOWN
    state: JourneyState = JourneyState.GREETING
    tier: Tier = Tier.ROUTINE
    lang: Lang = Lang.EN
    patient: PatientRef | None = None
    collected: dict[str, str] = Field(default_factory=dict)  # "phone","name","department","day",...
    offered_slots: list[Slot] = Field(default_factory=list)
    chosen_slot_id: str | None = None
    appointment_id: str | None = None
    alert_id: str | None = None
    alert_acknowledged_by: str | None = None
    last_seq: int = 0
    started_ts_ms: int = 0
    updated_ts_ms: int = 0
    turns: int = 0


class ParsedIntent(_Frozen):
    intent: Intent
    fields: dict[str, str] = Field(default_factory=dict)      # extracted values
    used_llm: bool = False                                    # for the latency panel


class ToolCall(_Frozen):
    name: ToolName
    args: dict[str, Any] = Field(default_factory=dict)


class ToolResult(_Frozen):
    name: ToolName
    ok: bool
    data: Any = None
    error_code: str | None = None               # one of NivaError.code values
    elapsed_ms: float = 0.0


class EngineReply(_Frozen):
    """What interface/ does after each turn: speak `say`, maybe hang up."""
    journey_id: str
    say: str
    lang: Lang
    state: JourneyState
    tier: Tier
    end_call: bool = False
    timings_ms: dict[str, float] = Field(default_factory=dict)   # stage -> ms


# ──────────────────────────────────────────────────────────────────────────────
# 3. ERRORS  (every module raises ONLY these across a boundary)
# ──────────────────────────────────────────────────────────────────────────────
class NivaError(Exception):
    code = "niva_error"

    def __init__(self, message: str, **context: Any) -> None:
        super().__init__(message)
        self.context = context


class InvalidInput(NivaError):
    code = "invalid_input"          # bad phone number, empty text, unknown department


class NotFound(NivaError):
    code = "not_found"              # unknown journey / patient / slot / appointment


class SlotTaken(NivaError):
    code = "slot_taken"             # double-booking race lost; offer the next slot


class StorageCorrupted(NivaError):
    code = "storage_corrupted"      # CRC mismatch in the MIDDLE of the log (tail tears are repaired)


class ToolTimeout(NivaError):
    code = "tool_timeout"           # HIS or LLM too slow; engine falls back


class ContractViolation(NivaError):
    code = "contract_violation"     # a module broke a rule in this file (bug, not user error)


# ──────────────────────────────────────────────────────────────────────────────
# 4. INTERFACES (Protocols). Implementations live in their owner's folder.
# ──────────────────────────────────────────────────────────────────────────────
@runtime_checkable
class Clock(Protocol):
    def now_ms(self) -> int: ...


@runtime_checkable
class EventBus(Protocol):
    """Fan-out of live updates to dashboards. Implemented by storage/bus.py (@Pankaj).
    Delivery is best-effort; the durable truth is always the JourneyStore."""
    def publish(self, topic: str, message: dict[str, Any]) -> None: ...
    def subscribe(self, topic: str, callback: Callable[[dict[str, Any]], None]) -> Callable[[], None]:
        """Returns an unsubscribe function."""
        ...


TOPIC_DASHBOARD = "dashboard"          # every event of every journey (staff dashboard)
TOPIC_ALERTS = "alerts"                # only ALERT_RAISED / ALERT_ACKNOWLEDGED


@runtime_checkable
class JourneyStore(Protocol):
    """Append-only, crash-safe journey log. Implemented by storage/journey_store.py (@Pankaj)."""
    def start(self, journey_id: str, lang: Lang) -> JourneySnapshot: ...
    def append(self, journey_id: str, type: EventType, actor: Actor,
               payload: dict[str, Any] | None = None) -> JourneyEvent:
        """Assigns seq + ts, writes to disk (fsync if type in DURABLE_EVENTS),
        updates the snapshot, publishes to the bus. Raises NotFound."""
        ...
    def get(self, journey_id: str) -> JourneySnapshot: ...
    def events(self, journey_id: str, after_seq: int = 0) -> list[JourneyEvent]: ...
    def active(self) -> list[JourneySnapshot]: ...


@runtime_checkable
class HospitalSystem(Protocol):
    """The hospital information system (HIS). MVP = SQLite mock in storage/his_mock.py (@Pankaj)."""
    def find_patient(self, phone: str) -> PatientRef | None: ...
    def register_patient(self, name: str, phone: str) -> PatientRef: ...
    def list_departments(self) -> list[str]: ...
    def find_slots(self, department: str, on_or_after: datetime, limit: int = 3) -> list[Slot]: ...
    def book(self, patient_id: str, slot_id: str) -> Appointment:
        """Raises SlotTaken if someone else got it first."""
        ...
    def upcoming_appointments(self, patient_id: str) -> list[Appointment]: ...
    def reschedule(self, appointment_id: str, new_slot_id: str) -> Appointment: ...


@runtime_checkable
class Engine(Protocol):
    """The conversation brain. Implemented by engine/orchestrator.py (@Hardik).
    Consumed by interface/ (@Aashish) from both the voice pipeline and the text harness."""
    def start_journey(self, lang: Lang = Lang.EN) -> EngineReply: ...
    def handle(self, utterance: Utterance) -> EngineReply: ...
    def acknowledge_alert(self, journey_id: str, staff_name: str) -> JourneySnapshot: ...


__all__ = [n for n in dir() if not n.startswith("_")]

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (for CHANGING the contract, which should be rare)
# ──────────────────────────────────────────────────────────────────────────────
# I am on Team PATRAO building Niva, an AI hospital receptionist (Python 3.12,
# pydantic v2). This file is our frozen shared contract. I need to propose a
# change: <describe it>.
# Rules you must follow:
#  1. Keep it types-only: enums, frozen pydantic models, errors, Protocols. No logic.
#  2. Prefer ADDING an optional field with a default over renaming/removing.
#     Enum string values are persisted on disk; never rename them.
#  3. Bump CONTRACT_VERSION (patch for additive, minor for breaking).
#  4. Never add a diagnosis/condition field to EmergencyAlert or any model.
#  5. List every file in src/core, src/storage, src/engine, src/interface that
#     must change because of this, and who owns it (@Adiraj core, @Pankaj
#     storage, @Hardik engine, @Aashish interface).
# Output: the unified diff for contracts.py, then the impact list.
