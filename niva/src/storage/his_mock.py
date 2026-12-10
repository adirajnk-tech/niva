"""
================================================================================
 NIVA  ·  src/storage/his_mock.py  ·  Mock Hospital Information System (SQLite)
================================================================================
 Owner        : @Pankaj  (Part 2 · storage)
 Responsibility: Stand-in for a real hospital's HIS: patients, doctors,
                departments, 15-minute slots, appointments. Implements
                contracts.HospitalSystem.
 Inputs       : calls from engine/executor.py (via the Protocol)
 Outputs      : PatientRef, Slot, Appointment (from contracts)
 Depends on   : src.contracts, src.core.validate, src.core.ids, stdlib sqlite3
 Used by      : engine/executor.py
 Status       : SKELETON. Implement the TODO(Part2) methods. SCHEMA is final.

 WHY SQLite and not Postgres for the MVP: one file, zero setup, real ACID
 transactions. The pitch's Postgres + pgvector is the post-hackathon path;
 because the engine only sees the HospitalSystem Protocol, swapping later
 changes nothing outside this file.

 DOUBLE-BOOKING (the classic race): two callers pick the same 10:00 slot.
   Fix = database constraint, not Python checks:
     appointments.slot_id is UNIQUE (for status='booked'); book() runs inside
     BEGIN IMMEDIATE; an IntegrityError becomes contracts.SlotTaken and the
     engine offers the next slot.
================================================================================
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from src.contracts import (
    Appointment, Clock, InvalidInput, NotFound, PatientRef, Slot, SlotTaken,
)

SCHEMA = """
PRAGMA journal_mode=WAL;            -- SQLite's OWN write-ahead log (read sqlite.org/wal.html)
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS patients(
  patient_id TEXT PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS doctors(
  doctor_id TEXT PRIMARY KEY, name TEXT NOT NULL, department TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS slots(
  slot_id TEXT PRIMARY KEY, doctor_id TEXT NOT NULL REFERENCES doctors,
  start_iso TEXT NOT NULL, duration_min INTEGER NOT NULL DEFAULT 15);
CREATE INDEX IF NOT EXISTS slots_by_start ON slots(start_iso);
CREATE TABLE IF NOT EXISTS appointments(
  appointment_id TEXT PRIMARY KEY, patient_id TEXT NOT NULL REFERENCES patients,
  slot_id TEXT NOT NULL REFERENCES slots, status TEXT NOT NULL DEFAULT 'booked');
CREATE UNIQUE INDEX IF NOT EXISTS one_booking_per_slot
  ON appointments(slot_id) WHERE status = 'booked';
"""

SEED_DOCTORS = [
    ("d_gen_1", "Dr. Kavya Rao", "General Medicine"),
    ("d_ped_1", "Dr. Arjun Shetty", "Paediatrics"),
    ("d_ort_1", "Dr. Meera Iyer", "Orthopaedics"),
    ("d_der_1", "Dr. Farhan Ali", "Dermatology"),
]  # fictional doctors for the demo


class SQLiteHospitalSystem:
    """contracts.HospitalSystem backed by SQLite."""

    def __init__(self, db_path: str | Path, clock: Clock, seed: bool = True) -> None:
        """TODO(Part2):
          * sqlite3.connect(db_path, check_same_thread=False, isolation_level=None)
            (isolation_level=None = we write BEGIN/COMMIT ourselves)
          * executescript(SCHEMA)
          * if seed and doctors table is empty: insert SEED_DOCTORS and slots for
            the next 3 days from clock.now_ms(), 09:00-13:00 Asia/Kolkata, every
            15 min. Slot ids: f"s_{doctor_id}_{YYYYMMDDHHMM}".
          * a threading.Lock around every DB call (one connection, many threads).
        """
        raise NotImplementedError("Part 2 @Pankaj: SQLiteHospitalSystem.__init__")

    def find_patient(self, phone: str) -> PatientRef | None:
        """phone is already E.164 (engine normalised it). TODO(Part2)."""
        raise NotImplementedError("Part 2 @Pankaj: find_patient")

    def register_patient(self, name: str, phone: str) -> PatientRef:
        """Idempotent: if the phone exists, return that patient. Name must be
        1-80 chars after strip, else InvalidInput. TODO(Part2)."""
        raise NotImplementedError("Part 2 @Pankaj: register_patient")

    def list_departments(self) -> list[str]:
        raise NotImplementedError("Part 2 @Pankaj: list_departments")

    def find_slots(self, department: str, on_or_after: datetime, limit: int = 3) -> list[Slot]:
        """Earliest FREE slots (no 'booked' appointment) in that department,
        start >= on_or_after, ordered by start. Department match is
        case-insensitive; unknown department -> InvalidInput. TODO(Part2).
        Complexity: index range scan on start_iso + anti-join on appointments."""
        raise NotImplementedError("Part 2 @Pankaj: find_slots")

    def book(self, patient_id: str, slot_id: str) -> Appointment:
        """BEGIN IMMEDIATE; INSERT appointment; COMMIT.
        sqlite3.IntegrityError on the unique index -> raise SlotTaken.
        Unknown patient/slot -> NotFound. TODO(Part2)."""
        raise NotImplementedError("Part 2 @Pankaj: book")

    def upcoming_appointments(self, patient_id: str) -> list[Appointment]:
        raise NotImplementedError("Part 2 @Pankaj: upcoming_appointments")

    def reschedule(self, appointment_id: str, new_slot_id: str) -> Appointment:
        """ONE transaction: mark old as 'rescheduled', insert new 'booked'.
        If the new slot is taken, roll back so the old booking survives
        (the caller must never end up with NO appointment). TODO(Part2)."""
        raise NotImplementedError("Part 2 @Pankaj: reschedule")


_ = (sqlite3, InvalidInput, NotFound, SlotTaken)

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py + src/core/ids.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Pankaj implement SQLiteHospitalSystem in
# src/storage/his_mock.py for Niva. It must satisfy the HospitalSystem Protocol
# in src/contracts.py. Use the given SCHEMA unchanged and stdlib sqlite3 only.
# Rules: explicit transactions (BEGIN IMMEDIATE ... COMMIT/ROLLBACK); turn
# IntegrityError into contracts.SlotTaken; reschedule is atomic and never
# leaves the patient without a booking; store datetimes as ISO-8601 with the
# +05:30 offset and return timezone-aware datetimes; one connection guarded by
# a threading.Lock; parameterised SQL only (no f-strings in queries).
# Then show me two threads racing to book the same slot and prove exactly one
# wins and the other gets SlotTaken.
