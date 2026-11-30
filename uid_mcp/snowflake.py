"""Snowflake-style unique ID engine.

Lineage: inspired by baidu/uid-generator (Apache-2.0), re-implemented in
pure Python for standalone MCP service. 64-bit layout:

    sign(1) | timestamp(41, ms since epoch) | worker(10) | sequence(12)

Clock-rollback policy follows the upstream spirit: a small rollback
(< SPIN_MS) spin-waits for the clock to catch up; a larger rollback
raises ClockRollbackError instead of silently issuing duplicate-risk IDs.
"""
from __future__ import annotations

import os
import threading
import time

EPOCH_MS = 1767225600000  # 2026-01-01T00:00:00Z, custom epoch
TIMESTAMP_BITS = 41
WORKER_BITS = 10
SEQUENCE_BITS = 12

MAX_WORKER = (1 << WORKER_BITS) - 1          # 1023
MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1      # 4095
MAX_TS_DELTA = (1 << TIMESTAMP_BITS) - 1     # ~69 years of ms

SPIN_MS = 5


class ClockRollbackError(RuntimeError):
    """System clock moved backwards beyond the tolerated spin window."""


class IdGenerator:
    """Thread-safe snowflake generator bound to one worker id."""

    def __init__(self, worker_id: int | None = None, state_dir: str | None = None):
        if worker_id is None:
            worker_id = allocate_worker_id(state_dir)
        if not 0 <= worker_id <= MAX_WORKER:
            raise ValueError(f"worker_id must be in [0, {MAX_WORKER}], got {worker_id}")
        self.worker_id = worker_id
        self._lock = threading.Lock()
        self._last_ms = -1
        self._sequence = 0

    def _current_ms(self) -> int:
        return int(time.time() * 1000)

    def next_id(self) -> int:
        with self._lock:
            ts = self._current_ms()
            if ts < self._last_ms:
                rollback = self._last_ms - ts
                if rollback <= SPIN_MS:
                    # small rollback: spin until clock catches up
                    while ts < self._last_ms:
                        time.sleep(0.001)
                        ts = self._current_ms()
                else:
                    raise ClockRollbackError(
                        f"clock rolled back {rollback}ms (> {SPIN_MS}ms); "
                        "refusing to issue IDs to avoid duplicates"
                    )
            if ts == self._last_ms:
                self._sequence += 1
                if self._sequence > MAX_SEQUENCE:
                    # sequence exhausted in this ms: wait for next ms
                    while ts <= self._last_ms:
                        time.sleep(0.001)
                        ts = self._current_ms()
                    self._sequence = 0
            else:
                self._sequence = 0
            self._last_ms = ts
            delta = ts - EPOCH_MS
            if delta < 0 or delta > MAX_TS_DELTA:
                raise OverflowError(f"timestamp out of range: {ts}")
            return (
                (delta << (WORKER_BITS + SEQUENCE_BITS))
                | (self.worker_id << SEQUENCE_BITS)
                | self._sequence
            )

    def next_ids(self, count: int) -> list[int]:
        if not 1 <= count <= 1000:
            raise ValueError("count must be in [1, 1000]")
        return [self.next_id() for _ in range(count)]


def decode_id(id_value: int) -> dict:
    """Parse a 64-bit ID back into its fields."""
    if not 0 <= id_value < (1 << 63):
        raise ValueError("id must be a non-negative 63-bit integer")
    sequence = id_value & MAX_SEQUENCE
    worker = (id_value >> SEQUENCE_BITS) & MAX_WORKER
    delta = id_value >> (WORKER_BITS + SEQUENCE_BITS)
    ts_ms = EPOCH_MS + delta
    return {
        "id": id_value,
        "timestamp_ms": ts_ms,
        "worker_id": worker,
        "sequence": sequence,
        "iso_time": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(ts_ms / 1000))
        + f".{ts_ms % 1000:03d}Z",
    }


# ---------------------------------------------------------------------------
# worker id allocation: first-fit against a local state file so that several
# processes on the same machine do not collide by default.
# ---------------------------------------------------------------------------
STATE_FILE = ".uid_mcp_workers.json"


def allocate_worker_id(state_dir: str | None = None) -> int:
    env = os.environ.get("UID_MCP_WORKER_ID")
    if env is not None:
        wid = int(env)
        if not 0 <= wid <= MAX_WORKER:
            raise ValueError(f"UID_MCP_WORKER_ID out of range: {wid}")
        return wid
    import json
    import uuid

    directory = state_dir or os.getcwd()
    path = os.path.join(directory, STATE_FILE)
    me = uuid.uuid4().hex[:12]
    now = time.time()
    try:
        with open(path) as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    # drop leases older than 1 hour (crashed processes release automatically)
    state = {k: v for k, v in state.items() if now - v.get("ts", 0) < 3600}
    used = {v["worker"] for v in state.values()}
    wid = next(i for i in range(MAX_WORKER + 1) if i not in used)
    state[me] = {"worker": wid, "ts": now}
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.replace(tmp, path)
    return wid
