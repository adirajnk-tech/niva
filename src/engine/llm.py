"""
================================================================================
 NIVA  ·  src/engine/llm.py  ·  LLM client (slot extraction ONLY)
================================================================================
 Owner        : @Hardik  (Part 3 · engine)
 Responsibility: The ONE place Niva talks to a language model. Used only for
                free-form understanding in intent.parse() step 7.
 Inputs       : utterance text + compact context
 Outputs      : dict like {"intent": "book", "fields": {"department": "..."}}
 Depends on   : src.contracts (+ the `openai` SDK for the real client)
 Status       : FakeLLM complete; OpenAILLM is TODO(Part3).

 WHAT THE LLM IS NOT ALLOWED TO DO (pitch guardrails):
   * decide emergencies (rules do that, before the LLM is even called)
   * name a condition, give medical advice, or estimate costs
   * call tools directly (it returns JSON; the state machine decides)
 Config via env: NIVA_LLM=fake|openai, NIVA_LLM_MODEL=<small, fast model
 from the hackathon perk>, OPENAI_API_KEY. Check the perk's actual model names
 and credits before relying on them.
================================================================================
"""
from __future__ import annotations

import os
from typing import Any, Protocol

from src.contracts import JourneySnapshot


class LLMClient(Protocol):
    calls: int

    def extract(self, text: str, snap: JourneySnapshot, timeout_s: float = 0.7) -> dict[str, Any]: ...


class FakeLLM:
    """Deterministic stand-in used by `make system-test` and offline dev.
    Counts calls so the system test can PROVE the emergency path made zero."""

    def __init__(self) -> None:
        self.calls = 0

    def extract(self, text: str, snap: JourneySnapshot, timeout_s: float = 0.7) -> dict[str, Any]:
        self.calls += 1
        return {"intent": "unknown", "fields": {}}


class OpenAILLM:
    SYSTEM_PROMPT = (
        "You extract booking information for a hospital receptionist. "
        "Return ONLY JSON: {\"intent\": one of [book, reschedule, provide_info, "
        "choose_slot, affirm, deny, ask_human, unknown], \"fields\": {department?, day?, name?}}. "
        "Never give medical advice or name a condition."
    )

    def __init__(self) -> None:
        self.calls = 0
        self.model = os.environ.get("NIVA_LLM_MODEL", "")

    def extract(self, text: str, snap: JourneySnapshot, timeout_s: float = 0.7) -> dict[str, Any]:
        """TODO(Part3): call the chat completions API with response_format JSON,
        temperature 0, the SYSTEM_PROMPT, and a user message containing `text`
        plus snap.state / snap.collected. Enforce timeout_s (SDK timeout arg).
        Validate the result shape; on any error raise contracts.ToolTimeout or
        return {"intent": "unknown", "fields": {}}. Increment self.calls."""
        raise NotImplementedError("Part 3 @Hardik: OpenAILLM.extract")


def make_llm() -> LLMClient:
    return OpenAILLM() if os.environ.get("NIVA_LLM", "fake") == "openai" else FakeLLM()

# AI CODING AGENT PROMPT: implement OpenAILLM.extract() per its docstring using
# the official `openai` Python SDK. Hard limits: temperature 0, JSON output
# only, timeout_s enforced, never raise anything except contracts.ToolTimeout,
# never let the model choose tools or emergencies. Import only src.contracts,
# os, json and openai.
