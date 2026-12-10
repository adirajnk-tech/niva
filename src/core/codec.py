"""
================================================================================
 NIVA  ·  src/core/codec.py  ·  Binary record framing for the journey log
================================================================================
 Owner        : @Adiraj  (Part 1 · core)
 Responsibility: Turn a JourneyEvent into bytes for disk and back again, and
                detect torn or corrupted records. No file I/O here.
 Inputs       : JourneyEvent (encode) · bytes + offset (decode)
 Outputs      : bytes (one framed record) · (JourneyEvent, next_offset)
 Depends on   : src.contracts ONLY (plus stdlib: struct, zlib, json)
 Used by      : src.storage.wal / src.storage.journey_store  (@Pankaj)
 Status       : SKELETON. Implement the 3 TODO(Part1) functions.

 ON-DISK RECORD LAYOUT  (big-endian, 14-byte header + payload)
 ┌────────┬─────────┬───────┬────────────┬────────────┬──────────────────────┐
 │ magic  │ version │ flags │ length     │ crc32      │ payload              │
 │ 4 B    │ 1 B     │ 1 B   │ 4 B (u32)  │ 4 B (u32)  │ `length` bytes       │
 │ b"NV01"│ 0x01    │ 0x00  │ len(payld) │ crc(payld) │ canonical JSON UTF-8 │
 └────────┴─────────┴───────┴────────────┴────────────┴──────────────────────┘
   struct format: ">4sBBII"   (HEADER_SIZE = 14)

 WHY this layout (first principles):
   * magic   : lets recovery re-synchronise and lets `xxd data/journeys.wal`
               show record boundaries to a human.
   * length  : variable-size payloads without a delimiter character that
               could appear inside text (callers may say anything).
   * crc32   : a crash can leave a half-written record at the END of the file
               (a "torn write"). The CRC tells recovery "this record is garbage,
               cut here". Same idea as the SQLite WAL frame checksum and the
               LevelDB/RocksDB log record CRC.
   * JSON payload, not a custom binary encoding: readable while debugging and
     fast enough at our scale (hundreds of events per call, not millions/sec).
     Premature optimisation is the enemy; the FRAMING is the part worth
     learning, so it is hand-built.
================================================================================
"""
from __future__ import annotations

import json
import struct
import zlib

from src.contracts import ContractViolation, JourneyEvent, StorageCorrupted

_ = (json, zlib, ContractViolation, StorageCorrupted)  # used by your implementation

MAGIC = b"NV01"
VERSION = 1
HEADER_FMT = ">4sBBII"
HEADER_SIZE = struct.calcsize(HEADER_FMT)   # == 14
MAX_PAYLOAD = 1 << 20                        # 1 MiB sanity cap; real events are < 4 KiB


class TornRecord(Exception):
    """The bytes end before the record does (incomplete write at the tail).
    NOT a NivaError on purpose: storage catches it and truncates. It never
    crosses a module boundary."""


def canonical_json(event: JourneyEvent) -> bytes:
    """Deterministic JSON for one event (same event -> same bytes, always).

    TODO(Part1) implement:
      1. data = event.model_dump(mode="json")      # enums -> str, datetimes -> ISO
      2. json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
      3. .encode("utf-8")
    WHY deterministic: identical bytes make CRCs and test comparisons stable,
    and Hindi/Kannada text stays readable (ensure_ascii=False).
    Edge cases: payload values that are not JSON-serialisable must raise
    ContractViolation (engine bug), not crash with a TypeError deep inside.
    """
    raise NotImplementedError("Part 1 @Adiraj: core.codec.canonical_json")


def encode(event: JourneyEvent) -> bytes:
    """Frame one event: header + payload.

    TODO(Part1) implement:
      payload = canonical_json(event)
      if len(payload) > MAX_PAYLOAD: raise ContractViolation
      crc = zlib.crc32(payload) & 0xFFFFFFFF
      header = struct.pack(HEADER_FMT, MAGIC, VERSION, 0, len(payload), crc)
      return header + payload
    """
    raise NotImplementedError("Part 1 @Adiraj: core.codec.encode")


def decode(buf: bytes | memoryview, offset: int = 0) -> tuple[JourneyEvent, int]:
    """Read ONE record starting at `offset`. Returns (event, offset_of_next_record).

    TODO(Part1) implement, checking in this exact order:
      1. If fewer than HEADER_SIZE bytes remain      -> raise TornRecord
      2. Unpack header. magic != MAGIC               -> raise StorageCorrupted
         version != VERSION                          -> raise StorageCorrupted
      3. length > MAX_PAYLOAD                        -> raise StorageCorrupted
      4. If fewer than `length` payload bytes remain -> raise TornRecord
      5. zlib.crc32(payload) != crc                  -> raise TornRecord
         (storage decides: torn at the TAIL = truncate; torn in the MIDDLE = corrupted)
      6. JourneyEvent.model_validate_json(payload)   -> return (event, offset + HEADER_SIZE + length)

    Failure modes to think about:
      * Power cut after the header but before the payload    -> step 4
      * Power cut halfway through the payload                -> step 5
      * A bit flip on disk in an old record                  -> step 5, mid-file
      * Someone opens the .wal in a text editor and saves it -> step 2
    """
    raise NotImplementedError("Part 1 @Adiraj: core.codec.decode")


def decode_all(buf: bytes) -> tuple[list[JourneyEvent], int]:
    """Decode records until the first torn/corrupt one.
    Returns (events, valid_prefix_length). Storage truncates the file to
    `valid_prefix_length` during recovery. Provided; depends on decode()."""
    events: list[JourneyEvent] = []
    offset = 0
    while offset < len(buf):
        try:
            event, offset_next = decode(buf, offset)
        except TornRecord:
            break
        events.append(event)
        offset = offset_next
    return events, offset


# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this whole file + src/contracts.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Adiraj implement src/core/codec.py for Niva (Python 3.12,
# pydantic v2). Implement canonical_json(), encode() and decode() exactly as
# their TODO(Part1) blocks describe and the RECORD LAYOUT box specifies.
# Hard rules:
#  - Import only from src.contracts and the stdlib (json, struct, zlib).
#  - Do not change any function signature, constant, or the record layout.
#  - Raise TornRecord for incomplete/CRC-failed records, StorageCorrupted for
#    bad magic/version/oversized length, ContractViolation for un-encodable events.
#  - No file I/O, no logging, no global state.
# After the code, explain the struct format ">4sBBII" byte by byte, then show
# a 10-line snippet I can run in a Python shell that encodes an event, cuts the
# last 3 bytes off, and proves decode_all() returns zero events and offset 0.
