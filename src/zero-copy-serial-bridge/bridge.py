import threading
import time
import logging
from typing import Optional
from .transport import Transport
from .metrics import Metrics
from .logging_config import get_logger


class SerialBridge:
    """
    Bidirectional bridge between two Transport endpoints.
    """

    def __init__(
        self,
        left: Transport,
        right: Transport,
        read_size: int = 4096,
        idle_sleep: float = 0.001,
        message_timeout: float = 0.05,
        metrics: Optional[Metrics] = None,
        verbose: bool = False,
    ) -> None:
        self.left = left
        self.right = right
        self.read_size = read_size
        self.idle_sleep = idle_sleep
        self.message_timeout = message_timeout

        self.stop_event = threading.Event()
        self.metrics = metrics or Metrics()

        self._threads: list[threading.Thread] = []
        self.verbose = verbose
        self.logger = get_logger()

    # ---------- Public API ----------

    def start(self) -> None:
        """
        Start bidirectional forwarding.
        """
        self._threads = [
            threading.Thread(
                target=self._forward,
                args=(self.left, self.right, "L→R"),
                daemon=True,
            ),
            threading.Thread(
                target=self._forward,
                args=(self.right, self.left, "R→L"),
                daemon=True,
            ),
        ]

        for t in self._threads:
            t.start()

    def stop(self) -> None:
        """
        Stop forwarding gracefully.
        """
        self.stop_event.set()

        for t in self._threads:
            t.join()

        self.left.close()
        self.right.close()

    def show_messages(self) -> None:
        """
        Display message count.
        """
        print(f"Messages forwarded: {self.metrics.snapshot().messages}")

    # ---------- Internal Logic ----------

    def _forward(
        self,
        src: Transport,
        dst: Transport,
        direction: str,
    ) -> None:
        """
        Forward data from src to dst using zero-copy memoryview.
        """

        buffer = bytearray(self.read_size)
        message = bytearray()
        last_activity = time.time()

        logger = logging.getLogger(__name__)

        while not self.stop_event.is_set():
            try:
                n = src.readinto(buffer)

                now = time.time()

                if n > 0:
                    view = memoryview(buffer)[:n]
                    dst.write(view)

                    message.extend(view)
                    last_activity = now

                    self.metrics.add_bytes(n)

                else:
                    # Flush message after timeout
                    if message and (now - last_activity >= self.message_timeout):
                        self.metrics.inc_messages()
                        self.logger.debug(f"[{direction}] {len(message)} bytes: {message}")
                        message.clear()
                        last_activity = now

                    time.sleep(self.idle_sleep)

            except Exception as e:
                print(f"Exception in {direction}: {e}")
                self.metrics.inc_errors()
                time.sleep(0.001)
