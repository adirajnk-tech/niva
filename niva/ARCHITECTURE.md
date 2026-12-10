# Niva Architecture

> **Niva** is an AI hospital receptionist for phone and web calls. It books and reschedules appointments, and it puts callers who report danger signs on an **Emergency Fast-Track** to a human. Built by Team PATRAO for CODERED'26.
>
> This document has two parts. **Part A** explains the system without jargon. **Part B** is the engineering specification. Code lives in `src/`; the shared contract is `src/contracts.py`.

---

## Part A: How Niva works, in plain English

### The analogy: a well-run hospital front desk

Picture the front desk of a small hospital. Four people work there, and each has one job.

| At the front desk | In Niva | Owner |
|---|---|---|
| **The receptionist** listens to the visitor, asks one question at a time, and decides what to do next. There is a laminated card on the desk: *"If a visitor says any of these words, press the red button first and ask questions later."* | `src/engine/` (the conversation brain + danger-sign rules) | Hardik |
| **The ledger**, a bound book written in pen. Every single thing that happens gets a new numbered line. Nothing is ever erased. | `src/storage/` (the write-ahead journey log + the hospital's appointment book) | Pankaj |
| **The rulebook and forms**: how to write a phone number, what a ledger line must contain, how to read the ledger back to know where every visitor stands. | `src/core/` (data formats, validation, the "read the ledger" rule) | Adiraj |
| **The doors, phones and the big screen behind the desk** that shows nurses every visitor in real time, with a red banner for emergencies. | `src/interface/` (voice line, web pages, live dashboard) | Aashish |

### Following one visitor through the desk

1. **A request comes in.** A caller speaks. The phone system (Pipecat, a ready-made component) turns their voice into text, the way a typist would take dictation.
2. **The safety card is checked first, every time.** Before the receptionist even thinks about appointments, they glance at the laminated card. If the caller said "chest pain" or "can't breathe" (in English, Hindi or Kannada), they press the red button: the nurses' screen flashes the caller's own words and location, and a human takes over. **The receptionist never guesses a diagnosis.**
3. **The request is understood and checked.** If it's a normal request, the receptionist works out what the caller wants ("book", "move my appointment") and checks the details. Phone numbers get read back in a standard form, and the department must be one that exists.
4. **It is written down permanently.** Before Niva says anything back, the new facts are written as new lines in the ledger. Important lines ("appointment booked", "emergency alert raised") are pressed hard into the page (forced onto the disk) so a power cut can't lose them.
5. **The appointment book is updated.** Booking a slot uses the hospital's appointment book, which has a strict rule: one patient per slot. If two callers grab the same 10:00 slot, the book itself refuses the second one, and Niva offers the next slot.
6. **The answer goes back.** The receptionist says one short sentence, and the voice system speaks it aloud.
7. **Getting things back out.** Want to know where any caller stands? Read their ledger lines from the top. If the power goes out mid-sentence, the half-written last line is crossed out at restart, and everything before it is still there. That is how Niva recovers from a crash.

---

## Part B: Systems specification

### B.1 Component boundaries and the dependency rule

```
                 ┌───────────────────────────────────────────────┐
                 │           src/contracts.py  (frozen)          │
                 │ enums · frozen models · errors · Protocols    │
                 └───────────────────────────────────────────────┘
                     ▲             ▲              ▲            ▲
                     │             │              │            │
          ┌──────────┴───┐  ┌──────┴───────┐ ┌────┴─────────┐ ┌┴────────────────────────┐
          │ core/ (P1)   │  │ storage/ (P2)│ │ engine/ (P3) │ │ interface/ (P4)         │
          │ codec        │◀─│ wal          │ │ danger_signs │ │ api (FastAPI + WS)      │
          │ reducer      │◀─│ journey_store│ │ intent       │ │ voice_pipeline (Pipecat)│
          │ validate     │◀─┼──────────────┼─│ state_machine│ │ text_cli · web/ (Next)  │
          │ ids          │  │ his_mock     │ │ executor     │ │                         │
          └──────────────┘  │ bus          │ │ orchestrator │ │ app.py = composition    │
                            └──────▲───────┘ └──────▲───────┘ │ root (imports all four) │
                                   │ implements     │ uses     └───────────┬─────────────┘
                                   │ JourneyStore,  │ JourneyStore,        │ injects
                                   │ HospitalSystem,│ HospitalSystem       │ concrete objects
                                   │ EventBus       │ (Protocols only)     │
                                   └────────────────┴──────────────────────┘
```

Rules (machine-checked by `scripts/check_boundaries.py`, step 0 of `make system-test`):

| Layer | May import | Must NOT import |
|---|---|---|
| `contracts` | stdlib, pydantic | anything in `src/` |
| `core` | `contracts` | storage, engine, interface; I/O libs (`sqlite3`, `fastapi`, `openai`…) |
| `storage` | `contracts`, `core` | engine, interface |
| `engine` | `contracts`, `core` | **storage** (it receives a `JourneyStore` via `__init__`), interface |
| `interface` | `contracts`, `core` | storage/engine, **except `interface/app.py`** |

```mermaid
flowchart LR
  subgraph C[src/contracts.py]
    P1[JourneyStore Protocol]:::p
    P2[HospitalSystem Protocol]:::p
    P3[EventBus Protocol]:::p
    P4[Engine Protocol]:::p
  end
  core[core/ · Adiraj<br/>codec · reducer · validate]
  storage[storage/ · Pankaj<br/>WAL · FileJourneyStore · SQLite HIS · bus]
  engine[engine/ · Hardik<br/>rules · intent · state machine · executor]
  iface[interface/ · Aashish<br/>FastAPI · Pipecat · Next.js · harness]
  root[interface/app.py<br/>composition root]
  storage -- implements --> P1 & P2 & P3
  engine -- implements --> P4
  engine -- calls via --> P1 & P2
  iface -- calls via --> P4
  storage --> core
  engine --> core
  root -. wires .-> storage & engine & iface
  classDef p fill:#eef,stroke:#88a
```

### B.2 End-to-end request lifecycle

```
 caller voice
     │  WebRTC (Pipecat SmallWebRTCTransport)
     ▼
 [interface] Pipecat: VAD → streaming STT ──TranscriptionFrame──▶ NivaBrain (FrameProcessor)
     │                                                              │ asyncio.to_thread
     ▼                                                              ▼
 [engine] orchestrator.handle(Utterance)
     1  store.append(UTTERANCE_RECEIVED) ─────────────────▶ [storage] WAL write (page cache)
     2  danger_signs.scan()  < 1 ms, rules only
          └─ EMERGENCY? ──yes──▶ skip LLM, plan FAST_TRACK, ALERT_RAISED ──▶ WAL write + fsync
     3  intent.parse()  rules → (LLM only if rules miss, 700 ms timeout)
     4-6 planner loop: plan → executor.run(tools) ──▶ [storage] SQLite HIS (BEGIN IMMEDIATE)
                                                        └─ fold results as events ─▶ WAL
     7  replies.render() → REPLY_SPOKEN (+ JOURNEY_ENDED) ─▶ WAL (+ fsync if durable)
     │                                   each append ─▶ reducer.apply_event ─▶ bus.publish
     ▼                                                                        │
 [interface] TTSSpeakFrame → streaming TTS → WebRTC → caller hears reply      ▼
                                                     /ws/dashboard → staff screen (red banner)
```

```mermaid
sequenceDiagram
  autonumber
  participant Caller
  participant P as Pipecat (STT/TTS)
  participant E as Engine (orchestrator)
  participant R as Danger-sign rules
  participant S as JourneyStore (WAL)
  participant H as HIS (SQLite)
  participant D as Staff dashboard
  Caller->>P: speech
  P->>E: TranscriptionFrame → Utterance
  E->>S: append UTTERANCE_RECEIVED
  E->>R: scan(text)
  alt danger sign = EMERGENCY
    E->>S: append ALERT_RAISED (fsync)
    S-->>D: bus → WebSocket: red banner (caller's words, category, location)
    E-->>P: "I'm alerting our emergency team… where are you?"
  else routine
    E->>E: intent.parse (rules, LLM fallback)
    loop planner loop (≤ 6)
      E->>H: tool call (find_patient / find_slots / book …)
      H-->>E: result
      E->>S: append result events
    end
    E-->>P: reply text
  end
  P-->>Caller: synthesized speech
```

### B.3 Data model: event sourcing

The truth is an **append-only log of `JourneyEvent`s**. Current state (`JourneySnapshot`) is never written directly. It is always derived:

```
snapshot = fold(core.reducer.apply_event, initial(journey_id), events_in_seq_order)
```

* `seq` is per journey, starts at 1, and has no gaps. The reducer rejects gaps and duplicates with `ContractViolation`.
* `Tier` is **monotonic**: `apply_event` takes `max(old, new)`. Tone can raise a tier to URGENT at most. Only the danger-sign rules reach EMERGENCY.
* `EmergencyAlert` has no condition/diagnosis field, and `extra="forbid"` makes adding one at runtime impossible.

### B.4 Byte-level record layout (`core/codec.py`)

All journeys share one file, `data/journeys.wal`, as a sequence of records:

```
offset  size  field     value / meaning
0       4     magic     b"NV01"  (resync point; visible in `xxd`)
4       1     version   0x01
5       1     flags     0x00 (reserved: compression, encryption)
6       4     length    u32 big-endian, payload byte count (≤ 1 MiB)
10      4     crc32     u32 big-endian, zlib.crc32(payload)
14      N     payload   canonical JSON of JourneyEvent, UTF-8
                        (sort_keys, no spaces, ensure_ascii=False)
```

Example: a 150-byte payload occupies 164 bytes. The struct format is `">4sBBII"`.

### B.5 In-memory structures (`storage/journey_store.py`)

| Structure | Type | Purpose | Cost |
|---|---|---|---|
| `_snaps` | `dict[jid, JourneySnapshot]` | current state per call | O(1) get |
| `_events` | `dict[jid, list[JourneyEvent]]` | history for dashboards and replay | O(1) append, O(k) slice by `after_seq` |
| `_lock` | `threading.Lock` | serialises seq assignment + WAL append + reduce | one writer at a time |
| HIS | SQLite (WAL mode), `UNIQUE(slot_id) WHERE status='booked'` | appointment book | index range scan for slots |

### B.6 Disk I/O lifecycle and durability

```
append(ev):  lock → seq = last+1 → os.write(O_APPEND) → [fsync if ev.type ∈ DURABLE_EVENTS]
             → reducer.apply_event → unlock → bus.publish (best-effort)
```

* **Durable events** (fsync before Niva speaks): `JOURNEY_STARTED, ALERT_RAISED, ALERT_ACKNOWLEDGED, APPOINTMENT_BOOKED, APPOINTMENT_RESCHEDULED, HANDOFF_REQUESTED, JOURNEY_ENDED`.
* Everything else is page-cache only. It survives a process crash but not a power cut, and every such event can be recomputed or safely lost.
* **Order is disk → memory → bus.** The dashboard never shows something that is not on disk.
* New log file: also `fsync` the parent directory, otherwise the file entry itself can vanish after a crash.

### B.7 Crash recovery

On startup, `WriteAheadLog.recover()` reads the file and calls `codec.decode_all()`, which stops at the first record that is short (`TornRecord`) or fails its CRC.

| What the bytes at the stop point look like | Meaning | Action |
|---|---|---|
| Nothing valid after it | torn tail (crash mid-write) | `ftruncate` to the valid prefix, fsync, continue |
| A later record decodes cleanly | damage in the middle (disk/bit-rot/manual edit) | raise `StorageCorrupted`; never drop good data silently |

Then the store groups events by `journey_id` and replays each through the reducer. `make system-test` stage 2 appends garbage to a live log, and stage 5 restarts the whole app without `close()`. Both must give byte-identical state.

### B.8 Complexity and trade-offs

| Operation | Time | Space | Note |
|---|---|---|---|
| danger-sign scan | O(P·L) ≈ 150 phrases × 1 sentence | O(1) | switch to Aho-Corasick past ~5k phrases |
| store.append | O(1) + fsync (≈0.1–10 ms SSD) | O(1) | fsync only for durable events |
| store.get | O(1) | – | snapshots kept in RAM |
| startup replay | O(total log bytes) | O(events) | fine for a hackathon; add snapshots + log rotation later |
| find_slots | O(log n + k) index scan | – | `slots_by_start` index + anti-join on bookings |
| book | O(log n) | – | DB constraint stops races, not Python checks |

### B.9 Bottlenecks and how we answer them

1. **Speech latency dominates.** STT finalisation, then TTS first audio, take hundreds of ms, while our own engine takes about 1–5 ms per turn. The pitch target is ~600 ms to first audio (~450 ms perceived, p50). Per-stage timings are recorded in `EngineReply.timings_ms` for the latency panel.
2. **The LLM is the slowest optional hop.** It is used only when rules can't parse a turn, with a 700 ms timeout, and **never** on the emergency path. Stage 3 asserts zero LLM calls during the emergency journey.
3. **fsync per durable event.** At most a few per call, so it doesn't matter at our scale. Group commit (`WriteAheadLog.sync()`) exists if it ever does.
4. **Single process, in-process bus, Python GIL.** Fine for a demo with a handful of concurrent calls. The scale-out path is `RedisBus` and a separate voice worker process, and nothing outside `app.py` changes.
5. **SQLite single writer.** `BEGIN IMMEDIATE` serialises bookings, which is correct and fast enough. Postgres is the post-hackathon path behind the same `HospitalSystem` Protocol.

### B.10 Stack (MVP)

| Layer | Choice | Fallback |
|---|---|---|
| Voice transport + VAD + barge-in | **Pipecat** (ready-made), SmallWebRTC in the browser | text mode (`/journeys/{id}/turns`, `make cli`) |
| Streaming STT / TTS | Indic-capable services via hackathon perk credits (choose and pin in Part 4) | English-only services |
| Brain | our engine: rules + state machine; LLM only for slot extraction | `FakeLLM` (rules only) |
| Storage | hand-built WAL + SQLite mock HIS | – |
| API | FastAPI + WebSocket | – |
| Frontend | Next.js (thin): staff dashboard + call page | `make cli` |

Out of MVP scope (documented for later, not built): 3D receptionist avatar, 3D hospital guide, Care Plan + ESP32 medicine box (see `docs/hardware/IOT_MEDICINE_BOX.md`), Claim Assist, phone-number (PSTN) calls, acoustic distress model, Postgres, Redis.
