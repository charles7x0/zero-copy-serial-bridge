import threading
from dataclasses import dataclass, asdict
from typing import Dict


@dataclass
class MetricsSnapshot:
    bytes_forwarded: int
    messages: int
    errors: int


class Metrics:
    """
    Thread-safe metrics collector for the bridge.
    """

    def __init__(self) -> None:
        self._bytes_forwarded = 0
        self._messages = 0
        self._errors = 0
        self._lock = threading.Lock()

    # ---------- Increment Methods ----------

    def add_bytes(self, n: int) -> None:
        with self._lock:
            self._bytes_forwarded += n

    def inc_messages(self) -> None:
        with self._lock:
            self._messages += 1

    def inc_errors(self) -> None:
        with self._lock:
            self._errors += 1

    # ---------- Read Methods ----------

    def snapshot(self) -> MetricsSnapshot:
        with self._lock:
            return MetricsSnapshot(
                bytes_forwarded=self._bytes_forwarded,
                messages=self._messages,
                errors=self._errors,
            )

    def as_dict(self) -> Dict[str, int]:
        return asdict(self.snapshot())

    # ---------- Utility ----------

    def __str__(self) -> str:
        s = self.snapshot()
        return (
            f"Metrics("
            f"bytes_forwarded={s.bytes_forwarded}, "
            f"messages={s.messages}, "
            f"errors={s.errors}"
            f")"
        )