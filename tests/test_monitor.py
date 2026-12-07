import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "config/includes.chroot/usr/share/nexus-system-monitor"))
import monitor


class FormatTests(unittest.TestCase):
    def test_unknown_rate_is_not_reported_as_zero(self):
        self.assertEqual(monitor.format_rate(None), "—")

    def test_rate_and_byte_units_scale(self):
        self.assertEqual(monitor.format_rate(1024), "1.0 KiB/s")
        self.assertEqual(monitor.format_bytes(1024), "1.0 KiB")
        self.assertEqual(monitor.format_bytes(None), "—")

    def test_uptime_format(self):
        self.assertEqual(monitor.format_uptime(90061), "1d 01h")
        self.assertEqual(monitor.format_uptime(3600), "1h 00m")
        self.assertEqual(monitor.format_uptime(59), "0m")


class NetworkRateTests(unittest.TestCase):
    def test_calculates_rates_and_excludes_loopback(self):
        before = {"lo": (1000, 1000), "enp1s0": (2000, 5000)}
        after = {"lo": (9000, 9000), "enp1s0": (5000, 11000)}
        result = monitor.calculate_network_rates(after, before, 2.0)
        self.assertEqual(result, [{
            "name": "enp1s0", "receive": 3000.0, "transmit": 1500.0
        }])

    def test_first_sample_has_no_fake_rate(self):
        self.assertEqual(monitor.calculate_network_rates({"eth0": (1, 1)}, None, 0), [])

    def test_counter_reset_never_creates_negative_rate(self):
        result = monitor.calculate_network_rates(
            {"eth0": (5, 6)}, {"eth0": (100, 100)}, 1.0
        )
        self.assertEqual(result[0]["transmit"], 0)
        self.assertEqual(result[0]["receive"], 0)


class TemperatureTests(unittest.TestCase):
    def test_omits_gpu_sensors_and_invalid_values(self):
        sensors = {
            "coretemp": [
                SimpleNamespace(label="Package id 0", current=54.0),
                SimpleNamespace(label="Core 0", current=None),
            ],
            "amdgpu": [SimpleNamespace(label="edge", current=61.0)],
        }
        with patch.object(monitor.psutil, "sensors_temperatures", return_value=sensors):
            self.assertEqual(
                monitor.read_system_temperatures(),
                [{"sensor": "Package id 0", "celsius": 54.0}],
            )

    def test_unsupported_sensor_api_returns_empty_list(self):
        with patch.object(monitor.psutil, "sensors_temperatures", side_effect=NotImplementedError):
            self.assertEqual(monitor.read_system_temperatures(), [])


class CpuModelTests(unittest.TestCase):
    def test_reads_cpu_model(self):
        with patch.object(
            monitor.Path, "read_text",
            return_value="processor : 0\nmodel name : Test CPU 9000\n",
        ):
            self.assertEqual(monitor.read_cpu_model("/not-used"), "Test CPU 9000")


if __name__ == "__main__":
    unittest.main()
