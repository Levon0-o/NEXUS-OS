"""NEXUS Welcome — a safe, per-user first-run guide for the KDE desktop."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Sequence

from PyQt6.QtCore import Qt, QProcess
from PyQt6.QtGui import QCloseEvent, QFont
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


APP_NAME = "NEXUS Welcome"
SCHEMA_VERSION = 1

# Fixed, non-privileged desktop actions. No shell is involved and no arbitrary
# commands or user-supplied arguments are ever executed.
ACTIONS: dict[str, tuple[str, tuple[str, ...]]] = {
    "network": ("systemsettings", ("kcm_networkmanagement",)),
    "updates": ("plasma-discover", ()),
    "personalize": ("systemsettings", ()),
    "gaming": ("nexus-gaming-hub", ()),
}

STYLE = """
QMainWindow, QWidget#root { background: #0c0f14; color: #e7eaf0; }
QLabel { color: #e7eaf0; }
QLabel#eyebrow { color: #e15b67; font-size: 10px; font-weight: 700; letter-spacing: 2px; }
QLabel#title { font-size: 31px; font-weight: 750; }
QLabel#subtitle { color: #aab3c0; font-size: 13px; }
QLabel#cardTitle { font-size: 15px; font-weight: 700; }
QLabel#cardDescription { color: #aab3c0; font-size: 12px; }
QLabel#stepNumber { color: #e15b67; font-size: 11px; font-weight: 800; }
QLabel#muted { color: #8793a3; font-size: 11px; }
QLabel#status { color: #93c9a8; font-size: 11px; font-weight: 650; }
QFrame#hero { background: #151c26; border: 1px solid #2b3644; border-left: 3px solid #dc5361; border-radius: 10px; }
QFrame#card { background: #121923; border: 1px solid #27313d; border-radius: 9px; }
QFrame#footer { background: #111720; border: 1px solid #27313d; border-radius: 9px; }
QPushButton { background: #202936; color: #e7eaf0; border: 1px solid #344151; border-radius: 6px; padding: 9px 13px; font-weight: 650; }
QPushButton:hover { background: #293545; border-color: #536276; }
QPushButton:pressed { background: #17202a; }
QPushButton:disabled { color: #657080; background: #171d25; border-color: #2a333f; }
QPushButton#primary { background: #b83f4d; border: 1px solid #d45a67; color: white; }
QPushButton#primary:hover { background: #ca4b59; }
QPushButton#quiet { background: transparent; border-color: transparent; color: #aab3c0; }
QPushButton#quiet:hover { background: #1b2430; color: white; }
"""


def get_state_path() -> Path:
    """Return the standard per-user XDG state location."""
    config_home = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return config_home / "nexus-os" / "first-run.json"


def setup_is_complete(state_path: Path | None = None) -> bool:
    """Read the completion marker; malformed or missing state means not complete."""
    path = state_path or get_state_path()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return False
    return (
        isinstance(payload, dict)
        and payload.get("schema_version") == SCHEMA_VERSION
        and payload.get("completed") is True
    )


def mark_setup_complete(state_path: Path | None = None) -> Path:
    """Atomically persist a minimal completion marker with user-only permissions."""
    path = state_path or get_state_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".first-run-",
        suffix=".tmp",
        dir=str(path.parent),
        text=True,
    )
    temporary_path = Path(temporary_name)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "completed": True,
    }

    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    except Exception:
        try:
            os.close(descriptor)
        except OSError:
            pass
        try:
            temporary_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise

    return path


def action_available(action_id: str) -> bool:
    """Check that the fixed desktop executable for an action exists."""
    action = ACTIONS.get(action_id)
    return bool(action and shutil.which(action[0]))


def launch_action(action_id: str) -> bool:
    """Start one fixed desktop action without a shell or elevated privileges."""
    action = ACTIONS.get(action_id)
    if action is None:
        return False

    executable, arguments = action
    resolved = shutil.which(executable)
    if not resolved:
        return False

    started, _process_id = QProcess.startDetached(resolved, list(arguments))
    return bool(started)


def session_description() -> str:
    """Describe the current desktop session without collecting user identity."""
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "KDE Plasma")
    session_type = os.environ.get("XDG_SESSION_TYPE", "unknown").lower()
    if not desktop:
        desktop = "KDE Plasma"
    return f"{desktop}  /  {session_type}"


def build_action_card(
    number: str,
    title: str,
    description: str,
    action_id: str,
    button_text: str,
    click_handler,
) -> QFrame:
    card = QFrame()
    card.setObjectName("card")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(17, 15, 17, 15)
    layout.setSpacing(9)

    top = QHBoxLayout()
    top.addWidget(_label(number, "stepNumber"))
    top.addStretch(1)
    available = action_available(action_id)
    top.addWidget(_label("AVAILABLE" if available else "NOT INSTALLED", "status" if available else "muted"))
    layout.addLayout(top)
    layout.addWidget(_label(title, "cardTitle"))
    layout.addWidget(_label(description, "cardDescription"))
    layout.addStretch(1)

    button = QPushButton(button_text)
    button.setEnabled(available)
    button.clicked.connect(click_handler)
    layout.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
    card.setMinimumHeight(174)
    return card


def _label(text: str, object_name: str = "") -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    if object_name:
        label.setObjectName(object_name)
    return label


class WelcomeWindow(QMainWindow):
    def __init__(self, state_path: Path | None = None) -> None:
        super().__init__()
        self.state_path = state_path or get_state_path()
        self.setWindowTitle(APP_NAME)
        self.resize(1000, 720)
        self.setMinimumSize(820, 620)

        root = QWidget()
        root.setObjectName("root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(29, 25, 29, 23)
        outer.setSpacing(15)
        self.setCentralWidget(root)

        top = QHBoxLayout()
        brand = QVBoxLayout()
        brand.setSpacing(3)
        brand.addWidget(_label("N E X U S", "eyebrow"))
        heading = _label("Welcome to your desktop.", "title")
        brand.addWidget(heading)
        brand.addWidget(_label(
            "A few optional steps to get your system ready. You stay in control of every change.",
            "subtitle",
        ))
        top.addLayout(brand, 1)
        top.addStretch(1)
        version = _label("FIRST-RUN GUIDE  /  01", "eyebrow")
        version.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(version)
        outer.addLayout(top)

        hero = QFrame()
        hero.setObjectName("hero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(20, 15, 20, 15)
        hero_layout.setSpacing(6)
        hero_layout.addWidget(_label("SYSTEM SETUP", "eyebrow"))
        hero_layout.addWidget(_label(
            "Start with the essentials. Nothing is installed, updated or reconfigured in the background.",
            "subtitle",
        ))
        outer.addWidget(hero)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        cards = (
            (
                "01",
                "Connect to a network",
                "Open KDE network settings to connect to Wi-Fi or configure a wired connection.",
                "network",
                "Open network settings",
            ),
            (
                "02",
                "Review software updates",
                "Open Discover to review available updates. Updates are never applied automatically by this guide.",
                "updates",
                "Open Discover",
            ),
            (
                "03",
                "Make the desktop yours",
                "Adjust display, appearance, input devices and other desktop preferences in KDE System Settings.",
                "personalize",
                "Open System Settings",
            ),
            (
                "04",
                "Explore gaming tools",
                "Open NEXUS Gaming Hub for local graphics, Vulkan and installed gaming-tool diagnostics.",
                "gaming",
                "Open Gaming Hub",
            ),
        )
        self.action_buttons: dict[str, QPushButton] = {}
        for index, (number, title, description, action_id, button_text) in enumerate(cards):
            card = self._create_card(number, title, description, action_id, button_text)
            grid.addWidget(card, index // 2, index % 2)
        outer.addLayout(grid, 1)

        footer = QFrame()
        footer.setObjectName("footer")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(15, 12, 15, 12)
        footer_layout.setSpacing(12)

        info = QVBoxLayout()
        info.setSpacing(3)
        info.addWidget(_label("YOUR SESSION", "eyebrow"))
        info.addWidget(_label(session_description(), "cardTitle"))
        info.addWidget(_label(
            "Setup completion is saved only in your user configuration. No account or telemetry is used.",
            "muted",
        ))
        footer_layout.addLayout(info, 1)

        self.finish_button = QPushButton("Finish setup")
        self.finish_button.setObjectName("primary")
        self.finish_button.clicked.connect(self.finish_setup)
        footer_layout.addWidget(self.finish_button, 0, Qt.AlignmentFlag.AlignVCenter)
        outer.addWidget(footer)

        self.completion_note = _label("", "status")
        self.completion_note.setAlignment(Qt.AlignmentFlag.AlignRight)
        outer.addWidget(self.completion_note)

        self.setStyleSheet(STYLE)

    def _create_card(
        self,
        number: str,
        title: str,
        description: str,
        action_id: str,
        button_text: str,
    ) -> QFrame:
        card = build_action_card(
            number,
            title,
            description,
            action_id,
            button_text,
            lambda checked=False, key=action_id: self._launch(key),
        )
        button = card.findChild(QPushButton)
        if button is not None:
            self.action_buttons[action_id] = button
        return card

    def _launch(self, action_id: str) -> None:
        if not launch_action(action_id):
            QMessageBox.warning(
                self,
                "Application unavailable",
                "The selected desktop application is not available in this installation.",
            )

    def finish_setup(self) -> None:
        try:
            mark_setup_complete(self.state_path)
        except OSError as error:
            QMessageBox.warning(
                self,
                "Could not save setup state",
                f"NEXUS could not save the completion marker: {error}",
            )
            return

        self.finish_button.setEnabled(False)
        self.finish_button.setText("Setup complete")
        self.completion_note.setText(
            "You are all set. NEXUS Welcome remains available from the applications menu."
        )

    def closeEvent(self, event: QCloseEvent) -> None:
        event.accept()


def main(argv: Sequence[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument(
        "--first-run",
        action="store_true",
        help="Exit without opening the window after setup has been completed.",
    )
    args = parser.parse_args(argv)

    if args.first_run and setup_is_complete():
        return 0

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    window = WelcomeWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
