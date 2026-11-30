"""Self-tests for the uid-generator-mcp engine. Run: python3 -m unittest discover tests -v"""
import os
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from uid_mcp.snowflake import (  # noqa: E402
    EPOCH_MS,
    MAX_WORKER,
    ClockRollbackError,
    IdGenerator,
    allocate_worker_id,
    decode_id,
)


class TestSnowflake(unittest.TestCase):
    def test_uniqueness_under_burst(self):
        gen = IdGenerator(worker_id=1)
        ids = []
        for _ in range(5):
            ids.extend(gen.next_ids(1000))
        self.assertEqual(len(ids), len(set(ids)), "duplicate ID in single-thread burst")

    def test_multithread_uniqueness(self):
        gen = IdGenerator(worker_id=2)
        results = []
        lock = threading.Lock()

        def worker():
            local = [gen.next_id() for _ in range(500)]
            with lock:
                results.extend(local)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(results), 4000)
        self.assertEqual(len(results), len(set(results)), "duplicate across threads")

    def test_monotonic_in_issue_order(self):
        gen = IdGenerator(worker_id=3)
        ids = gen.next_ids(200)
        self.assertEqual(ids, sorted(ids), "IDs not monotonic in issue order")

    def test_decode_roundtrip(self):
        gen = IdGenerator(worker_id=42)
        before = int(time.time() * 1000)
        value = gen.next_id()
        after = int(time.time() * 1000)
        info = decode_id(value)
        self.assertEqual(info["worker_id"], 42)
        self.assertGreaterEqual(info["timestamp_ms"], EPOCH_MS)
        self.assertGreaterEqual(before, EPOCH_MS)
        self.assertLessEqual(info["timestamp_ms"], max(after, before))
        self.assertIn("iso_time", info)

    def test_decode_rejects_negative(self):
        with self.assertRaises(ValueError):
            decode_id(-1)

    def test_worker_id_range(self):
        with self.assertRaises(ValueError):
            IdGenerator(worker_id=MAX_WORKER + 1)
        with self.assertRaises(ValueError):
            IdGenerator(worker_id=-1)

    def test_env_worker_override(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["UID_MCP_WORKER_ID"] = "777"
            try:
                gen = IdGenerator(state_dir=d)
                self.assertEqual(gen.worker_id, 777)
            finally:
                del os.environ["UID_MCP_WORKER_ID"]

    def test_allocate_worker_no_collision(self):
        with tempfile.TemporaryDirectory() as d:
            a = allocate_worker_id(d)
            b = allocate_worker_id(d)
            self.assertNotEqual(a, b, "two allocations collided in same state dir")
            self.assertLessEqual(a, MAX_WORKER)


if __name__ == "__main__":
    unittest.main()
