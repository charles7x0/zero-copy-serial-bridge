import threading
import pytest
from zero_copy_serial_bridge.metrics import Metrics


class TestMetricsBasic:
    def test_initial_state(self):
        m = Metrics()
        s = m.snapshot()
        assert s.bytes_forwarded == 0
        assert s.messages == 0
        assert s.errors == 0

    def test_add_bytes_accumulates(self):
        m = Metrics()
        m.add_bytes(100)
        m.add_bytes(200)
        assert m.snapshot().bytes_forwarded == 300

    def test_inc_messages(self):
        m = Metrics()
        m.inc_messages()
        m.inc_messages()
        assert m.snapshot().messages == 2

    def test_inc_errors(self):
        m = Metrics()
        m.inc_errors()
        assert m.snapshot().errors == 1

    def test_snapshot_is_independent(self):
        m = Metrics()
        m.add_bytes(10)
        s1 = m.snapshot()
        m.add_bytes(10)
        s2 = m.snapshot()
        assert s1.bytes_forwarded == 10
        assert s2.bytes_forwarded == 20

    def test_as_dict_keys(self):
        m = Metrics()
        d = m.as_dict()
        assert set(d.keys()) == {"bytes_forwarded", "messages", "errors"}

    def test_as_dict_values(self):
        m = Metrics()
        m.add_bytes(50)
        m.inc_messages()
        m.inc_errors()
        d = m.as_dict()
        assert d == {"bytes_forwarded": 50, "messages": 1, "errors": 1}

    def test_str_representation(self):
        m = Metrics()
        m.add_bytes(42)
        s = str(m)
        assert "bytes_forwarded=42" in s
        assert "messages=0" in s
        assert "errors=0" in s


class TestMetricsThreadSafety:
    def test_concurrent_add_bytes(self):
        m = Metrics()
        n_threads = 50
        n_increments = 1000
        bytes_per_call = 10

        def worker():
            for _ in range(n_increments):
                m.add_bytes(bytes_per_call)

        threads = [threading.Thread(target=worker) for _ in range(n_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        expected = n_threads * n_increments * bytes_per_call
        assert m.snapshot().bytes_forwarded == expected

    def test_concurrent_inc_messages(self):
        m = Metrics()
        n_threads = 20
        n_increments = 500

        def worker():
            for _ in range(n_increments):
                m.inc_messages()

        threads = [threading.Thread(target=worker) for _ in range(n_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert m.snapshot().messages == n_threads * n_increments
