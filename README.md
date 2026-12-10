# Niva

**An AI hospital receptionist that books appointments and sends emergencies to a human first.**
Team PATRAO · CODERED'26 · JSS Science and Technology University, Mysuru

Niva answers patient calls in English, Hindi and Kannada. It books new appointments and reschedules existing ones. If a caller describes a danger sign ("chest pain", "can't breathe", "सीने में दर्द", "ಎದೆ ನೋವು"), it puts the call on the **Emergency Fast-Track**: staff see the caller's own words and location on screen right away, and a human takes over. The safety path is plain rules and never waits for an AI model.

We built the core from first principles: our own append-only journey log with crash recovery, an event-sourced state model, a deterministic danger-sign engine and an explicit conversation state machine. For the parts that would only teach us plumbing, we use a ready-made component: the **Pipecat** voice pipeline for WebRTC audio, voice detection and streaming speech-to-text and text-to-speech.

---

## Quickstart

```bash
git clone <your-repo-url> niva && cd niva
make install          # .venv + Python deps (+ web deps if npm is installed)
make system-test      # the scoreboard: who is blocked, what passes
make cli              # talk to Niva by typing (no audio needed)
make run              # API on http://localhost:8000
make web              # dashboard on http://localhost:3000  ·  call page at /call
```

Needs Python 3.11+, GNU make (use WSL or Git Bash on Windows), and Node 20+ for the web app. Copy `.env.example` to `.env` before using real speech or LLM services. By default `NIVA_LLM=fake`, so everything runs offline.

## What's in the MVP

| Journey | What happens | Proved by |
|---|---|---|
| 1. New patient books | phone → name → department/day → 3 slots → confirm → booked | `scripts/scenarios/01_new_booking.json` |
| 2. Returning patient reschedules | phone → finds their appointment → 3 new slots → confirm | `02_reschedule.json` |
| 3. Urgent symptom | danger sign → Emergency Fast-Track, alert with caller's words, **no booking, no LLM** | `03_emergency.json` |

Out of scope for now: 3D avatar, 3D hospital guide, Care Plan + medicine box (design ready in [`docs/hardware/IOT_MEDICINE_BOX.md`](docs/hardware/IOT_MEDICINE_BOX.md)), Claim Assist, PSTN phone numbers.

## Architecture at a glance

```
 voice/web ─▶ interface (Pipecat, FastAPI, Next.js) ─▶ engine (rules → intent → state machine → tools)
                                                          │                    │
                                                          ▼                    ▼
                                        storage (WAL journey log, SQLite HIS, live bus)
                                                          │
                                         core (codec · reducer · validation): pure functions
               all four talk ONLY through src/contracts.py
```

* [`ARCHITECTURE.md`](ARCHITECTURE.md): plain-English explanation + byte-level spec, diagrams, crash recovery
* [`CONTRIBUTING.md`](CONTRIBUTING.md): GitHub setup, 4-branch workflow, integration, release checklist
* [`PROMPTS.md`](PROMPTS.md): master prompt for AI coding agents
* [`docs/TEAM_KICKOFF.pdf`](docs/TEAM_KICKOFF.pdf): vision, scope, 48-hour learning plan, team rules

## 4-Person Ownership & Integration Matrix

| | **Part 1 · core** | **Part 2 · storage** | **Part 3 · engine** | **Part 4 · interface** |
|---|---|---|---|---|
| **Owner** | Adiraj Naik (team lead) | Pankaj | Hardik | Aashish |
| **Folder** | `src/core/`, `src/contracts.py`, `docs/design/` | `src/storage/` | `src/engine/` | `src/interface/`, `scripts/`, `Makefile` |
| **Builds** | record codec, event reducer, input validation, IDs; contract + screen design | write-ahead log, crash recovery, journey store, mock hospital DB, live bus | danger-sign rules, intent parser, state machine, tool executor, replies, orchestrator | **Pipecat wiring (ready-made component)**, FastAPI + WebSocket, Next.js dashboard + call page, CLI, system test |
| **Provides (contract)** | pure functions used by everyone | `JourneyStore`, `HospitalSystem`, `EventBus` | `Engine` | HTTP/WS API, voice line |
| **Consumes** | `contracts` only | `contracts`, `core` | `contracts`, `core`, storage **Protocols** | `Engine` Protocol; wires all in `app.py` |
| **Branch** | `feat/part1-core` | `feat/part2-storage` | `feat/part3-engine` | `feat/part4-interface` |
| **System-test stage** | 1 | 2 | 3 | 4 (+0 and 5 shared) |
| **Demo moment** | opening + safety Q&A | crash-recovery demo (kill + restart) | emergency call contrast | live dashboard during the emergency call |

## Safety guardrails (non-negotiable)

1. Danger-sign rules run first on every utterance. The LLM is never called on the emergency path.
2. Niva reports the caller's words and a danger-sign category. It **never names a condition**.
3. AI pre-alerts the team, and a human confirms any ambulance. Staff approve schedule changes.
4. Voice tone can raise an urgency tier but never lower one, and it can't trigger the Fast-Track on its own.
5. Any internal error hands the call to a human. A live call never just crashes.

## License

Choose one before the repo goes public (MIT is the usual choice for hackathon code).
