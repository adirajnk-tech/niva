<div class="cover">
<div class="kicker">Team PATRAO · CODERED'26 · JSS Science and Technology University, Mysuru</div>
<h1 class="title">Niva: Team Kickoff &amp; Learning Blueprint</h1>
<p class="sub">One shared mental model before anyone writes code. Read it fully (about 25 minutes), then do your 48-hour plan.</p>
<table class="owners">
<tr><th>Part</th><th>Owner</th><th>Folder</th><th>In one line</th></tr>
<tr><td>1 · core</td><td><b>Adiraj Naik</b> (lead)</td><td><code>src/core/</code></td><td>The rulebook: data formats, contract, screen &amp; conversation design</td></tr>
<tr><td>2 · storage</td><td><b>Pankaj</b></td><td><code>src/storage/</code></td><td>The ledger: crash-safe journey log + hospital appointment book</td></tr>
<tr><td>3 · engine</td><td><b>Hardik</b></td><td><code>src/engine/</code></td><td>The receptionist's brain: safety rules, understanding, decisions</td></tr>
<tr><td>4 · interface</td><td><b>Aashish</b></td><td><code>src/interface/</code></td><td>The doors and screens: voice (Pipecat), API, dashboard, test harness</td></tr>
</table>
</div>

## 1. The vision and exact scope

### What we are building
**Niva** is an AI receptionist for a hospital's phone and web line. It talks with patients in English, Hindi and Kannada. It does two everyday jobs, **booking** and **rescheduling** appointments. It also does one job that matters more than both: when a caller describes a **danger sign** ("chest pain", "can't breathe", "सीने में दर्द", "ಎದೆ ನೋವು"), Niva stops everything and puts the call on the **Emergency Fast-Track**. Staff instantly see the caller's own words and location on a screen, and a human takes over.

### The problem it solves
Hospital front desks are overloaded. Routine calls wait in the same queue as urgent ones, and an emergency can sit behind five people asking for a dermatology slot. Niva answers every call immediately, handles the routine ones end to end, and makes sure the urgent ones jump the queue to a person. It never tries to handle an emergency by itself.

### Strictly in scope for the MVP

| # | Journey | Done means |
|---|---|---|
| 1 | New patient books | phone → name → department/day → 3 slots → confirm → booked, written to disk |
| 2 | Returning patient reschedules | phone → finds their booking → 3 new slots → confirm → moved, atomically |
| 3 | Urgent symptom | danger sign → Fast-Track alert with caller's words, no booking, no AI model in the loop, staff acknowledge |
| + | Live staff dashboard | every call visible; red banner within ~1 s of a danger sign |
| + | Crash safety | kill the laptop's process mid-call, restart, and every journey is exactly as it was |

### Out of scope (written down so nobody builds it by accident)
3D receptionist avatar · 3D hospital guide · Care Plan and the ESP32 medicine box (the design is ready in `docs/hardware/IOT_MEDICINE_BOX.pdf`, for a hardware helper) · Claim Assist · real phone numbers (PSTN) · acoustic distress model · Postgres/Redis · logins and accounts. These are in the pitch as the roadmap. Mention them, demo none of them.

### What "done" looks like on demo day
`make system-test` prints six green stages. Then, live: a voice booking, a reschedule, and an emergency call that lights up the dashboard. Finally, we kill the server and restart it to show nothing was lost.

## 2. Tech stack and first-principles justification

**Our rule for build vs. buy:** we hand-build anything that teaches a real systems idea (durable logs, binary framing, event sourcing, state machines, concurrency). We use a ready-made component for plumbing that would take weeks and teach little (WebRTC, audio codecs, voice activity detection, speech model adapters).

| Choice | Why this, from first principles | Alternatives we rejected, and why |
|---|---|---|
| **Python 3.12** (backend) | The whole team is fluent in it, so time goes into ideas, not syntax. The `os` module exposes the real system calls (`open`, `write`, `fsync`, `ftruncate`), so the storage lessons are the same as in C. Its AI/speech ecosystem is the richest, and Pipecat is Python. | **C++**: maximum memory control, but a voice + web + AI stack in C++ is far too slow to build in our window. **Go**: great concurrency, but a weaker speech/AI ecosystem and nobody knows it yet. |
| **Memory control** | We don't need manual memory management. The data that matters lives on disk in a format *we* define byte by byte (`core/codec.py`), and RAM holds small per-call snapshots. | Hand-managed memory would add risk with no user-visible benefit. |
| **Concurrency model** | Threads plus one lock per store, and asyncio only at the edges (voice, WebSocket). The engine is synchronous and easy to reason about. The voice loop calls it with `asyncio.to_thread`, so audio never stalls. | All-async everywhere: harder for beginners to debug. Multiprocess: not needed for a few concurrent calls. |
| **pydantic v2** | Frozen, validated models make the contract executable. A typo in a field name fails loudly at the boundary instead of silently corrupting data. | Plain dicts: no validation. dataclasses: no parsing/validation. |
| **SQLite** (mock hospital DB) | A single file, zero setup, real ACID transactions, and a `UNIQUE` index that stops double-booking at the database level. | Postgres: better at scale, but setup cost on four laptops. It's the post-hackathon path, and only one file changes. |
| **Our own WAL** (journey log) | This is where we learn the most: framing, CRCs, fsync, torn writes, recovery. It's also what gives the pitch its audit trail and crash-safety demo. | Using SQLite for this too: it works, but we'd learn nothing about durability. |
| **FastAPI** | Type-hinted routes, native WebSocket support, automatic docs at `/docs`, and a test client for our system test. | Flask: no built-in async/WebSocket. Django: far too heavy. |
| **Pipecat** (ready-made component, wired by Aashish) | An open-source voice pipeline: WebRTC transport, voice activity detection, barge-in, and adapters for streaming speech-to-text and text-to-speech. We replace its "LLM brain" with our engine, so the safety path never waits for a model. | LiveKit Agents: more production-like but heavier to set up. Writing WebRTC + VAD ourselves: weeks of work for zero product value. |
| **Next.js** (thin) | Two pages only (dashboard and call page). Aashish knows React, and Pipecat ships a JS client for it. | A big UI framework or component library: more to learn, nothing gained for two pages. |
| **GNU make + GitHub Actions** | One command per job (`make system-test`) that runs identically on every laptop and in CI. | Ad-hoc scripts: everyone runs things slightly differently. |

**Tooling speed and learning ROI:** after `make install`, any teammate can go from a fresh clone to talking with Niva in the terminal (`make cli`) in under 5 minutes, with no audio, no API keys and no internet. That fast loop is worth more than any framework feature.

## 3. What each person must learn first (48-hour crash course)

**How to use this:** spend about 6 hours of the first day together on the shared block, then follow your personal track. Each track ends with a self-check. Before writing code for any TODO, paste the file into an AI agent with the *"Explain before I implement"* prompt from `PROMPTS.md`. Learn first, then build.

### Everyone (Day 1, first 6 hours)
| Topic | Why it matters here | Free resource |
|---|---|---|
| Git branches, merges, pull requests | 4 people, 4 branches, zero conflicts | learngitbranching.js.org (levels 1-4 of "Main" + "Remote") · *Pro Git* chapters 2-3, git-scm.com/book |
| Python type hints + pydantic models | `src/contracts.py` is the team's shared language | docs.pydantic.dev → "Models" · docs.python.org/3/library/typing.html |
| Protocols / interfaces (dependency injection) | How the engine uses storage without importing it | peps.python.org/pep-0544 (read the motivation section) |
| Event sourcing (log = truth, state = replay) | The core idea of the whole backend | martinfowler.com/eaaDev/EventSourcing.html |
| Our repo | Know where everything lives | Read `README.md`, then `ARCHITECTURE.md` Part A, then `src/contracts.py` top to bottom |

**Shared self-check:** explain to a teammate, without notes, why the engine never imports `src/storage`, and what `make system-test` stage 3 proves.

### Adiraj: Part 1 · core + design (lighter coding, more design)
Your code is small and pure (no files, no network), and you own the **contract** and the **design** of what people see and hear. It's the right part to learn on while leading the team.

| Learn | What you'll use it for | Free resource |
|---|---|---|
| Bytes, `struct.pack/unpack`, big-endian | The 14-byte record header in `codec.py` | docs.python.org/3/library/struct.html |
| Checksums (CRC32): what they catch and what they don't | Detecting torn writes | docs.python.org/3/library/zlib.html · Wikipedia "Cyclic redundancy check" (intro) |
| Pure functions and reducers | `reducer.apply_event`: state = fold(events) | redux.js.org → Fundamentals, Part 3 "State, Actions, and Reducers" (same idea, JS) |
| Unicode for Indian scripts (NFC, combining marks) | `normalize_text` must not break Hindi/Kannada | docs.python.org/3/howto/unicode.html |
| State charts | You own the journey diagram in `docs/design/SCREENS.md` | statecharts.dev (intro pages) · mermaid.js.org → State diagrams |
| Simple UI wireframing | The dashboard and call page specs Aashish builds from | excalidraw.com (free, no login) |

**Frameworks you need to know:** pydantic v2 (models, `model_copy`, `model_dump`), Mermaid syntax, Git as reviewer (you approve contract PRs).
**Self-check:** draw the 14-byte header on paper, then explain what happens if power fails after byte 9 of a record is written.

### Pankaj: Part 2 · storage
| Learn | What you'll use it for | Free resource |
|---|---|---|
| File descriptors, `os.open/os.write/O_APPEND` | The write-ahead log | docs.python.org/3/library/os.html → "File Descriptor Operations" |
| `fsync`, page cache, and why "written" ≠ "on disk" | Durable events | lwn.net/Articles/457667 ("Ensuring data reaches disk") |
| Write-ahead logging and crash recovery | `wal.recover()` | sqlite.org/wal.html · skyzh.github.io/mini-lsm (WAL chapter) |
| SQL transactions, `BEGIN IMMEDIATE`, unique indexes | No double-booking | sqlite.org/lang_transaction.html · sqlite.org/partialindex.html |
| Threads and locks | Store is called from voice + API threads | docs.python.org/3/library/threading.html (Lock) |
| Pub/sub pattern | The live dashboard feed (`bus.py`) | redis.io/docs → "Redis Pub/Sub" (concept; we build it in-process) |

**Frameworks you need to know:** Python `sqlite3` module (connections, parameters, transactions), `threading`, `pathlib`. No web framework.
**Self-check:** append 5 garbage bytes to a log by hand and predict exactly what `recover()` returns and how long the file is afterwards.

### Hardik: Part 3 · engine
| Learn | What you'll use it for | Free resource |
|---|---|---|
| Finite state machines | `state_machine.plan()` | statecharts.dev · Wikipedia "Finite-state machine" (examples) |
| Regular expressions + word boundaries | Danger-sign and intent rules | docs.python.org/3/howto/regex.html |
| Timeouts with `concurrent.futures` | Tools and the LLM must never hang a call | docs.python.org/3/library/concurrent.futures.html |
| LLM structured JSON output, temperature 0 | Slot extraction fallback only | platform.openai.com/docs → "Structured outputs" |
| Fail-safe design (when unsure, escalate to a human) | The safety rules | `src/engine/danger_signs.py` header + `ARCHITECTURE.md` B.9 |
| How people actually say things in Hinglish/Kanglish | Phrase lists that work on real calls | Ask family and friends to record 10 sentences each. This is your best dataset. |

**Frameworks you need to know:** pydantic models, the OpenAI Python SDK (only `extract()`), Python `re`. You do **not** touch Pipecat or FastAPI.
**Self-check:** on paper, walk the reschedule journey through `plan()` and list every tool call in order.

### Aashish: Part 4 · interface + the ready-made component
| Learn | What you'll use it for | Free resource |
|---|---|---|
| FastAPI routes, models, exception handlers | `api.py` | fastapi.tiangolo.com/tutorial (first 10 sections) |
| WebSockets (server + browser) | Live dashboard | fastapi.tiangolo.com/advanced/websockets · developer.mozilla.org → WebSocket API |
| asyncio vs threads, `to_thread`, `call_soon_threadsafe` | Bridging our sync engine into async audio | docs.python.org/3/library/asyncio-task.html |
| Pipecat: frames, processors, pipelines, SmallWebRTC transport | Wiring the ready-made component | docs.pipecat.ai → "Learn" section · github.com/pipecat-ai/pipecat (examples folder) |
| WebRTC basics (offer/answer, ICE) | Why `/api/offer` exists | webrtc.org/getting-started/overview |
| Next.js App Router basics | Two pages | nextjs.org/learn (first chapters) |
| GNU make, GitHub Actions | You own the build and CI | gnu.org/software/make/manual (intro) · docs.github.com/actions (quickstart) |

**Frameworks you need to know:** FastAPI + uvicorn, Pipecat (pin one version on Day 1!), Next.js + React hooks, `@pipecat-ai/client-js`. You're also the **integration owner**: you run the rehearsal merges.
**Self-check:** explain why calling `engine.handle()` directly inside a Pipecat `process_frame` (without `to_thread`) would make Niva's voice stutter.

## 4. Foundational engineering rules (before anyone codes)

1. **The contract is law.** All cross-module types, errors and interfaces live in `src/contracts.py`, frozen on Day 0. Changing it needs an Issue plus approval from all four members, and a version bump.
2. **Stay in your folder.** You edit only the folder you own. `make check` fails the build if a layer imports one it shouldn't.
3. **Errors are data at the edges.** Only `NivaError` subclasses cross module boundaries. Inside a live call nothing crashes: tool failures become `ToolResult(ok=False)`, and anything unexpected hands the call to a human.
4. **Safety rules first, always.** Danger-sign rules run before anything else. The AI model never decides emergencies, never names a condition, and never runs on the emergency path. Tier only goes up.
5. **Disk before memory before screen.** A fact is written to the log before the snapshot changes, and before any dashboard sees it. Critical facts are fsync'ed before Niva speaks.
6. **No premature optimisation.** JSON payloads, a linear phrase scan, one SQLite file and full-log replay at startup are all deliberately simple. Optimise only what the latency panel proves is slow. The speech services, not our code, dominate the ~600 ms budget.
7. **Direct end-to-end system testing.** We do **not** start by writing isolated unit-test boilerplate with mocks for every function. `make system-test` drives the *real* integrated pipeline (real files, real SQLite, real engine, real HTTP) through the three journeys, stage by stage. Why:
    * With four people building in parallel, the bugs that hurt are at the **seams** between layers. Mocks hide exactly those bugs, because each person mocks the other side the way they imagine it.
    * On Day 1 every stage says **BLOCKED by &lt;name&gt;**, so the test doubles as the team's live progress board.
    * One scenario JSON (for example `03_emergency.json`) is both the specification and the test. Adding a case means adding a few lines, not a new test file.
    * If a seam keeps breaking, add a stage assertion there. Tests follow real failures, not guesses.
8. **Definition of done** for any task: your stage passes, no previously passing stage fails, `make check` is clean, the PR template is filled in, and one teammate has looked at it.
9. **Communication** (we're in different places): post an async standup in the team chat by 10:00 every day. Use three lines: *done · next · blocked by*, and paste the SCOREBOARD. Hold a 20-minute call every second day. Ask for help after 45 minutes stuck, not after 4 hours.
10. **Secrets never go in Git.** API keys go in `.env` only. If a key is ever pushed, rotate it right away. Deleting the commit isn't enough.

## 5. Suggested timeline to Round 3 (28-29 Dec)

| Dates | Milestone | Gate |
|---|---|---|
| 10-11 Dec | Repo set up (CONTRIBUTING Part 1), everyone cloned, branches created | `make system-test` runs, stage 0 green |
| 11-13 Dec | 48-hour crash course (this document, section 3) | each person passes their self-check |
| 13-16 Dec | Core lands first; storage and engine build against it | stages 1-2 green |
| 16-21 Dec | Engine + interface; Pipecat voice wiring begins | stages 3-4 green |
| 22-24 Dec | Integration rehearsal, voice checklist, Hindi/Kannada review, doctor review of danger signs | all 6 stages green on `integration` |
| 25-27 Dec | Freeze `main` (bug fixes only), demo script, 5 timed rehearsals, fallback plan (text mode) | tag `v0.1-demo` |
| 28-29 Dec | Round 3 on campus | – |

Move the dates earlier if the Round 2 prototype defence comes first: Round 2 needs journeys 1 and 3 working in text mode plus this architecture.
