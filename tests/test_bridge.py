import time
import pytest
from zero_copy_serial_bridge.bridge import SerialBridge
from zero_copy_serial_bridge.transport import MockTransport
from zero_copy_serial_bridge.metrics import Metrics


class OneWayTransport:
    """
    Transport with separate read and write queues.

    MockTransport uses a single buffer for both reads and writes, which causes
    data written by the bridge to be read back by the opposite forwarding thread
    (bounce effect). This transport prevents that by keeping the two sides apart.

    - read_queue : data this transport will produce when readinto() is called
    - write_queue: data received by this transport via write()
    """

    def __init__(self):
        self.read_queue = bytearray()
        self.write_queue = bytearray()
        self.closed = False

    def readinto(self, buffer: bytearray) -> int:
        if self.closed:
            return 0
        n = min(len(buffer), len(self.read_queue))
        buffer[:n] = self.read_queue[:n]
        del self.read_queue[:n]
        return n

    def write(self, data) -> int:
        if self.closed:
            return 0
        self.write_queue.extend(data)
        return len(data)

    def close(self):
        self.closed = True


def make_bridge(**kwargs) -> tuple[SerialBridge, MockTransport, MockTransport]:
    left = MockTransport()
    right = MockTransport()
    bridge = SerialBridge(
        left=left,
        right=right,
        read_size=kwargs.get("read_size", 4096),
        idle_sleep=kwargs.get("idle_sleep", 0.001),
        message_timeout=kwargs.get("message_timeout", 0.05),
        metrics=kwargs.get("metrics", Metrics()),
        verbose=kwargs.get("verbose", False),
    )
    return bridge, left, right


def wait_for(condition, timeout=2.0, interval=0.005):
    """Poll condition until True or timeout."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if condition():
            return True
        time.sleep(interval)
    return False


class TestBridgeForwarding:
    def test_data_flows_left_to_right(self):
        bridge, left, right = make_bridge()
        left.buffer.extend(b"hello")
        bridge.start()
        assert wait_for(lambda: right.buffer == bytearray(b"hello"))
        bridge.stop()

    def test_data_flows_right_to_left(self):
        bridge, left, right = make_bridge()
        right.buffer.extend(b"world")
        bridge.start()
        assert wait_for(lambda: left.buffer == bytearray(b"world"))
        bridge.stop()

    def test_bidirectional_simultaneous(self):
        left = OneWayTransport()
        right = OneWayTransport()
        bridge = SerialBridge(left=left, right=right, idle_sleep=0.001, message_timeout=0.05)
        left.read_queue.extend(b"ping")
        right.read_queue.extend(b"pong")
        bridge.start()
        assert wait_for(lambda: right.write_queue == bytearray(b"ping") and left.write_queue == bytearray(b"pong"))
        bridge.stop()

    def test_large_payload_integrity(self):
        payload = bytes(range(256)) * 16  # 4096 bytes
        bridge, left, right = make_bridge(read_size=4096)
        left.buffer.extend(payload)
        bridge.start()
        assert wait_for(lambda: len(right.buffer) == len(payload))
        assert right.buffer == bytearray(payload)
        bridge.stop()

    def test_oversized_payload_forwarded_in_chunks(self):
        payload = b"x" * 8192  # 2x buffer size
        bridge, left, right = make_bridge(read_size=4096)
        left.buffer.extend(payload)
        bridge.start()
        assert wait_for(lambda: len(right.buffer) == len(payload))
        bridge.stop()

    def test_empty_reads_produce_no_writes(self):
        bridge, left, right = make_bridge(idle_sleep=0.001)
        bridge.start()
        time.sleep(0.05)
        bridge.stop()
        assert len(right.buffer) == 0
        assert len(left.buffer) == 0


class TestBridgeMetrics:
    def test_bytes_forwarded_counted(self):
        metrics = Metrics()
        left = OneWayTransport()
        right = OneWayTransport()
        bridge = SerialBridge(left=left, right=right, metrics=metrics, idle_sleep=0.001)
        left.read_queue.extend(b"hello")   # 5 bytes L→R
        right.read_queue.extend(b"world")  # 5 bytes R→L
        bridge.start()
        assert wait_for(lambda: metrics.snapshot().bytes_forwarded == 10)
        bridge.stop()

    def test_message_count_increments_after_timeout(self):
        metrics = Metrics()
        left = OneWayTransport()
        right = OneWayTransport()
        bridge = SerialBridge(
            left=left, right=right, metrics=metrics,
            message_timeout=0.05, idle_sleep=0.001,
        )
        left.read_queue.extend(b"msg")
        bridge.start()
        # wait for forwarding + timeout to elapse → inc_messages() fires
        assert wait_for(lambda: metrics.snapshot().messages >= 1, timeout=3.0)
        bridge.stop()

    def test_error_count_on_transport_exception(self):
        class BrokenTransport:
            buffer = bytearray()
            closed = False

            def readinto(self, buf):
                raise RuntimeError("simulated read error")

            def write(self, data):
                return len(data)

            def close(self):
                self.closed = True

        metrics = Metrics()
        right = MockTransport()
        bridge = SerialBridge(
            left=BrokenTransport(),
            right=right,
            metrics=metrics,
            idle_sleep=0.001,
        )
        bridge.start()
        assert wait_for(lambda: metrics.snapshot().errors >= 1)
        bridge.stop()


class TestBridgeLifecycle:
    def test_stop_joins_threads_cleanly(self):
        bridge, left, right = make_bridge()
        bridge.start()
        bridge.stop()
        for t in bridge._threads:
            assert not t.is_alive()

    def test_stop_closes_transports(self):
        bridge, left, right = make_bridge()
        bridge.start()
        bridge.stop()
        assert left.closed
        assert right.closed

    def test_stop_without_start_does_not_raise(self):
        bridge, _, _ = make_bridge()
        # stop_event is not set, threads list is empty — should be safe
        bridge.stop_event.set()
        bridge.stop()  # no threads to join

    def test_double_stop_does_not_raise(self):
        bridge, _, _ = make_bridge()
        bridge.start()
        bridge.stop()
        bridge.stop()  # second stop should not crash
