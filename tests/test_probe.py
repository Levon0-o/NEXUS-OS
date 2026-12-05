import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

APP_DIR = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/share/nexus-gaming-hub"
sys.path.insert(0, str(APP_DIR))

import probe


class ProbeTests(unittest.TestCase):
    def test_parse_gpu_devices(self):
        output = """00:02.0 VGA compatible controller: Intel Corporation UHD Graphics
01:00.0 3D controller: NVIDIA Corporation Device 28a1
02:00.0 Audio device: Example Audio
"""
        self.assertEqual(
            probe.parse_gpu_devices(output),
            [
                "Intel Corporation UHD Graphics",
                "NVIDIA Corporation Device 28a1",
            ],
        )

    def test_parse_gpu_devices_deduplicates(self):
        output = "VGA compatible controller: Example GPU\n3D controller: Example GPU\n"
        self.assertEqual(probe.parse_gpu_devices(output), ["Example GPU"])

    def test_parse_renderer(self):
        output = "OpenGL vendor string: Mesa\nOpenGL renderer string: AMD Radeon RX 7600\n"
        self.assertEqual(probe.parse_renderer(output), "AMD Radeon RX 7600")

    def test_parse_renderer_missing(self):
        self.assertEqual(probe.parse_renderer("OpenGL version string: 4.6"), "")

    def test_parse_vulkan_devices(self):
        output = "GPU0:\n    deviceName = Intel Graphics\nGPU1:\n    deviceName = NVIDIA GPU\n"
        self.assertEqual(
            probe.parse_vulkan_devices(output),
            ["Intel Graphics", "NVIDIA GPU"],
        )

    def test_parse_meminfo(self):
        info = "MemTotal:       16000000 kB\nMemAvailable:    8000000 kB\n"
        self.assertEqual(probe.parse_meminfo(info), (16000000, 8000000))

    def test_parse_meminfo_caps_available(self):
        info = "MemTotal: 100 kB\nMemAvailable: 200 kB\n"
        self.assertEqual(probe.parse_meminfo(info), (100, 100))

    def test_format_memory_missing(self):
        self.assertEqual(probe.format_memory(""), "Unavailable")

    def test_parse_nvidia_smi(self):
        output = "NVIDIA GeForce RTX 3050 Laptop GPU, 550.54, 47, 31, 1024, 6144"
        result = probe.parse_nvidia_smi(output)
        self.assertEqual(result["vendor"], "NVIDIA")
        self.assertEqual(result["temperature_c"], 47)
        self.assertEqual(result["utilization_percent"], 31)
        self.assertEqual(result["memory_used_mib"], 1024)

    def test_parse_nvidia_smi_unavailable_metrics(self):
        result = probe.parse_nvidia_smi("NVIDIA GPU, 550.54, N/A, N/A, N/A, N/A")
        self.assertIsNone(result["temperature_c"])
        self.assertIsNone(result["utilization_percent"])
        self.assertIsNone(result["memory_used_mib"])

    def test_parse_nvidia_smi_rejects_empty_data(self):
        self.assertIsNone(probe.parse_nvidia_smi(""))

    def test_format_gpu_metrics_never_invents_values(self):
        result = probe.format_gpu_metrics([
            {"vendor": "NVIDIA", "name": "Test GPU", "temperature_c": None, "utilization_percent": None}
        ])
        self.assertIn("telemetry unavailable", result)
        self.assertNotIn("°C", result)

    def test_read_amd_sysfs_metrics(self):
        import tempfile

        with tempfile.TemporaryDirectory() as temporary:
            device = Path(temporary) / "card0" / "device"
            (device / "hwmon" / "hwmon0").mkdir(parents=True)
            (device / "vendor").write_text("0x1002", encoding="ascii")
            (device / "gpu_busy_percent").write_text("52", encoding="ascii")
            (device / "hwmon" / "hwmon0" / "temp1_input").write_text(
                "63500", encoding="ascii"
            )
            result = probe.read_amd_sysfs_metrics(temporary)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["vendor"], "AMD")
        self.assertEqual(result[0]["utilization_percent"], 52)
        self.assertEqual(result[0]["temperature_c"], 64)

    def test_system_report_is_json_and_limits_metadata(self):
        snapshot = {
            "cpu": "Example CPU",
            "memory": "8 GiB",
            "gpus": ["Example GPU"],
            "renderer": "Example Renderer",
            "vulkan_status": "Detected",
            "vulkan_devices": ["Example GPU"],
            "gpu_metrics": [{"vendor": "NVIDIA", "temperature_c": 47}],
            "controllers": ["js0"],
            "tools": {"GameMode": True},
        }
        with tempfile.TemporaryDirectory() as temporary:
            os_release = Path(temporary) / "os-release"
            os_release.write_text(
                "\n".join(
                    [
                        'PRETTY_NAME="Debian GNU/Linux 13 (trixie)"',
                        "ID=debian",
                        'VERSION_ID="13"',
                        "VERSION_CODENAME=trixie",
                        "HOME=/home/private",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            report_path = Path(temporary) / "report.json"
            probe.export_system_report(
                str(report_path),
                snapshot,
                os_release_path=str(os_release),
                kernel_release="test-kernel",
            )
            report = json.loads(report_path.read_text(encoding="utf-8"))

        self.assertEqual(report["report_version"], 1)
        self.assertEqual(report["operating_system"]["codename"], "trixie")
        self.assertEqual(report["operating_system"]["kernel"], "test-kernel")
        self.assertEqual(report["hardware"]["graphics_devices"], ["Example GPU"])
        self.assertTrue(report["privacy"]["local_only"])
        self.assertNotIn("hostname", report)
        self.assertNotIn("HOME", json.dumps(report))

    @patch("probe.subprocess.run")
    def test_run_command_does_not_use_shell(self, mocked_run):
        mocked_run.return_value.returncode = 0
        mocked_run.return_value.stdout = "safe"
        status, output = probe.run_command(["lspci"])
        self.assertEqual((status, output), (0, "safe"))
        self.assertEqual(mocked_run.call_args.kwargs["shell"], False)

    @patch("probe.subprocess.run", side_effect=__import__("subprocess").TimeoutExpired(["vulkaninfo"], 1))
    def test_run_command_handles_timeout(self, _mocked_run):
        self.assertEqual(probe.run_command(["vulkaninfo"], timeout=1), (127, ""))


if __name__ == "__main__":
    unittest.main()
