import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

APP_DIR = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/share/nexus-gaming-hub"
sys.path.insert(0, str(APP_DIR))

from PyQt6.QtWidgets import QApplication
import app as gaming_hub


TEST_SNAPSHOT = {
    "cpu": "NEXUS Test CPU",
    "memory": "4.0 GiB available / 8.0 GiB",
    "gpus": ["Example Vulkan GPU"],
    "renderer": "Example OpenGL Renderer",
    "gpu_metrics": [{"vendor": "NVIDIA", "name": "Example GPU", "temperature_c": 48, "utilization_percent": 30}],
    "gpu_metrics_summary": "Example GPU: 48 °C · 30% load",
    "vulkan_devices": ["Example Vulkan GPU"],
    "vulkan_status": "Detected",
    "tools": {
        "GameMode": True,
        "MangoHud": True,
        "Vulkan tools": True,
        "Vulkan driver package": True,
        "vkBasalt": False,
        "Controller test": True,
    },
    "controllers": ["js0"],
}


class GamingHubWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication([])

    @patch.object(gaming_hub.QMessageBox, "information")
    @patch.object(gaming_hub.QFileDialog, "getSaveFileName")
    @patch.object(gaming_hub, "scan_system", return_value=TEST_SNAPSHOT)
    def test_report_export_uses_selected_local_path(
        self, _scan, save_dialog, _message
    ):
        window = gaming_hub.GamingHub()
        self.assertIsNotNone(window.worker)
        self.assertTrue(window.worker.wait(3000))
        self.qt_app.processEvents()

        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "diagnostics.json"
            save_dialog.return_value = (str(destination), "JSON report (*.json)")
            window.export_report()
            self.assertTrue(destination.is_file())
            data = json.loads(destination.read_text(encoding="utf-8"))
            self.assertEqual(
                data["hardware"]["graphics_devices"],
                TEST_SNAPSHOT["gpus"],
            )
            self.assertTrue(data["privacy"]["local_only"])

        window.close()
        self.qt_app.processEvents()

    @patch.object(gaming_hub, "scan_system", return_value=TEST_SNAPSHOT)
    def test_window_builds_scans_and_navigates(self, _scan):
        window = gaming_hub.GamingHub()
        self.assertEqual(window.windowTitle(), "NEXUS Gaming Hub")
        self.assertEqual(window.stack.count(), 4)

        worker = window.worker
        self.assertIsNotNone(worker)
        self.assertTrue(worker.wait(3000))
        self.qt_app.processEvents()

        gpu_value = window.gpu_value.layout().itemAt(1).widget()
        self.assertEqual(gpu_value.text(), "Example Vulkan GPU")
        metrics_value = window.gpu_metrics_text.layout().itemAt(1).widget()
        self.assertEqual(metrics_value.text(), "Example GPU: 48 °C · 30% load")
        self.assertEqual(window.steam_button.isEnabled(), bool(__import__("shutil").which("steam")))

        window.change_page(1)
        self.assertEqual(window.stack.currentIndex(), 1)
        self.assertEqual(window.page_heading.text(), "Hardware")

        window.change_page(2)
        self.assertEqual(window.stack.currentIndex(), 2)
        self.assertEqual(window.page_heading.text(), "Toolkit")

        window.change_page(3)
        self.assertEqual(window.stack.currentIndex(), 3)
        self.assertEqual(window.page_heading.text(), "Performance")

        window.close()
        self.qt_app.processEvents()


if __name__ == "__main__":
    unittest.main()
