import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="serial-bridge",
        description="High-performance bidirectional serial bridge (zero-copy).",
    )

    # Required arguments
    parser.add_argument(
        "--real-port",
        required=True,
        help="Real serial port (e.g., COM5 or /dev/ttyUSB0)",
    )

    parser.add_argument(
        "--virtual-port",
        required=True,
        help="Virtual serial port (e.g., COM10 or /dev/ttyV0)",
    )

    # Optional arguments
    parser.add_argument(
        "--baud",
        type=int,
        default=230400,
        help="Baud rate (default: 230400)",
    )

    parser.add_argument(
        "--read-size",
        type=int,
        default=4096,
        help="Read buffer size in bytes (default: 4096)",
    )

    parser.add_argument(
        "--idle-sleep",
        type=float,
        default=0.001,
        help="Sleep time when idle in seconds (default: 0.001)",
    )

    parser.add_argument(
        "--message-timeout",
        type=float,
        default=0.05,
        help="Flush message timeout in seconds (default: 0.05)",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="serial-bridge 1.0.0",
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show each message as it's forwarded"
    )

    return parser


def parse_args():
    parser = build_parser()
    return parser.parse_args()
