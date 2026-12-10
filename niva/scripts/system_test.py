#!/usr/bin/env python3
"""
================================================================================
 NIVA  ·  scripts/system_test.py  ·  `make system-test`  (Direct End-to-End testing)
================================================================================
 Owner   : @Aashish (Part 4 · system harness). Every member reads its output daily.
 Run     : make system-test           (exit code 0 only when every stage passes)

 PHILOSOPHY: we test the REAL integrated pipeline, stage by stage, instead of
 writing isolated unit-test boilerplate first. Each stage exercises one owner's
 layer THROUGH the layers below it, with real files on disk. A stage whose code
 still raises NotImplementedError is reported as BLOCKED with the owner's name,
 so on Day 1 the scoreboard is a live progress tracker:

   STAGE 0  contracts + module boundaries                   (everyone)
   STAGE 1  core: codec round-trip, torn record, reducer     (@Adiraj)
   STAGE 2  storage: WAL crash-recovery, HIS double-booking  (@Pankaj)
   STAGE 3  engine: the 3 journeys, in-process, real disk    (@Hardik)
   STAGE 4  interface: same journeys over HTTP + WebSocket   (@Aashish)
   STAGE 5  crash test: rebuild from disk, state identical   (everyone)

 Voice (Pipecat + browser) is verified manually with the checklist in
 CONTRIBUTING.md; audio does not belong in an automated gate.
================================================================================
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
SCENARIOS = sorted((ROOT / "scripts" / "scenarios").glob("*.json"))
IST = timezone(timedelta(hours=5, minutes=30))


class Blocked(Exception):
    pass


def run_stage(name: str, fn: Callable[[], None]) -> str:
    print(f"\n━━ {name}")
    t0 = time.perf_counter()
    try:
        fn()
    except NotImplementedError as e:
        print(f"   ⏸  BLOCKED by {e}")
        return "BLOCKED"
    except Blocked as e:
        print(f"   ⏸  BLOCKED: {e}")
        return "BLOCKED"
    except AssertionError as e:
        print(f"   ✗  FAIL: {e}")
        return "FAIL"
    except Exception:
        print("   ✗  ERROR:\n" + "".join("      " + l for l in traceback.format_exc().splitlines(True)))
        return "FAIL"
    print(f"   ✓  PASS  ({(time.perf_counter() - t0) * 1000:.0f} ms)")
    return "PASS"


# ── STAGE 0 ───────────────────────────────────────────────────────────────────
def stage0() -> None:
    import subprocess
    from src import contracts as c
    print(f"   contract version {c.CONTRACT_VERSION}")
    rc = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_boundaries.py")]).returncode
    assert rc == 0, "module boundary violations (see above)"
    assert "condition" not in c.EmergencyAlert.model_fields, "EmergencyAlert must never carry a condition"


# ── STAGE 1 (@Adiraj) ─────────────────────────────────────────────────────────
def _ev(seq: int, type_: str, payload: dict[str, Any] | None = None, jid: str = "j_test") -> Any:
    from src.contracts import EventType, JourneyEvent
    return JourneyEvent(seq=seq, journey_id=jid, ts_ms=1000 + seq, type=EventType(type_),
                        actor="system", payload=payload or {})


def stage1() -> None:
    from src.core import codec, reducer, validate
    from src.contracts import JourneyState, Tier
    evs = [_ev(1, "journey_started", {"lang": "hi"}),
           _ev(2, "utterance_received", {"text": "सीने में दर्द"}),
           _ev(3, "tier_changed", {"to": 3}),
           _ev(4, "tier_changed", {"to": 1}),           # must NOT lower the tier
           _ev(5, "state_changed", {"to": "fast_track", "kind": "emergency"})]
    blob = b"".join(codec.encode(e) for e in evs)
    back, n = codec.decode_all(blob)
    assert back == evs and n == len(blob), "codec round-trip changed the events"
    torn, n2 = codec.decode_all(blob[:-3])
    assert len(torn) == 4 and n2 < len(blob), "torn last record must be dropped, earlier ones kept"
    print(f"   codec: 5 events = {len(blob)} bytes; torn tail detected ✓")
    snap = reducer.replay("j_test", evs)
    assert snap.tier == Tier.EMERGENCY, f"tier must stay EMERGENCY, got {snap.tier!r}"
    assert snap.state == JourneyState.FAST_TRACK and snap.turns == 1 and snap.last_seq == 5
    print("   reducer: tier is monotonic, state/turns/seq correct ✓")
    for raw in ["98765 43210", "+91-98765-43210", "09876543210",
                "nine eight seven six five four three two one zero"]:
        got = validate.normalize_phone_in(raw)
        assert got == "+919876543210", f"phone {raw!r} -> {got!r}"
    assert validate.normalize_text("  Chest-PAIN!! ") == "chest pain"
    assert validate.normalize_text("I CAN'T breathe") == "i cant breathe", "apostrophes must be deleted"
    print("   validate: phone + text normalisation ✓")


# ── STAGE 2 (@Pankaj) ─────────────────────────────────────────────────────────
def stage2() -> None:
    from src.contracts import EventType, Lang, SlotTaken
    from src.core.ids import FakeClock
    from src.storage.bus import InProcessBus
    from src.storage.his_mock import SQLiteHospitalSystem
    from src.storage.journey_store import FileJourneyStore
    with tempfile.TemporaryDirectory() as d:
        wal = Path(d) / "j.wal"
        bus, clock, seen = InProcessBus(), FakeClock(), []
        bus.subscribe("dashboard", seen.append)
        s = FileJourneyStore(wal, bus=bus, clock=clock)
        s.start("j_a", Lang.EN)
        s.append("j_a", EventType.UTTERANCE_RECEIVED, "caller", {"text": "hello"})
        s.append("j_a", EventType.ALERT_RAISED, "niva", {"alert": {"alert_id": "a1"}})
        before = s.get("j_a")
        assert len(seen) == 3, f"bus should have delivered 3 messages, got {len(seen)}"
        s.close()
        with open(wal, "ab") as f:             # simulate power loss mid-write
            f.write(b"NV01\x01\x00\x00\x00\x00\x40garbage")
        s2 = FileJourneyStore(wal, bus=InProcessBus(), clock=clock)
        assert s2.get("j_a") == before, "state after recovery differs from state before crash"
        assert [e.seq for e in s2.events("j_a")] == [1, 2, 3]
        s2.close()
        print("   WAL: torn tail truncated, journey rebuilt identically ✓")

        his = SQLiteHospitalSystem(Path(d) / "his.sqlite3", clock=clock)
        p1 = his.register_patient("A Test", "+919000000001")
        p2 = his.register_patient("B Test", "+919000000002")
        start = datetime.fromtimestamp(clock.now_ms() / 1000, tz=IST)
        slots = his.find_slots("general medicine", start, limit=3)
        assert len(slots) == 3, "expected 3 free slots"
        his.book(p1.patient_id, slots[0].slot_id)
        try:
            his.book(p2.patient_id, slots[0].slot_id)
            raise AssertionError("double booking was allowed")
        except SlotTaken:
            pass
        assert slots[0].slot_id not in {x.slot_id for x in his.find_slots("General Medicine", start)}
        print("   HIS: double-booking blocked by the database ✓")


# ── STAGE 3 (@Hardik) and STAGE 4 (@Aashish): same scenarios, two drivers ─────
def _setup(container: Any, scenario: dict[str, Any]) -> None:
    ex = scenario.get("setup", {}).get("existing_patient")
    if ex:
        his, clock = container.his, container.clock
        p = his.register_patient(ex["name"], ex["phone"])
        start = datetime.fromtimestamp(clock.now_ms() / 1000, tz=IST)
        his.book(p.patient_id, his.find_slots(ex["department"], start, limit=1)[0].slot_id)


def _check_final(container: Any, jid: str, scenario: dict[str, Any], llm_before: int) -> None:
    fin = scenario["final"]
    snap = container.store.get(jid)
    types = [e.type.value for e in container.store.events(jid)]
    assert snap.state.value == fin["state"], f"final state {snap.state.value} != {fin['state']}"
    assert snap.kind.value == fin["kind"], f"final kind {snap.kind.value} != {fin['kind']}"
    assert int(snap.tier) == fin["tier"], f"final tier {int(snap.tier)} != {fin['tier']}"
    for t in fin.get("events_include", []):
        assert t in types, f"missing event {t}"
    for t in fin.get("events_exclude", []):
        assert t not in types, f"forbidden event {t} happened"
    if "max_llm_calls" in fin:
        used = container.llm.calls - llm_before
        assert used <= fin["max_llm_calls"], f"LLM called {used}x on a rule-parsable journey"
    banned = fin.get("alert_must_not_contain")
    if banned:
        alert = next(e for e in container.store.events(jid) if e.type.value == "alert_raised")
        text = json.dumps(alert.payload).lower()
        hit = [b for b in banned if b in text]
        assert not hit, f"alert names a condition: {hit}"
        print(f"      alert payload: {json.dumps(alert.payload.get('alert', {}), ensure_ascii=False)[:160]}")


def _drive_in_process(container: Any, scenario: dict[str, Any]) -> str:
    from src.contracts import Lang, Utterance
    lang = Lang(scenario["lang"])
    llm_before = container.llm.calls
    reply = container.engine.start_journey(lang)
    jid = reply.journey_id
    for i, turn in enumerate(scenario["turns"], 1):
        calls0 = container.llm.calls
        t0 = time.perf_counter()
        reply = container.engine.handle(Utterance(journey_id=jid, text=turn["say"], lang=lang,
                                                  ts_ms=container.clock.now_ms(), source="text"))
        ms = (time.perf_counter() - t0) * 1000
        container.clock.advance(2500)
        exp = turn["expect"]
        print(f"      {i}. “{turn['say']}” → {reply.state.value} · tier {int(reply.tier)} · {ms:.1f} ms")
        assert reply.say.strip(), "Niva replied with silence"
        assert reply.state.value == exp["state"], f"turn {i}: state {reply.state.value} != {exp['state']}"
        if "tier" in exp:
            assert int(reply.tier) == exp["tier"], f"turn {i}: tier {int(reply.tier)} != {exp['tier']}"
        if "end_call" in exp:
            assert reply.end_call == exp["end_call"], f"turn {i}: end_call {reply.end_call}"
        if turn.get("no_llm"):
            assert container.llm.calls == calls0, f"turn {i}: emergency path called the LLM"
        if "max_turn_ms" in turn:
            assert ms <= turn["max_turn_ms"], f"turn {i}: {ms:.0f} ms > {turn['max_turn_ms']} ms budget"
    _check_final(container, jid, scenario, llm_before)
    if scenario["final"].get("ack_by"):
        snap = container.engine.acknowledge_alert(jid, scenario["final"]["ack_by"])
        assert snap.alert_acknowledged_by == scenario["final"]["ack_by"]
        print(f"      alert acknowledged by {snap.alert_acknowledged_by} ✓")
    return jid


def stage3() -> None:
    from src.interface.app import build
    for path in SCENARIOS:
        scenario = json.loads(path.read_text(encoding="utf-8"))
        print(f"   ▸ {scenario['name']}")
        with tempfile.TemporaryDirectory() as d:
            c = build(d, fake_clock=True)
            _setup(c, scenario)
            _drive_in_process(c, scenario)


def stage4() -> None:
    try:
        from fastapi.testclient import TestClient
    except ImportError as e:
        raise Blocked(f"install API deps first (make install): {e}")
    from src.interface.api import create_app
    from src.interface.app import build
    for path in SCENARIOS:
        scenario = json.loads(path.read_text(encoding="utf-8"))
        print(f"   ▸ HTTP {scenario['name']}")
        with tempfile.TemporaryDirectory() as d:
            c = build(d, fake_clock=True)
            _setup(c, scenario)
            client = TestClient(create_app(c))
            assert client.get("/healthz").json()["ok"] is True
            with client.websocket_connect("/ws/dashboard") as ws:
                ws.receive_json()                                   # initial snapshot
                r = client.post("/journeys", json={"lang": scenario["lang"]})
                assert r.status_code == 200, r.text
                jid = r.json()["journey_id"]
                for turn in scenario["turns"]:
                    r = client.post(f"/journeys/{jid}/turns", json={"text": turn["say"], "lang": scenario["lang"]})
                    assert r.status_code == 200, r.text
                    assert r.json()["state"] == turn["expect"]["state"], r.json()
                live = ws.receive_json()
                assert live.get("journey_id") == jid, "dashboard socket did not stream this journey"
            assert client.get("/journeys/nope/events").status_code == 404, "unknown journey must be 404"
            print("      HTTP turns + live dashboard socket + 404 mapping ✓")


# ── STAGE 5: whole-system crash test ──────────────────────────────────────────
def stage5() -> None:
    from src.interface.app import build
    scenario = json.loads(SCENARIOS[0].read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as d:
        c1 = build(d, fake_clock=True)
        jid = _drive_in_process(c1, scenario)
        before = (c1.store.get(jid), c1.store.events(jid))
        del c1                                              # "power cut": no close(), no flush
        c2 = build(d, fake_clock=True)
        after = (c2.store.get(jid), c2.store.events(jid))
        assert after == before, "journey differs after restart"
        print("   restart from disk: snapshot + full event history identical ✓")


def main() -> int:
    stages = [
        ("STAGE 0 · contracts + boundaries (everyone)", stage0),
        ("STAGE 1 · core: codec, reducer, validate (@Adiraj)", stage1),
        ("STAGE 2 · storage: WAL recovery, HIS (@Pankaj)", stage2),
        ("STAGE 3 · engine: 3 journeys in-process (@Hardik)", stage3),
        ("STAGE 4 · interface: HTTP + WebSocket (@Aashish)", stage4),
        ("STAGE 5 · crash test: rebuild from disk (everyone)", stage5),
    ]
    results = [(name, run_stage(name, fn)) for name, fn in stages]
    print("\n══ SCOREBOARD " + "═" * 50)
    for name, res in results:
        icon = {"PASS": "✓", "FAIL": "✗", "BLOCKED": "⏸"}[res]
        print(f"   {icon} {res:<8} {name}")
    ok = all(r == "PASS" for _, r in results)
    print("\n   ALL GREEN: ready to merge integration → main" if ok else "\n   Not green yet. Fix FAIL first, then BLOCKED.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
