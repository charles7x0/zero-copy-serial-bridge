from typing import Protocol, runtime_checkable, Optional
import serial


@runtime_checkable
class Transport(Protocol):
    """
    Generic transport interface.
    Allows swapping Serial, TCP, mocks, etc.
    """

    def readinto(self, buffer: bytearray) -> int:
        ...

    def write(self, data: memoryview) -> int:
        ...

    def close(self) -> None:
        ...


class SerialTransport:
    """
    Serial port implementation of Transport.
    """

    def __init__(
        self,
        port: str,
        baud: int,
        timeout: float = 0.0,
    ) -> None:
        self.port = port
        self.baud = baud
        self.timeout = timeout
        self._ser: Optional[serial.Serial] = None

        self._open()

    def _open(self) -> None:
        self._ser = serial.Serial(
            port=self.port,
            baudrate=self.baud,
            timeout=self.timeout,
        )

    def readinto(self, buffer: bytearray) -> int:
        if not self._ser:
            raise RuntimeError("Serial port not open")

        return self._ser.readinto(buffer)

    def write(self, data: memoryview) -> int:
        if not self._ser:
            raise RuntimeError("Serial port not open")

        return self._ser.write(data)

    def close(self) -> None:
        if self._ser and self._ser.is_open:
            self._ser.close()


class MockTransport:
    """
    In-memory transport for testing.
    """

    def __init__(self) -> None:
        self.buffer = bytearray()
        self.closed = False

    def readinto(self, buffer: bytearray) -> int:
        if self.closed:
            return 0

        n = min(len(buffer), len(self.buffer))
        buffer[:n] = self.buffer[:n]
        del self.buffer[:n]
        return n

    def write(self, data: memoryview) -> int:
        if self.closed:
            return 0

        self.buffer.extend(data)
        return len(data)

    def close(self) -> None:
        self.closed = True
