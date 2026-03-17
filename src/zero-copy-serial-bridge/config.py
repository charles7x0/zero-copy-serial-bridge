from dataclasses import dataclass
import os


@dataclass(frozen=True)
class BridgeConfig:
    """
    Immutable configuration model for the serial bridge.
    """

    real_port: str
    virtual_port: str
    baud: int = 115200
    read_size: int = 4096
    idle_sleep: float = 0.001
    message_timeout: float = 0.05
    verbose: bool = False  # Add this


# ---------- Builders ----------

def from_env() -> BridgeConfig:
    """
    Build config from environment variables.
    """

    return BridgeConfig(
        real_port=_require_env("REAL_PORT"),
        virtual_port=_require_env("VIRTUAL_PORT"),
        baud=int(os.getenv("BAUD", 230400)),
        read_size=int(os.getenv("READ_SIZE", 4096)),
        idle_sleep=float(os.getenv("IDLE_SLEEP", 0.001)),
        message_timeout=float(os.getenv("MESSAGE_TIMEOUT", 0.05)),
        verbose=bool(os.getenv("VERBOSE", False)),
    )


def from_args(args) -> BridgeConfig:
    """
    Build config from argparse namespace.
    """

    return BridgeConfig(
        real_port=args.real_port,
        virtual_port=args.virtual_port,
        baud=args.baud,
        read_size=args.read_size,
        idle_sleep=args.idle_sleep,
        message_timeout=args.message_timeout,
        verbose=args.verbose,
    )


# ---------- Validation Helpers ----------

def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value
