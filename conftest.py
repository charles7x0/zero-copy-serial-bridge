import sys
import types
from pathlib import Path

# The package directory uses hyphens which Python can't import directly.
# Register it under a valid module name: zero_copy_serial_bridge
pkg_dir = Path(__file__).parent / "src" / "zero-copy-serial-bridge"

pkg = types.ModuleType("zero_copy_serial_bridge")
pkg.__path__ = [str(pkg_dir)]
pkg.__package__ = "zero_copy_serial_bridge"
sys.modules["zero_copy_serial_bridge"] = pkg
