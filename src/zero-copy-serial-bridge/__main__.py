import time
import sys

from .cli import parse_args
from .config import from_args
from .transport import SerialTransport
from .bridge import SerialBridge
from .metrics import Metrics
from .logging_config import configure_logging


def main() -> None:

    metrics = None
    bridge = None

    try:
        # ---------- Parse CLI ----------
        args = parse_args()
        config = from_args(args)

        # ---------- Configure Logging ----------
        configure_logging(verbose=config.verbose)

        # ---------- Initialize Components ----------
        left_transport = SerialTransport(config.real_port, config.baud)
        right_transport = SerialTransport(config.virtual_port, config.baud)

        metrics = Metrics()

        bridge = SerialBridge(
            left=left_transport,
            right=right_transport,
            read_size=config.read_size,
            idle_sleep=config.idle_sleep,
            message_timeout=config.message_timeout,
            metrics=metrics,
            verbose=config.verbose,
        )

        # ---------- Start Bridge ----------
        print(
            f"Bridge running: "
            f"{config.real_port} <-> {config.virtual_port} "
            f"at {config.baud} bps"
        )

        bridge.start()

        # Keep main thread alive
        while True:
            time.sleep(0.001)

    except KeyboardInterrupt:
        print("\nStopping bridge...")

    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        sys.exit(1)

    finally:
        try:
            bridge.stop()
        except Exception:
            pass

        print("Bridge stopped.")
        print("Final metrics:", metrics)

if __name__ == "__main__":
    main()