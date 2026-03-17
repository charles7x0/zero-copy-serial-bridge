import pytest
from dataclasses import FrozenInstanceError
from unittest.mock import patch
from zero_copy_serial_bridge.config import BridgeConfig, from_args, from_env


class TestBridgeConfigDefaults:
    def test_default_baud(self):
        c = BridgeConfig(real_port="COM1", virtual_port="COM2")
        assert c.baud == 115200

    def test_default_read_size(self):
        c = BridgeConfig(real_port="COM1", virtual_port="COM2")
        assert c.read_size == 4096

    def test_default_idle_sleep(self):
        c = BridgeConfig(real_port="COM1", virtual_port="COM2")
        assert c.idle_sleep == 0.001

    def test_default_message_timeout(self):
        c = BridgeConfig(real_port="COM1", virtual_port="COM2")
        assert c.message_timeout == 0.05

    def test_default_verbose(self):
        c = BridgeConfig(real_port="COM1", virtual_port="COM2")
        assert c.verbose is False

    def test_is_frozen(self):
        c = BridgeConfig(real_port="COM1", virtual_port="COM2")
        with pytest.raises(FrozenInstanceError):
            c.baud = 9600


class TestFromArgs:
    class FakeArgs:
        real_port = "COM5"
        virtual_port = "COM10"
        baud = 230400
        read_size = 2048
        idle_sleep = 0.002
        message_timeout = 0.1
        verbose = True

    def test_maps_ports(self):
        c = from_args(self.FakeArgs())
        assert c.real_port == "COM5"
        assert c.virtual_port == "COM10"

    def test_maps_baud(self):
        c = from_args(self.FakeArgs())
        assert c.baud == 230400

    def test_maps_read_size(self):
        c = from_args(self.FakeArgs())
        assert c.read_size == 2048

    def test_maps_idle_sleep(self):
        c = from_args(self.FakeArgs())
        assert c.idle_sleep == 0.002

    def test_maps_message_timeout(self):
        c = from_args(self.FakeArgs())
        assert c.message_timeout == 0.1

    def test_maps_verbose(self):
        c = from_args(self.FakeArgs())
        assert c.verbose is True


class TestFromEnv:
    def test_reads_required_ports(self):
        env = {"REAL_PORT": "/dev/ttyUSB0", "VIRTUAL_PORT": "/dev/ttyV0"}
        with patch.dict("os.environ", env, clear=True):
            c = from_env()
        assert c.real_port == "/dev/ttyUSB0"
        assert c.virtual_port == "/dev/ttyV0"

    def test_reads_optional_baud(self):
        env = {"REAL_PORT": "COM1", "VIRTUAL_PORT": "COM2", "BAUD": "9600"}
        with patch.dict("os.environ", env, clear=True):
            c = from_env()
        assert c.baud == 9600

    def test_reads_optional_read_size(self):
        env = {"REAL_PORT": "COM1", "VIRTUAL_PORT": "COM2", "READ_SIZE": "1024"}
        with patch.dict("os.environ", env, clear=True):
            c = from_env()
        assert c.read_size == 1024

    def test_missing_real_port_raises(self):
        with patch.dict("os.environ", {"VIRTUAL_PORT": "COM2"}, clear=True):
            with pytest.raises(ValueError, match="REAL_PORT"):
                from_env()

    def test_missing_virtual_port_raises(self):
        with patch.dict("os.environ", {"REAL_PORT": "COM1"}, clear=True):
            with pytest.raises(ValueError, match="VIRTUAL_PORT"):
                from_env()
