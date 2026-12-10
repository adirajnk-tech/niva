"""
================================================================================
 NIVA  ·  src/engine/intent.py  ·  Command parser (utterance -> intent + fields)
================================================================================
 Owner        : @Hardik  (Part 3 · engine)
 Responsibility: Decide WHAT the caller wants and pull out values (phone,
                name, department, day, slot choice). Rules first, LLM second.
 Inputs       : Utterance, current JourneySnapshot (context: what did Niva just ask?)
 Outputs      : ParsedIntent
 Depends on   : src.contracts, src.core.validate, engine.llm (LLMClient)
 Used by      : engine/orchestrator.py (step 2 of every turn)
 Status       : SKELETON. Implement parse(). Word lists are starters.

 WHY rules first: most turns are tiny and predictable ("yes", "the second
 one", "9876543210"). A regex answers in microseconds; an LLM call costs
 300-800 ms of the ~600 ms latency budget. The LLM is only for genuinely
 free-form turns ("my son has had a rash since Tuesday, who should he see?").
 Every turn records used_llm so the latency panel can prove this.
================================================================================
"""
from __future__ import annotations

from src.contracts import Intent, JourneySnapshot, JourneyState, ParsedIntent, Utterance
from src.core.validate import normalize_phone_in, normalize_text
from src.engine.llm import LLMClient

AFFIRM_WORDS = {"yes", "yeah", "ok", "okay", "sure", "correct", "haan", "ha", "हाँ", "हां", "ಹೌದು", "sari", "ಸರಿ"}
DENY_WORDS = {"no", "nope", "nahi", "नहीं", "ಇಲ್ಲ", "illa"}
BOOK_WORDS = {"book", "appointment", "see a doctor", "consult", "milna hai", "ಅಪಾಯಿಂಟ್ಮೆಂಟ್"}
RESCHEDULE_WORDS = {"reschedule", "change my appointment", "move my appointment", "another time", "badalna"}
HUMAN_WORDS = {"human", "real person", "receptionist", "talk to someone", "insaan", "operator"}
ORDINALS = {"first": "0", "1": "0", "one": "0", "pehla": "0",
            "second": "1", "2": "1", "two": "1", "doosra": "1",
            "third": "2", "3": "2", "three": "2", "teesra": "2"}

DEPARTMENT_ALIASES = {  # spoken words -> HIS department names (see storage/his_mock.SEED_DOCTORS)
    "general": "General Medicine", "fever": "General Medicine", "doctor": "General Medicine",
    "child": "Paediatrics", "baby": "Paediatrics", "kids": "Paediatrics", "bachcha": "Paediatrics",
    "bone": "Orthopaedics", "fracture": "Orthopaedics", "knee": "Orthopaedics", "back pain": "Orthopaedics",
    "skin": "Dermatology", "rash": "Dermatology", "itching": "Dermatology",
}


def parse(utt: Utterance, snap: JourneySnapshot, llm: LLMClient) -> ParsedIntent:
    """TODO(Part3) implement as a small decision ladder; stop at the first hit:

      norm = normalize_text(utt.text)
      1. HUMAN_WORDS in norm                       -> ASK_HUMAN
      2. snap.state == CONFIRMING:  AFFIRM/DENY words -> AFFIRM / DENY
      3. snap.state == OFFERING_SLOTS: ORDINALS      -> CHOOSE_SLOT {"slot_index": "0|1|2"}
         (also match a spoken time like "10:15" / "ten fifteen" against
          snap.offered_slots[i].start)
      4. snap.state == IDENTIFYING: try normalize_phone_in(utt.text)
            ok -> PROVIDE_INFO {"phone": e164}; InvalidInput -> fall through
         If we already have a phone and asked for a name, treat the whole
         short utterance (<= 4 words) as {"name": title-cased text}
      5. RESCHEDULE_WORDS -> RESCHEDULE ; BOOK_WORDS -> BOOK
      6. DEPARTMENT_ALIASES (longest alias first) -> PROVIDE_INFO {"department": ...}
         Day words: "today", "tomorrow", "kal" (ambiguous: tomorrow OR
         yesterday in Hindi; in a booking context assume tomorrow and CONFIRM it)
      7. Otherwise ask the LLM: llm.extract(utt.text, snap) with a 700 ms
         timeout. On ToolTimeout or garbage -> ParsedIntent(intent=UNKNOWN).
         Set used_llm=True.

    Edge cases: STT gives "four" vs "for" ("for tomorrow"); only treat number
    words as digits inside step 4 (phone) or step 3 (slot choice).
    The danger-sign scan has ALREADY run before this function. Never put
    safety logic here.
    """
    raise NotImplementedError("Part 3 @Hardik: engine.intent.parse")


_ = (Intent, JourneyState, normalize_phone_in, normalize_text)

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py + src/core/validate.py
#                          + src/engine/llm.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Hardik implement parse() in src/engine/intent.py for Niva.
# Implement the 7-step decision ladder in the docstring in that exact order.
# Rules: rules before LLM; LLM only in step 7 via llm.extract() with a timeout;
# any LLM failure -> Intent.UNKNOWN (never raise to the caller); return
# contracts.ParsedIntent with string values only in `fields`; no safety logic
# here; import only src.contracts, src.core.validate, src.engine.llm.
# Then give me a table of 20 utterances x journey state -> expected
# ParsedIntent, covering Hinglish and Kannada-English code-mixing.
