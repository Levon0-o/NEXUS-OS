import sys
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
