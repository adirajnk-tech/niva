"""
================================================================================
 NIVA  ·  src/engine/replies.py  ·  What Niva says (fixed templates, 3 languages)
================================================================================
 Owner        : @Hardik  (Part 3 · engine)   ·  copy reviewed by @Adiraj (design)
 Responsibility: Turn a reply_key + variables into the sentence TTS speaks.
 Inputs       : reply_key (from state_machine.Plan), Lang, vars
 Outputs      : str
 Depends on   : src.contracts
 Status       : PARTIAL. English is filled in; Hindi/Kannada need native review.

 WHY templates and not LLM-generated replies:
   * The emergency path must say EXACTLY the approved words, every time.
   * Templates are instant (no LLM latency) and testable.
   * The LLM may later rephrase ROUTINE replies for warmth; never "fast_track*"
     or "self_harm_support".
 Rules for copy: short sentences (they are spoken), one question per turn,
 read times as "10:15 AM", never mention a diagnosis.
================================================================================
"""
from __future__ import annotations

from src.contracts import Lang

TEMPLATES: dict[str, dict[Lang, str]] = {
    "greeting": {
        Lang.EN: "Namaste, I'm Niva, the hospital's assistant. Would you like to book an appointment or change one? If this is an emergency, tell me now.",
        Lang.HI: "नमस्ते, मैं निवा हूँ। क्या आप अपॉइंटमेंट बुक करना चाहते हैं या बदलना चाहते हैं? अगर इमरजेंसी है तो अभी बताइए।",
        Lang.KN: "ನಮಸ್ಕಾರ, ನಾನು ನಿವಾ. ನೀವು ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಬುಕ್ ಮಾಡಬೇಕೇ ಅಥವಾ ಬದಲಾಯಿಸಬೇಕೇ? ತುರ್ತು ಪರಿಸ್ಥಿತಿ ಇದ್ದರೆ ಈಗಲೇ ಹೇಳಿ.",
    },
    "ask_phone": {Lang.EN: "Sure. What's your mobile number?"},
    "ask_name": {Lang.EN: "Thanks. I don't see you in our records yet. What's the patient's full name?"},
    "ask_department": {Lang.EN: "Which doctor or department do you need? For example general medicine, children's doctor, bones, or skin."},
    "offer_slots": {Lang.EN: "I have {slot_list}. Which one works for you?"},
    "confirm": {Lang.EN: "To confirm: {doctor} in {department}, {when}. Shall I book it?"},
    "booked": {Lang.EN: "Done. You're booked with {doctor} at {when}. You'll get a WhatsApp message with the details. Take care."},
    "rescheduled": {Lang.EN: "Done. Your appointment is moved to {when} with {doctor}. You'll get a WhatsApp update."},
    "slot_taken": {Lang.EN: "Sorry, that slot was just taken. The next one is {when}. Shall I book that?"},
    "fast_track": {
        Lang.EN: "I'm alerting our emergency team right now. Please stay on the line. Where are you right now?",
        Lang.HI: "मैं अभी इमरजेंसी टीम को बता रही हूँ। कृपया लाइन पर बने रहिए। आप अभी कहाँ हैं?",
        Lang.KN: "ನಾನು ಈಗಲೇ ತುರ್ತು ತಂಡಕ್ಕೆ ತಿಳಿಸುತ್ತಿದ್ದೇನೆ. ದಯವಿಟ್ಟು ಲೈನ್‌ನಲ್ಲಿರಿ. ನೀವು ಈಗ ಎಲ್ಲಿದ್ದೀರಿ?",
    },
    "fast_track_hold": {Lang.EN: "The emergency team has your details and is on the way to you on this call. Stay with me."},
    "self_harm_support": {Lang.EN: "Thank you for telling me. I'm connecting you to a person from our team right now. Please stay on the line."},
    "urgent_check": {Lang.EN: "Is this happening right now?"},
    "handoff": {Lang.EN: "Let me connect you to our reception team. Please hold."},
    "reprompt": {Lang.EN: "Sorry, I didn't catch that. Could you say it again?"},
}


def render(key: str, lang: Lang, **vars: str) -> str:
    """Pick the template in `lang`, falling back to English, then format.

    TODO(Part3): implement. Unknown key -> raise ContractViolation (a bug).
    Keys starting with "reprompt_" fall back to "reprompt"; keys starting with
    "urgent_" render "urgent_check" + " " + the rest. Missing vars -> ContractViolation.
    """
    raise NotImplementedError("Part 3 @Hardik: engine.replies.render")

# AI CODING AGENT PROMPT: implement render() per its docstring (stdlib +
# src.contracts only). Then translate every English template into natural,
# spoken Hindi and Kannada (polite register, short sentences), and mark each
# translation "NEEDS NATIVE REVIEW". Never add medical advice to any template.
