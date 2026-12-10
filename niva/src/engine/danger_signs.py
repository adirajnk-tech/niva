"""
================================================================================
 NIVA  ·  src/engine/danger_signs.py  ·  Deterministic danger-sign detector
================================================================================
 Owner        : @Hardik  (Part 3 · engine)
 Responsibility: Scan EVERY final utterance for caller-reported danger signs
                in English, Hindi and Kannada BEFORE anything else happens
                (before intent parsing, before any LLM call).
 Inputs       : Utterance.text (raw), Utterance.lang
 Outputs      : list[DangerSignMatch] (empty = no danger signs heard)
 Depends on   : src.contracts, src.core.validate.normalize_text
 Used by      : engine/orchestrator.py (step 1 of every turn)
 Status       : SKELETON. Phrase list is a STARTER; scan() is TODO(Part3).

 SAFETY DESIGN (these are pitch promises; do not weaken them):
   * Rules, not ML, decide the Emergency Fast-Track. Rules are fast (<1 ms),
     explainable ("matched 'chest pain'"), and cannot hallucinate.
   * When in doubt, escalate. A false alarm costs a nurse 30 seconds; a miss
     can cost a life. So negations ("no chest pain") still flag, at URGENT
     instead of EMERGENCY, and a human decides.
   * We report the caller's words + a category. We NEVER name a condition.

 !!! The phrase list below is a starting point written by engineers. Before
 !!! the demo, have a doctor review the categories and have native Hindi and
 !!! Kannada speakers review and extend the phrases (including how people
 !!! actually say them on the phone, code-mixed: "chest mein pain").
================================================================================
"""
from __future__ import annotations

from src.contracts import DangerCategory as C, DangerSignMatch, Lang, Tier
from src.core.validate import normalize_text

# category -> lang -> phrases (store them ALREADY normalised: lowercase, no punctuation)
DANGER_PHRASES: dict[C, dict[Lang, list[str]]] = {
    C.CHEST_PAIN: {
        Lang.EN: ["chest pain", "pain in my chest", "chest is tight", "pressure in my chest", "chest mein pain"],
        Lang.HI: ["सीने में दर्द", "छाती में दर्द", "seene mein dard", "chhati mein dard"],
        Lang.KN: ["ಎದೆ ನೋವು", "ಎದೆಯಲ್ಲಿ ನೋವು", "ede novu"],
    },
    C.BREATHING: {
        Lang.EN: ["cant breathe", "can not breathe", "cannot breathe", "short of breath", "breathing problem", "gasping"],
        Lang.HI: ["सांस नहीं आ रही", "सांस लेने में तकलीफ", "saans nahi aa rahi", "saans lene mein takleef"],
        Lang.KN: ["ಉಸಿರಾಟದ ತೊಂದರೆ", "ಉಸಿರು ಕಟ್ಟುತ್ತಿದೆ", "usiru kattuttide"],
    },
    C.STROKE_SIGNS: {
        Lang.EN: ["face drooping", "face is drooping", "slurred speech", "cant move one side", "one side weak", "sudden numbness"],
        Lang.HI: ["चेहरा टेढ़ा", "बोल नहीं पा रहे", "ek taraf kamzori"],
        Lang.KN: ["ಮುಖ ಓರೆ", "ಮಾತು ತೊದಲುತ್ತಿದೆ"],
    },
    C.HEAVY_BLEEDING: {
        Lang.EN: ["bleeding a lot", "wont stop bleeding", "heavy bleeding", "lot of blood"],
        Lang.HI: ["खून बह रहा", "बहुत खून", "khoon beh raha", "bahut khoon"],
        Lang.KN: ["ತುಂಬಾ ರಕ್ತ", "ರಕ್ತಸ್ರಾವ"],
    },
    C.UNRESPONSIVE: {
        Lang.EN: ["unconscious", "not responding", "fainted", "passed out", "not waking up"],
        Lang.HI: ["बेहोश", "behosh", "hosh nahi"],
        Lang.KN: ["ಪ್ರಜ್ಞೆ ತಪ್ಪಿದೆ", "ಎಚ್ಚರ ಇಲ್ಲ"],
    },
    C.SEIZURE: {
        Lang.EN: ["seizure", "fits", "convulsions", "shaking and not responding"],
        Lang.HI: ["दौरा पड़ा", "mirgi", "daura pada"],
        Lang.KN: ["ಫಿಟ್ಸ್", "ಮೂರ್ಛೆ ರೋಗ"],
    },
    C.SEVERE_ALLERGY: {
        Lang.EN: ["throat is swelling", "lips swelling", "allergic reaction and cant breathe"],
        Lang.HI: ["गला सूज", "gala sooj"],
        Lang.KN: ["ಗಂಟಲು ಊದಿದೆ"],
    },
    C.PREGNANCY_EMERGENCY: {
        Lang.EN: ["pregnant and bleeding", "water broke", "baby not moving"],
        Lang.HI: ["pregnant hai aur khoon", "पानी की थैली फट"],
        Lang.KN: ["ಗರ್ಭಿಣಿ ರಕ್ತ"],
    },
    C.POISONING: {
        Lang.EN: ["swallowed poison", "drank poison", "overdose", "took too many tablets"],
        Lang.HI: ["ज़हर", "zeher kha liya", "zahar"],
        Lang.KN: ["ವಿಷ ಕುಡಿದ"],
    },
    C.SELF_HARM_RISK: {
        Lang.EN: ["kill myself", "end my life", "want to die", "suicide"],
        Lang.HI: ["मरना चाहता", "मरना चाहती", "jaan dena"],
        Lang.KN: ["ಸಾಯಬೇಕು"],
    },
}

# Words that soften a match ("no chest pain") -> still flag, but URGENT not EMERGENCY.
NEGATIONS = {"no", "not", "dont", "without", "nahi", "नहीं", "ಇಲ್ಲ"}


def scan(text: str, lang: Lang) -> list[DangerSignMatch]:
    """Return every category matched in `text`.

    TODO(Part3) implement:
      1. norm = normalize_text(text)
      2. For EVERY category and EVERY language's phrases (callers code-mix, so
         do not only check `lang`): if phrase in norm -> candidate match.
         (Use word boundaries for short English phrases like "fits" so
         "benefits" does not match: re.search(rf"\\b{re.escape(p)}\\b", norm).)
      3. Negation check: if any NEGATIONS word appears within 3 tokens BEFORE
         the phrase -> tier=Tier.URGENT, else Tier.EMERGENCY.
      4. One DangerSignMatch per category (keep the highest tier).
    Complexity: ~150 phrases x 1 short sentence = trivial; no Aho-Corasick
    needed. If the list grows past ~5k phrases, build an Aho-Corasick automaton
    once at import time (good learning exercise, not needed for MVP).
    Must never raise on any input string (including empty).
    """
    raise NotImplementedError("Part 3 @Hardik: engine.danger_signs.scan")


_ = (DangerSignMatch, Tier, normalize_text)

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py + src/core/validate.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Hardik implement scan() in src/engine/danger_signs.py for
# Niva, a hospital voice receptionist. This is SAFETY-CRITICAL code.
# Rules: deterministic, no ML, no network, no LLM; check all languages'
# phrases regardless of the utterance lang; word boundaries for Latin-script
# phrases; negation lowers EMERGENCY to URGENT but never removes the match;
# one match per category with caller_words = the original text; never raise.
# Do NOT add any diagnosis or condition naming. Import only src.contracts and
# src.core.validate. Then list 15 test sentences (English, Hindi, Kannada,
# code-mixed, negated, and near-misses like "benefits") with expected output.
