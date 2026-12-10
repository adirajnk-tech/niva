"""
================================================================================
 NIVA  ·  src/engine/executor.py  ·  Execution engine (runs planned tool calls)
================================================================================
 Owner        : @Hardik  (Part 3 · engine)
 Responsibility: Execute Plan.tool_calls against the HospitalSystem with a
                timeout each, convert every failure into a ToolResult (never an
                exception), and log TOOL_CALLED / TOOL_RESULT events.
 Inputs       : list[ToolCall], HospitalSystem, JourneyStore, journey_id
 Outputs      : list[ToolResult]
 Depends on   : src.contracts
 Used by      : engine/orchestrator.py (step 4)
 Status       : SKELETON. Implement run().

 WHY never raise: a voice call cannot show a stack trace. A failed tool must
 turn into a spoken recovery ("That slot was just taken. The next one is
 10:30, shall I book it?"). The executor's job is to make failures DATA.
================================================================================
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from src.contracts import HospitalSystem, JourneyStore, ToolCall, ToolResult

TOOL_TIMEOUT_S = 1.5        # the HIS is local SQLite in the MVP; a real HIS may be slow
_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="niva-tool")


def run(calls: list[ToolCall], his: HospitalSystem, store: JourneyStore,
        journey_id: str) -> list[ToolResult]:
    """TODO(Part3) implement, for each call IN ORDER (later calls may depend on
    earlier ones, e.g. register_patient then find_slots):

      1. store.append(journey_id, TOOL_CALLED, "niva", {"name":..., "args":...})
      2. fn = getattr(his, call.name)   # "raise_alert" is NOT a HIS tool:
                                        # the orchestrator handles alerts itself
      3. args = dict(call.args); for find_slots convert args["on_or_after"]
         from ISO string to datetime (plans keep args JSON-safe for the log).
         fut = _POOL.submit(fn, **args); data = fut.result(TOOL_TIMEOUT_S)
      4. Map outcomes:
           success         -> ToolResult(ok=True, data=<JSON-safe result>): model_dump(mode="json")
                              for a model, each item for a list, None stays None
           SlotTaken       -> ok=False, error_code="slot_taken"
           NotFound        -> ok=False, error_code="not_found"
           InvalidInput    -> ok=False, error_code="invalid_input"
           TimeoutError    -> ok=False, error_code="tool_timeout"
           any other error -> ok=False, error_code="internal" (and log it)
      5. Measure elapsed_ms with time.perf_counter(); append TOOL_RESULT.
      6. If a call fails, STOP (do not run the rest) and return what you have.
    """
    raise NotImplementedError("Part 3 @Hardik: engine.executor.run")


# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Hardik implement run() in src/engine/executor.py for Niva.
# Follow the 6 steps in the docstring. Rules: never raise to the caller; every
# outcome becomes a contracts.ToolResult; per-call timeout via the shared
# ThreadPoolExecutor; stop at the first failure; log TOOL_CALLED and
# TOOL_RESULT through the JourneyStore Protocol (do not import storage/).
# Import only src.contracts and the stdlib.
