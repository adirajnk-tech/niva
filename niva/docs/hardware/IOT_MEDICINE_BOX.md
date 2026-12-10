<div class="cover">
<div class="kicker">Niva Care Plan Plus · Hardware build brief · Team PATRAO · CODERED'26</div>
<h1 class="title">Niva Smart Medicine Box (ESP32)</h1>
<p class="sub">What it is, what it does, how to wire it, how it talks to Niva, and how to test it. Written so someone who knows electronics can build it from this document alone, and so our team can understand and present it without building it ourselves.</p>
<table class="owners">
<tr><th>Status</th><td>Design ready · <b>not part of the software MVP</b> · demo fallback = simulated box on the dashboard</td></tr>
<tr><th>Team contacts</th><td>Adiraj Naik (design, product decisions) · Pankaj (backend connection)</td></tr>
<tr><th>Rough parts cost</th><td>about ₹1,000-1,500 per prototype (estimate; check current prices before buying)</td></tr>
</table>
</div>

## 1. What the box is, in one paragraph

A small pill organiser with **4 lidded compartments** (morning, afternoon, evening, night). At each dose time, the right compartment's **LED lights up and a buzzer beeps**. When the patient **opens that lid**, a magnet sensor notices, the beeping stops, and the box tells the hospital's Niva system "dose compartment opened". If the lid stays shut, Niva sends a **WhatsApp reminder**. If a dose the doctor flagged as critical is still missed, a **human care coordinator** is alerted. With the patient's consent, family members can get updates too. The schedule comes **exactly as hospital staff entered the prescription**. The box never changes, calculates or interprets doses.

## 2. What will happen: the patient's day, step by step

| Time | What the patient experiences | What happens inside |
|---|---|---|
| Discharge | Staff hand over the box, already paired to the patient. Plugged in at home, the LED blinks green twice. | Staff entered the prescription in Niva. The backend published the schedule to the box, and the box saved it in its own memory. |
| 08:00 | The "morning" compartment glows and beeps softly. | The box's own clock says a dose is due. No internet is needed for this. |
| 08:03 | Patient opens the morning lid and takes the tablets. Beeping stops. | Reed switch: lid opened → the box sends `dose_opened` to the backend → the dose is marked **taken (lid opened)**. |
| 14:00 | Afternoon compartment glows; patient is out. | Beeps for up to 10 min, then pauses and retries every 5 min. |
| 14:15 | Patient gets a WhatsApp message: "Reminder: your 2 PM medicine from the afternoon compartment." | Backend: dose not opened after the reminder window → WhatsApp template message. |
| 14:45 | (critical dose only) A care coordinator calls the patient. | Backend: still not opened → **care coordinator alert** on the staff dashboard. Family gets an update only if the patient agreed. |
| Night, Wi-Fi down | Box still beeps at 21:00. | Schedule and clock live on the box. Events queue in memory and are sent when Wi-Fi returns. |

**What it can and cannot know (say this honestly in the pitch):** the box knows a lid was **opened** at a certain time. It does **not** know the pill was swallowed, or that the right pill was taken. It's a reminder and adherence signal, not proof.

## 3. Block diagram

```
     ┌────────────────────────── Niva Smart Medicine Box ───────────────────────────┐
     │                                                                              │
     │  4 × reed switch ──▶ GPIO 32,33,25,26 ┐          ┌──▶ GPIO 16,17,18,19 ──▶ 4 × LED
     │  (magnet in each lid)                 │          │       (220 Ω each)       (one per lid)
     │                                       ▼          │                             │
     │  "OK / snooze" button ─▶ GPIO 27 ─▶  ESP32  ─────┼──▶ GPIO 23 ─▶ BC547 ─▶ buzzer
     │                                    DevKit V1     │                             │
     │  DS3231 RTC (optional) ◀─ I2C 21/22 ─▶  │        └──▶ GPIO 2 = on-board status LED
     │                                         │                                     │
     │  5 V USB adapter ─▶ VIN/5V   (optional battery: 18650 + TP4056 + 5 V boost)   │
     └─────────────────────────────────────────┼────────────────────────────────────┘
                                               │ Wi-Fi · MQTT over TLS (port 8883)
                                               ▼
                         MQTT broker (Mosquitto self-hosted, or a free-tier cloud broker)
                                               │
                                               ▼
                    Niva backend: device gateway ─▶ journey/care log ─▶ staff dashboard
                                               └─▶ WhatsApp reminders · care-coordinator alerts
```

## 4. Bill of materials (one prototype)

| # | Part | Qty | Notes | Approx. ₹ (estimate) |
|---|---|---|---|---|
| 1 | ESP32 DevKit V1 (30-pin, ESP-WROOM-32) | 1 | Wi-Fi + plenty of GPIO | 350-450 |
| 2 | Reed switch (normally open, glass, 2-pin) + small neodymium magnet | 4 + 4 | magnet glued in lid, switch in wall | 80-160 total |
| 3 | 5 mm LEDs (one colour per compartment, or all white) | 4 | | 10 |
| 4 | Resistors 220 Ω (LEDs), 1 kΩ (transistor base) | 4 + 1 | | 10 |
| 5 | Active buzzer, 5 V | 1 | "active" = beeps on DC, no tone code needed | 20-40 |
| 6 | BC547 (or 2N2222) NPN transistor + 1N4148 diode | 1 + 1 | buzzer draws more than a GPIO should supply | 10 |
| 7 | Tactile push button (12 mm) | 1 | OK / snooze | 10 |
| 8 | DS3231 RTC module with coin cell (optional but recommended) | 1 | keeps exact time through power cuts | 150-250 |
| 9 | 4-compartment pill organiser with lids (or 3D-printed enclosure) | 1 | must fit switches + board | 100-250 |
| 10 | Perfboard, jumper wires, header pins, hot glue | – | | 100 |
| 11 | 5 V 1 A USB adapter + micro-USB cable | 1 | | 150 |
| 12 | (optional) 18650 cell + TP4056 charger (with protection) + MT3608 boost | 1 set | backup power | 200-300 |

## 5. Wiring (pin map)

| ESP32 pin | Connects to | How | Why this pin |
|---|---|---|---|
| GPIO 32 | Reed switch, compartment 1 (morning) | other leg → GND; `INPUT_PULLUP` | supports internal pull-up; not a boot-strapping pin |
| GPIO 33 | Reed switch, compartment 2 (afternoon) | same | same |
| GPIO 25 | Reed switch, compartment 3 (evening) | same | same |
| GPIO 26 | Reed switch, compartment 4 (night) | same | same |
| GPIO 16-19 | LED 1-4 anode via 220 Ω; cathodes → GND | output HIGH = on | safe general-purpose outputs |
| GPIO 23 | 1 kΩ → BC547 base; emitter → GND; collector → buzzer (−); buzzer (+) → 5 V; 1N4148 across buzzer (cathode to 5 V) | output HIGH = beep | transistor carries buzzer current; diode protects against coil kick-back |
| GPIO 27 | Push button → GND; `INPUT_PULLUP` | press = LOW | |
| GPIO 21 / 22 | DS3231 SDA / SCL (module has pull-ups); VCC 3.3 V, GND | I2C | ESP32's default I2C pins |
| GPIO 2 | on-board LED | status blinks | already on the board |
| VIN (5 V) / GND | USB adapter or battery boost output | | |

**Pins to avoid:** GPIO 34-39 are input-only with **no** internal pull-ups (reed switches would float). GPIO 0, 12 and 15 are boot-strapping pins and can stop the board from booting if a switch pulls them the wrong way.

**How a lid is read:** magnet near the switch (lid **closed**) → switch closed → pin reads **LOW**. Lid **opened** → switch opens → pull-up makes it **HIGH**. Debounce for ~50 ms, and count "opened" only after the pin has stayed HIGH that long.

## 6. Firmware behaviour (Arduino framework on ESP32)

**Libraries:** `WiFi`, `WiFiClientSecure`, `PubSubClient` (MQTT), `ArduinoJson`, `Preferences` (saves the schedule in flash, called NVS), `RTClib` (if DS3231), `WiFiManager` (first-time Wi-Fi setup from a phone), and `time.h` with NTP.

```
 BOOT ─▶ PROVISION? ──(no Wi-Fi saved)──▶ open "Niva-Box-XXXX" hotspot, phone enters home Wi-Fi
   │
   ▼
 CONNECT Wi-Fi ─▶ sync clock (NTP → RTC) ─▶ connect MQTT (TLS) ─▶ subscribe schedule topic
   │                                         (on failure: keep going OFFLINE, retry every 60 s)
   ▼
 IDLE ──(clock reaches a dose time)──▶ DUE: LED on + beep pattern (1 s on / 2 s off)
   ▲                                    │
   │      lid opened (debounced) ◀──────┤──▶ button pressed: SNOOZE 5 min (max 3 times)
   │            │                       │
   │            ▼                       └──(10 min, no lid)──▶ PAUSE beeping, LED stays on,
   │     TAKEN: LED off, beep off,                              report "dose_due_unopened"
   │     report "dose_opened"                                   (backend handles reminders)
   └──────────────┘
 Every 5 min: heartbeat. All reports go into a queue (max 200) and are sent when MQTT is up.
```

Rules the firmware must follow:

1. **Never compute or change a dose.** The box only knows "compartment N is due at time T". It shows what staff entered, nothing more.
2. **Works offline.** The schedule is stored in flash (`Preferences`) and the time comes from the RTC/NTP, so reminders fire without internet.
3. **Every event carries its own timestamp** from the box clock, plus an increasing `seq` number, so the backend can de-duplicate after a reconnect.
4. **Opening a lid when nothing is due** is reported as `lid_opened_unscheduled`, which is useful for spotting double doses. The box never beeps for it.

## 7. How the box talks to Niva (MQTT contract)

**Why MQTT:** it's tiny, it keeps one connection open (so the server can push a new schedule instantly), it has "retained" messages (a box that reconnects gets the latest schedule straight away), and it has a "last will" message that tells the server when a box disappears.

| Topic | Direction | QoS / retained | Payload (JSON) |
|---|---|---|---|
| `niva/box/{box_id}/schedule` | backend → box | QoS 1, **retained** | `{"version": 7, "tz": "Asia/Kolkata", "doses": [{"dose_id": "d1", "compartment": 1, "time": "08:00", "days": "daily", "critical": false, "label": "Morning"}]}` |
| `niva/box/{box_id}/event` | box → backend | QoS 1 | `{"seq": 1042, "ts": "2027-01-05T08:03:12+05:30", "type": "dose_opened", "dose_id": "d1", "compartment": 1}`. Types: `dose_due`, `dose_opened`, `dose_due_unopened`, `snoozed`, `lid_opened_unscheduled`, `schedule_applied` |
| `niva/box/{box_id}/heartbeat` | box → backend | QoS 0 | `{"ts": "...", "rssi": -61, "battery": null, "schedule_version": 7, "queue": 0}` |
| `niva/box/{box_id}/status` | box → backend | QoS 1, retained, **last will** | `"online"` on connect; broker publishes `"offline"` automatically if the box drops |

**Security:** each box gets its own username and password (or client certificate) on the broker, with an access rule allowing it only `niva/box/{its own id}/#`. Use TLS (port 8883). The schedule payload deliberately contains **no names, diagnoses or drug names**: only compartment, time, label and the critical flag.

### Backend side (what Pankaj/Hardik would add later)
* A **device gateway** process subscribes to `niva/box/+/event` and turns each message into a care event in the log (new contract event types: `DOSE_DUE`, `DOSE_OPENED`, `DOSE_MISSED`, `CARE_ALERT_RAISED`, added through the normal contract-change process).
* A **reminder timer** per due dose: no `dose_opened` within the reminder window → WhatsApp template reminder. Still missed past the escalation window **and** marked critical by staff → care-coordinator alert on the dashboard.
* **Proposed defaults** (the clinical team sets the real values): reminder at +15 min, coordinator alert at +45 min for critical doses only.
* Family updates only if the patient has given consent, and that consent is recorded.

```
 Staff enter prescription ─▶ Niva backend ─▶ MQTT retained schedule ─▶ Box saves it (flash)
 Box: dose time ─▶ LED + beep ─▶ lid opened ─▶ MQTT event ─▶ gateway ─▶ log ─▶ dashboard ✓
                                └─ not opened ─▶ gateway timer ─▶ WhatsApp reminder
                                                     └─ still missed + critical ─▶ coordinator alert
```

## 8. Build and test plan (for the hardware helper)

| Step | Do | Pass when |
|---|---|---|
| 1 | Flash a blink sketch on the ESP32 (Arduino IDE + "esp32 by Espressif" boards package) | on-board LED blinks |
| 2 | Wire one reed switch + one LED; print pin state over serial | moving the magnet flips HIGH/LOW, LED follows |
| 3 | Add all 4 switches, 4 LEDs, buzzer via transistor, button | each lid controls its own LED; buzzer beeps on command |
| 4 | Wi-Fi provisioning (WiFiManager) + NTP time | box joins home Wi-Fi from a phone and prints the correct IST time |
| 5 | MQTT: connect to a test broker, receive a retained schedule, save it, reboot | schedule survives a reboot (read back from flash) |
| 6 | Full dose cycle with a schedule 2 minutes ahead | beep → open lid → `dose_opened` arrives at the broker with the right `seq` and time |
| 7 | Offline test: turn Wi-Fi off before a dose, open the lid, turn Wi-Fi on | box still beeped; queued event arrives after reconnect |
| 8 | Power-cut test (with RTC): unplug for 10 min, plug back in | time is still correct; next dose still fires |
| 9 | 24-hour soak with 6 doses | no missed beeps, no reboots, no duplicate events after de-duplication |

**Tools:** Arduino IDE 2 (or PlatformIO), a USB cable that carries data (many cheap ones are charge-only), and an MQTT viewer such as MQTT Explorer to watch messages while testing.

## 9. Demo plan

* **If the box is built:** put it on the table next to the laptop. Show the dose firing, open the lid, and the dashboard shows "dose opened". Then show a missed dose triggering the reminder flow (use short test timings).
* **If it is not built (default for Round 3):** show a **simulated box** on the dashboard (four buttons that publish the same MQTT/HTTP events) plus this document and the wiring diagram. Say plainly: "the hardware design is complete, and the software contract is the same".

## 10. Questions to settle with the hardware helper before buying parts

1. Pill organiser size: will the reed switches and magnets fit, and can the lid move far enough to open the switch?
2. Mains only, or battery backup? (Battery adds the charger and boost board, and safe enclosure work.)
3. Is the buzzer loud enough for an elderly patient in the next room? Should a vibration motor or a louder buzzer be an option?
4. One shared MQTT broker for the demo: self-hosted Mosquitto on the laptop, or a free-tier cloud broker reachable from venue Wi-Fi?
5. How will boxes be paired to patients at discharge (QR code with `box_id` scanned by staff)?

## Guardrails (the same promises as the pitch)
* The box follows the prescription **exactly as staff entered it**. Neither Niva nor the box changes, calculates or interprets doses.
* "Lid opened" is reported as exactly that. It is not proof the medicine was taken.
* Missed critical doses go to a **human** care coordinator.
* Family updates happen only with the patient's consent.
* Care Plan prices (Lite ₹149/month, Plus ₹499/month + deposit) are proposals, not final.
