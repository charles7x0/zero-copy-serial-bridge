import pytest
from zero_copy_serial_bridge.transport import MockTransport, Transport


class TestMockTransportProtocol:
    def test_implements_transport_protocol(self):
        t = MockTransport()
        assert isinstance(t, Transport)


class TestMockTransportReadinto:
    def test_readinto_returns_bytes_read(self):
        t = MockTransport()
        t.buffer.extend(b"hello")
        buf = bytearray(16)
        n = t.readinto(buf)
        assert n == 5

    def test_readinto_fills_buffer_correctly(self):
        t = MockTransport()
        t.buffer.extend(b"hello")
        buf = bytearray(16)
        t.readinto(buf)
        assert buf[:5] == b"hello"

    def test_readinto_empty_returns_zero(self):
        t = MockTransport()
        buf = bytearray(16)
        assert t.readinto(buf) == 0

    def test_readinto_drains_internal_buffer(self):
        t = MockTransport()
        t.buffer.extend(b"abc")
        buf = bytearray(16)
        t.readinto(buf)
        assert len(t.buffer) == 0

    def test_readinto_partial_read_respects_buffer_size(self):
        t = MockTransport()
        t.buffer.extend(b"hello world")
        buf = bytearray(5)
        n = t.readinto(buf)
        assert n == 5
        assert buf == b"hello"
        assert t.buffer == bytearray(b" world")

    def test_readinto_after_close_returns_zero(self):
        t = MockTransport()
        t.buffer.extend(b"data")
        t.close()
        buf = bytearray(16)
        assert t.readinto(buf) == 0


class TestMockTransportWrite:
    def test_write_appends_data(self):
        t = MockTransport()
        data = bytearray(b"hello")
        t.write(memoryview(data))
        assert t.buffer == bytearray(b"hello")

    def test_write_returns_length(self):
        t = MockTransport()
        data = bytearray(b"hello")
        n = t.write(memoryview(data))
        assert n == 5

    def test_write_after_close_returns_zero(self):
        t = MockTransport()
        t.close()
        data = bytearray(b"hello")
        n = t.write(memoryview(data))
        assert n == 0

    def test_write_after_close_does_not_append(self):
        t = MockTransport()
        t.close()
        data = bytearray(b"hello")
        t.write(memoryview(data))
        assert len(t.buffer) == 0

    def test_write_memoryview_slice_arrives_intact(self):
        t = MockTransport()
        full = bytearray(b"__hello__")
        view = memoryview(full)[2:7]  # "hello" without copying
        t.write(view)
        assert t.buffer == bytearray(b"hello")

    def test_multiple_writes_accumulate(self):
        t = MockTransport()
        t.write(memoryview(bytearray(b"foo")))
        t.write(memoryview(bytearray(b"bar")))
        assert t.buffer == bytearray(b"foobar")


class TestMockTransportClose:
    def test_close_sets_closed_flag(self):
        t = MockTransport()
        assert not t.closed
        t.close()
        assert t.closed

    def test_close_is_idempotent(self):
        t = MockTransport()
        t.close()
        t.close()  # should not raise
        assert t.closed
