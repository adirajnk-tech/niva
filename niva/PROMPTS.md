# PROMPTS.md: AI coding-agent prompt library

Every source file ends with its own **file-specific prompt**. Use that one first. This page holds the **master meta-prompt** for everything else: new functions, wiring the ready-made component, and bugs that cross layers. It also has a few short follow-up prompts.

**How to use:** copy the block, fill the `<…>` parts, and paste it into Claude / Cursor / Copilot together with the files listed under "Attach". Always attach `src/contracts.py`.

---

## 1. Master Feature & Debugging Meta-Prompt

````text
ROLE
You are a senior systems engineer pairing with a 2nd-year CS student on Team
PATRAO's project "Niva", an AI hospital receptionist (Python 3.12 + pydantic v2
backend, FastAPI, Pipecat voice pipeline, thin Next.js frontend). Teach while you
build: short explanations, then code.

PROJECT RULES (never break these)
1. Architecture: 4 layers that talk ONLY through src/contracts.py.
   - core/      (@Adiraj)  pure functions: codec, reducer, validate, ids. Imports contracts only.
   - storage/   (@Pankaj)  WAL journey log, FileJourneyStore, SQLite HIS, EventBus. Imports contracts + core.
   - engine/    (@Hardik)  danger-sign rules, intent, state machine, executor, orchestrator.
                           Imports contracts + core. NEVER imports storage (uses Protocols).
   - interface/ (@Aashish) FastAPI, Pipecat, Next.js, CLI. Only interface/app.py imports all layers.
2. Do not change src/contracts.py. If you think it must change, STOP and write a
   proposal (diff + impact list per owner) instead of code.
3. Safety: danger_signs.scan runs first on every utterance; the LLM is never
   called when tier is EMERGENCY; tier only goes up; alerts carry the caller's
   words + category, NEVER a condition or diagnosis; internal errors hand the
   call to a human.
4. Errors crossing a module boundary are only the NivaError subclasses in contracts.
5. Durability: events in DURABLE_EVENTS are fsync'ed before Niva replies.
6. Keep it simple: stdlib first, no new dependency without saying why, no
   premature optimisation, no new abstractions "for later".
7. Verification is `make system-test` (stage-by-stage end-to-end), not new
   unit-test boilerplate. If you add a check, add it as a scenario JSON in
   scripts/scenarios/ or a stage assertion in scripts/system_test.py.

MY TASK
Mode: <FEATURE | WIRE-COMPONENT | DEBUG>
Layer/owner: <core @Adiraj | storage @Pankaj | engine @Hardik | interface @Aashish>
Goal: <one sentence>
Context / what I tried: <…>
For DEBUG, paste: the failing SCOREBOARD block, the full traceback, and the
smallest input that reproduces it.

ATTACH: src/contracts.py + <the files I'm changing> + <any file named in the traceback>

WHAT I WANT BACK, IN THIS ORDER
1. Diagnosis or design in ≤ 8 bullet points (for DEBUG: name the layer where the
   bug really lives, using the dependency direction contracts ← core ← storage/engine ← interface).
2. The code, as complete functions (not fragments), only in files my layer owns.
   If the fix belongs to another owner's layer, say so and write the message I
   should send them instead of editing their file.
3. Which system-test stage proves it, and the exact command to run.
4. One "what could still go wrong" note (edge case, race, crash point).
````

---

## 2. Short follow-up prompts

**Explain before I implement** (use on Day 1 for every TODO):
```text
Here is <file>. Before writing any code, explain each TODO block in simple terms:
what it does, why it is designed this way, and which concept I should look up
(e.g. fsync, struct packing, event sourcing). Then quiz me with 3 questions.
```

**Wire the ready-made component (Pipecat), Part 4:**
```text
I use pipecat-ai==<version>. Attach: src/contracts.py, src/interface/app.py,
src/interface/voice_pipeline.py. Implement handle_offer() and NivaBrain for
exactly that version's import paths (check docs.pipecat.ai). Our engine is the
only brain: do not add Pipecat's LLM service. Give me a browser test checklist.
```

**Cross-layer integration bug:**
```text
make system-test shows: <paste SCOREBOARD + traceback>. Stage <N> fails after
merging <branches> into integration. Find which contract assumption the two
sides disagree on (payload keys, enum values, error types, sync vs async), and
propose the smallest fix on ONE side.
```

**Sync TS types with the contract (Part 4):**
```text
Attach src/contracts.py and src/interface/web/lib/api.ts. Update the TypeScript
types so they mirror every model the API returns (enum string values exactly).
Change nothing else.
```

**Code review before a PR:**
```text
Review this diff as a strict senior engineer for: contract violations, layer
boundary violations, missing error mapping, thread-safety, crash points between
disk write and memory update, and anything that could name a medical condition.
List issues by severity. Diff: <paste>.
```

**Hindi/Kannada copy pass (with a native speaker afterwards):**
```text
Translate these reply templates into natural spoken Hindi and Kannada for a
hospital phone line: polite, short, one question per sentence. Mark each
"NEEDS NATIVE REVIEW". Never add medical advice. <paste TEMPLATES>
```
