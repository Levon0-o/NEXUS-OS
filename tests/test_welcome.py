import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

APP_DIR = (
    Path(__file__).resolve().parents[1]
    / "config/includes.chroot/usr/share/nexus-welcome"
)
SPEC = importlib.util.spec_from_file_location(
    "nexus_welcome_app",
    APP_DIR / "app.py",
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load the NEXUS Welcome application module.")
welcome = importlib.util.module_from_spec(SPEC)
sys_modules = __import__("sys").modules
sys_modules[SPEC.name] = welcome
SPEC.loader.exec_module(welcome)

from PyQt6.QtWidgets import QApplication


class FirstRunStateTests(unittest.TestCase):
    def test_completion_marker_round_trip_is_minimal(self):
        with tempfile.TemporaryDirectory() as temporary:
            marker = Path(temporary) / "config" / "nexus-os" / "first-run.json"

            self.assertFalse(welcome.setup_is_complete(marker))
            written = welcome.mark_setup_complete(marker)

            self.assertEqual(written, marker)
            self.assertTrue(welcome.setup_is_complete(marker))
            payload = json.loads(marker.read_text(encoding="utf-8"))
            self.assertEqual(
                payload,
                {"schema_version": 1, "completed": True},
            )
            self.assertEqual(marker.stat().st_mode & 0o777, 0o600)

    def test_malformed_or_unsupported_state_does_not_skip_setup(self):
        with tempfile.TemporaryDirectory() as temporary:
            marker = Path(temporary) / "first-run.json"

            marker.write_text("{invalid", encoding="utf-8")
            self.assertFalse(welcome.setup_is_complete(marker))

            marker.write_text(
                json.dumps({"schema_version": 99, "completed": True}),
                encoding="utf-8",
            )
            self.assertFalse(welcome.setup_is_complete(marker))

            marker.write_text(
                json.dumps({"schema_version": 1, "completed": False}),
                encoding="utf-8",
            )
            self.assertFalse(welcome.setup_is_complete(marker))

    def test_first_run_mode_exits_when_marker_exists(self):
        with tempfile.TemporaryDirectory() as temporary:
            marker = Path(temporary) / "first-run.json"
            welcome.mark_setup_complete(marker)

            with patch.object(welcome, "get_state_path", return_value=marker):
                self.assertEqual(welcome.main(["--first-run"]), 0)


class DesktopActionTests(unittest.TestCase):
    def test_actions_are_a_fixed_allowlist(self):
        self.assertEqual(
            set(welcome.ACTIONS),
            {"network", "updates", "personalize", "gaming"},
        )
        self.assertFalse(welcome.launch_action("not-an-action"))

    @patch.object(welcome.QProcess, "startDetached", return_value=(True, 123))
    @patch.object(welcome.shutil, "which", return_value="/usr/bin/systemsettings")
    def test_launch_uses_resolved_program_without_a_shell(self, which, start):
        self.assertTrue(welcome.launch_action("network"))
        which.assert_called_once_with("systemsettings")
        start.assert_called_once_with(
            "/usr/bin/systemsettings",
            ["kcm_networkmanagement"],
        )

    @patch.object(welcome.shutil, "which", return_value=None)
    def test_missing_application_is_not_launched(self, _which):
        self.assertFalse(welcome.action_available("updates"))
        self.assertFalse(welcome.launch_action("updates"))


class WelcomeWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication([])

    @patch.object(welcome.shutil, "which", return_value="/usr/bin/test-app")
    def test_window_exposes_all_four_setup_actions(self, _which):
        with tempfile.TemporaryDirectory() as temporary:
            marker = Path(temporary) / "first-run.json"
            window = welcome.WelcomeWindow(marker)
            self.assertEqual(window.windowTitle(), "NEXUS Welcome")
            self.assertEqual(
                set(window.action_buttons),
                {"network", "updates", "personalize", "gaming"},
            )
            for button in window.action_buttons.values():
                self.assertTrue(button.isEnabled())

            window.finish_setup()

            self.assertTrue(welcome.setup_is_complete(marker))
            self.assertFalse(window.finish_button.isEnabled())
            self.assertEqual(window.finish_button.text(), "Setup complete")

            window.close()
            self.qt_app.processEvents()

    @patch.object(welcome.shutil, "which", return_value=None)
    def test_unavailable_tools_are_disabled(self, _which):
        with tempfile.TemporaryDirectory() as temporary:
            window = welcome.WelcomeWindow(
                Path(temporary) / "first-run.json"
            )
            self.assertTrue(
                all(not button.isEnabled() for button in window.action_buttons.values())
            )
            window.close()
            self.qt_app.processEvents()


if __name__ == "__main__":
    unittest.main()
