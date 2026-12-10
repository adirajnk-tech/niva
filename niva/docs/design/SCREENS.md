# Screen & conversation design spec (Part 1 · @Adiraj)

Adiraj owns the *design* of what people see and hear. Aashish builds the screens, and Hardik wires the spoken lines (`src/engine/replies.py`). Change this file first, then tell them.

## 1. Staff dashboard (`/`)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ ■ EMERGENCY · 0:42 ago · "he has chest pain and he can't breathe"            │
│   Danger signs: chest pain, breathing difficulty · Location: Kuvempunagar,  │
│   near bus stand · Callback: ••••3210                      [ I'm on it ]    │
├──────────────────────────────────────────────────────────────────────────────┤
│ Niva · Reception                          ● live      Staff: Priya  [Start] │
├──────────┬───────────────┬──────────┬────────┬───────┬──────────────────────┤
│ Tier     │ State         │ Journey  │ Phone  │ Turns │ Updated              │
├──────────┼───────────────┼──────────┼────────┼───────┼──────────────────────┤
│ ■ EMERG. │ fast_track    │ emergency│ ••3210 │ 3     │ 2 s ago              │
│ ○ routine│ offering_slots│ booking  │ ••1122 │ 4     │ 5 s ago              │
│ ○ routine│ identifying   │ reschedul│ —      │ 1     │ 9 s ago              │
└──────────┴───────────────┴──────────┴────────┴───────┴──────────────────────┘
 Click a row → right panel: event timeline (time · actor · event · text)
```

Rules:
* The banner shows the **caller's own words**, the danger-sign categories, location and callback. It never shows a condition name.
* Emergency rows are always on top. Colour is never the only signal: use the "■ EMERG." text too.
* Readable from 1 metre away: 18 px base font, high contrast, works with keyboard only.
* Phones are masked to the last 4 digits on the list. Full numbers appear only in the banner's callback action.

## 2. Patient call page (`/call`)

```
        Niva · City Hospital
   [ English ] [ हिन्दी ] [ ಕನ್ನಡ ]

            ( ◉ Talk to Niva )        ← 96 px round button, pulses when live

   "I'm alerting our emergency team…"  ← live caption of Niva's last line
        [ Hang up ]    Prefer typing? →
```

## 3. Conversation design rules (for `replies.py`)
1. One question per turn. Spoken sentences under ~15 words.
2. Read times as "10:15 AM on 24 Dec". Offer at most 3 options, by ordinal ("first, second, third").
3. Confirm before booking anything. Read back doctor, department and time.
4. Emergency lines are fixed text, reviewed by a doctor. They are never generated.
5. Every greeting says "If this is an emergency, tell me now."
6. Hindi and Kannada lines are reviewed by native speakers before the demo.

## 4. Journey state chart (source of truth for `engine/state_machine.py`)

```mermaid
stateDiagram-v2
  [*] --> greeting
  greeting --> identifying: book / reschedule
  identifying --> identifying: phone, name
  identifying --> collecting: patient known (booking)
  identifying --> offering_slots: existing appointment found (reschedule)
  collecting --> offering_slots: department (+ day)
  offering_slots --> confirming: chose a slot
  confirming --> offering_slots: "no"
  confirming --> booked: "yes" (booking)
  confirming --> rescheduled: "yes" (reschedule)
  greeting --> fast_track: danger sign
  identifying --> fast_track: danger sign
  collecting --> fast_track: danger sign
  offering_slots --> fast_track: danger sign
  confirming --> fast_track: danger sign
  fast_track --> handed_off: staff take over
  identifying --> handed_off: asks for human / 3× not understood
  booked --> [*]
  rescheduled --> [*]
  handed_off --> [*]
```
