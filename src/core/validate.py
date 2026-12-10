"""
================================================================================
 NIVA  ·  src/core/validate.py  ·  Input normalisation & validation
================================================================================
 Owner        : @Adiraj  (Part 1 · core)
 Responsibility: Clean up messy human input (spoken numbers, mixed scripts)
                into canonical values before anything is stored or booked.
 Inputs       : raw strings from STT or the text harness
 Outputs      : canonical strings, or InvalidInput
 Depends on   : src.contracts ONLY (+ stdlib re, unicodedata)
 Used by      : engine.intent (@Hardik), storage.his_mock (@Pankaj)
 Status       : SKELETON. Implement the 2 TODO(Part1) functions.
================================================================================
"""
from __future__ import annotations

import re
import unicodedata

from src.contracts import InvalidInput

# Spoken digits STT may hand us as words. Extend with Hindi/Kannada words.
DIGIT_WORDS = {
    "zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    # Hindi (romanised + Devanagari) and Kannada examples: complete these
    "shunya": "0", "ek": "1", "do": "2", "teen": "3", "char": "4",
    "शून्य": "0", "एक": "1", "दो": "2", "तीन": "3", "चार": "4",
    "ಸೊನ್ನೆ": "0", "ಒಂದು": "1", "ಎರಡು": "2", "ಮೂರು": "3", "ನಾಲ್ಕು": "4",
}


def normalize_text(text: str) -> str:
    """Lowercase, NFC-normalise, collapse whitespace, strip punctuation that is
    not part of a word. Keeps Devanagari and Kannada letters and their vowel
    signs (combining marks) intact.

    TODO(Part1) implement:
      1. unicodedata.normalize("NFC", text).casefold()
      2. DELETE apostrophes (' and ’) so "can't" -> "cant", "won't" -> "wont"
         (the danger-sign list is written that way; "can t" would never match).
      3. Replace every other char whose unicodedata.category starts with "P"
         (punctuation) with a space. Do NOT drop category "M" (marks): in Hindi
         and Kannada vowel signs are marks, and dropping them changes the word.
      4. Collapse runs of whitespace with re.sub(r"\\s+", " ", ...).strip()
    Edge cases: empty string -> "", emoji -> keep or drop (doesn't matter, be consistent).
    WHY: the danger-sign matcher and intent rules compare normalised text, so
    "Chest-pain!!" and "chest pain" must look identical.
    """
    raise NotImplementedError("Part 1 @Adiraj: core.validate.normalize_text")


def normalize_phone_in(raw: str) -> str:
    """Turn what a caller said into an Indian E.164 mobile number.

    Examples that must work:
      "98765 43210"                       -> "+919876543210"
      "+91-98765-43210"                   -> "+919876543210"
      "nine eight seven six five four three two one zero" -> "+919876543210"
      "09876543210"                       -> "+919876543210"

    TODO(Part1) implement:
      1. Map each word through DIGIT_WORDS; keep existing digits; drop everything else.
         Also handle Devanagari digits (०-९) and Kannada digits (೦-೯): unicodedata.digit().
      2. Strip a leading "91" if 12 digits, a leading "0" if 11 digits.
      3. Must be exactly 10 digits starting with 6, 7, 8 or 9, else raise
         InvalidInput("phone", raw=raw). The engine then asks the caller again.
    Edge case: "double nine" / "triple five" (very common in Indian English):
    support "double"/"triple" as multipliers for the next digit word.
    """
    raise NotImplementedError("Part 1 @Adiraj: core.validate.normalize_phone_in")


_ = re  # used by your implementation

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Adiraj implement normalize_text() and normalize_phone_in()
# in src/core/validate.py for Niva, a hospital voice receptionist that hears
# English, Hindi and Kannada. Follow each TODO(Part1) docstring exactly.
# Rules: stdlib only (re, unicodedata) + src.contracts.InvalidInput; keep
# combining marks (category M) so Devanagari/Kannada words survive; support
# "double"/"triple" digit words; never guess a number: raise InvalidInput.
# Then list 12 tricky inputs (mixed scripts, STT mistakes like "for" for 4)
# and what each should return, so I can check them by hand.
