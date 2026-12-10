"""
================================================================================
 NIVA  ·  src/storage/wal.py  ·  Write-Ahead Log (append-only file)
================================================================================
 Owner        : @Pankaj  (Part 2 · storage)
 Responsibility: Append framed records to ONE file, make them durable on
                request (fsync), and recover after a crash by cutting off a
                torn tail. Knows nothing about journeys; only bytes + codec.
 Inputs       : framed bytes from core.codec.encode()
 Outputs      : byte offsets; on replay, a list of JourneyEvent
 Depends on   : src.contracts, src.core.codec
 Used by      : storage/journey_store.py
 Status       : SKELETON. Implement the TODO(Part2) methods.

 DISK I/O LIFECYCLE OF ONE RECORD
   append(bytes)
     └─ os.write(fd, bytes)        -> bytes are in the OS page cache (NOT safe yet)
   sync()
     └─ os.fsync(fd)               -> kernel pushes them to the disk controller
                                      (safe against power loss on sane hardware)
   A crash between write and fsync can leave 0..N bytes of the record on disk.
   That is the torn tail that recover() trims.

 WHY open with O_APPEND: every write lands at the current end of file atomically
 with respect to the offset, so two threads cannot interleave a record into
 the middle of another (we still serialise with a lock, belt and braces).
================================================================================
"""
from __future__ import annotations

import os
import threading
from pathlib import Path

from src.contracts import JourneyEvent, StorageCorrupted
from src.core import codec


class WriteAheadLog:
    def __init__(self, path: str | Path) -> None:
        """Open (or create) the log file.

        TODO(Part2):
          1. Path(path).parent.mkdir(parents=True, exist_ok=True)
          2. self._fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o644)
          3. self._lock = threading.Lock(); self._path = Path(path)
          4. self._size = os.fstat(self._fd).st_size
          5. On Linux, also fsync the parent DIRECTORY once after creating a new
             file, or the file itself can vanish after a crash. (Look up
             "fsync directory after create". This catches most people out.)
        """
        self._path = Path(path)
        self._lock = threading.Lock()
        raise NotImplementedError("Part 2 @Pankaj: storage.wal.WriteAheadLog.__init__")

    def append(self, record: bytes, durable: bool) -> int:
        """Write one framed record. Returns the offset it starts at.

        TODO(Part2):
          with self._lock:
              offset = self._size
              n = os.write(self._fd, record)       # loop until all bytes written!
              self._size += n
              if durable: os.fsync(self._fd)
          return offset
        Edge cases: os.write may write FEWER bytes than asked (short write),
        so loop. ENOSPC (disk full) -> raise StorageCorrupted? No: raise
        NivaError("disk_full") and let interface hand the call to a human.
        """
        raise NotImplementedError("Part 2 @Pankaj: storage.wal.WriteAheadLog.append")

    def sync(self) -> None:
        """fsync now. Used for group commit: append many non-durable events,
        then one sync() before Niva speaks. TODO(Part2)."""
        raise NotImplementedError("Part 2 @Pankaj: storage.wal.WriteAheadLog.sync")

    def recover(self) -> list[JourneyEvent]:
        """Read the whole file, decode every valid record, TRUNCATE any torn
        tail, and return the events in order. Called once at startup.

        TODO(Part2):
          1. data = self._path.read_bytes()
          2. events, valid_len = codec.decode_all(data)
          3. if valid_len < len(data):
                 # Distinguish a torn TAIL (normal after a crash) from damage
                 # in the MIDDLE: try codec.decode at later offsets; if any
                 # later record decodes cleanly the damage is mid-file ->
                 # raise StorageCorrupted (never silently drop good data).
                 os.ftruncate(self._fd, valid_len); os.fsync(self._fd)
                 self._size = valid_len
          4. return events
        Complexity: O(file size). Fine for a hackathon. A real system adds
        checkpoints/snapshots so startup does not replay the whole history.
        """
        raise NotImplementedError("Part 2 @Pankaj: storage.wal.WriteAheadLog.recover")

    def close(self) -> None:
        """fsync + close. TODO(Part2)."""
        raise NotImplementedError("Part 2 @Pankaj: storage.wal.WriteAheadLog.close")


_ = (os, StorageCorrupted, codec)

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py + src/core/codec.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Pankaj implement src/storage/wal.py for Niva (Python 3.12,
# Linux/macOS). Implement every TODO(Part2) method exactly as described.
# Rules: use os.open/os.write/os.fsync/os.ftruncate directly (no `open()`
# buffering, no third-party libs); handle short writes; fsync the parent
# directory after creating the file; guard all writes with self._lock;
# raise only errors from src.contracts; import only src.contracts and
# src.core.codec. Do not change method signatures.
# Then explain, in plain English, what could be lost if the laptop loses power
# (a) after os.write but before os.fsync, (b) after os.fsync. Finally give me
# a 15-line script that writes 3 records, appends 5 garbage bytes, reopens the
# log, and shows recover() returns 3 events and the file shrank.
