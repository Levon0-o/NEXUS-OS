"""NEXUS Gaming Hub — read-only system overview and launcher entry point."""

from __future__ import annotations

import os
import shlex
import sys
from pathlib import Path

from PyQt6.QtCore import QProcess, QThread, Qt, pyqtSignal
from PyQt6.QtGui import QCloseEvent, QFont
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from probe import export_system_report, scan_system
from performance import build_launch_plan, get_performance_status, start_game


APP_NAME = "NEXUS Gaming Hub"

STYLESHEET = """
QMainWindow, QWidget#root { background: #0c0f14; color: #e7eaf0; }
QFrame#sidebar { background: #10151c; border-right: 1px solid #252c36; }
QLabel { color: #e7eaf0; }
QLabel#muted { color: #8993a2; }
QLabel#eyebrow { color: #e15b67; font-size: 10px; font-weight: 700; letter-spacing: 2px; }
QLabel#pageTitle { font-size: 25px; font-weight: 700; }
QLabel#cardTitle { color: #97a1b0; font-size: 11px; font-weight: 700; }
QLabel#cardValue { font-size: 17px; font-weight: 650; }
QLabel#bodyText { color: #aab3c0; font-size: 12px; }
QFrame#panel { background: #131922; border: 1px solid #27313d; border-radius: 9px; }
QFrame#hero { background: #171d26; border: 1px solid #303a47; border-left: 3px solid #dc5361; border-radius: 9px; }
QPushButton { background: #202936; color: #e7eaf0; border: 1px solid #344151; border-radius: 6px; padding: 9px 13px; font-weight: 600; }
QPushButton:hover { background: #293545; border-color: #536276; }
QPushButton:pressed { background: #17202a; }
QPushButton:disabled { color: #657080; background: #171d25; border-color: #2a333f; }
QPushButton#nav { background: transparent; border: 0; border-radius: 6px; color: #9aa5b4; text-align: left; padding: 12px 13px; }
QPushButton#nav:hover { background: #1b2430; color: #ffffff; }
QPushButton#nav:checked { background: #2b2027; color: #ffffff; border-left: 2px solid #e15b67; }
QPushButton#primary { background: #b83f4d; border: 1px solid #d45a67; color: white; }
QPushButton#primary:hover { background: #ca4b59; }
QLabel#statusGood { color: #8bc7a3; font-weight: 650; }
QLabel#statusOff { color: #e0b16f; font-weight: 650; }
QLabel#rule { color: #394453; }
QScrollArea#pageScroll { border: 0; background: transparent; }
QScrollBar:vertical { background: #10151c; width: 8px; margin: 3px 1px; }
QScrollBar::handle:vertical { background: #394655; border-radius: 4px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #536276; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
"""



def make_label(text: str, object_name: str = "") -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    if object_name:
        label.setObjectName(object_name)
    return label


def make_panel(title: str, value: str, detail: str = "") -> QFrame:
    panel = QFrame()
    panel.setObjectName("panel")
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(8)
    layout.addWidget(make_label(title.upper(), "cardTitle"))
    layout.addWidget(make_label(value, "cardValue"))
    if detail:
        layout.addWidget(make_label(detail, "bodyText"))
    layout.addStretch(1)
    panel.setMinimumHeight(112)
    return panel


class ScanWorker(QThread):
    completed = pyqtSignal(object)

    def run(self) -> None:
        snapshot = scan_system()
        snapshot["performance"] = get_performance_status()
        self.completed.emit(snapshot)


class GamingHub(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1120, 760)
        self.setMinimumSize(900, 620)
        self.snapshot: dict[str, object] = {}
        self.performance_status: dict[str, object] = {}
        self.worker: ScanWorker | None = None
        self.nav_buttons: list[QPushButton] = []

        root = QWidget()
        root.setObjectName("root")
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.setCentralWidget(root)

        outer.addWidget(self._build_sidebar())
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(28, 23, 28, 22)
        content_layout.setSpacing(17)

        top = QHBoxLayout()
        heading = QVBoxLayout()
        heading.addWidget(make_label("NEXUS / GAMING CONTROL", "eyebrow"))
        self.page_heading = make_label("Overview", "pageTitle")
        heading.addWidget(self.page_heading)
        top.addLayout(heading)
        top.addStretch(1)
        self.refresh_button = QPushButton("Refresh system scan")
        self.refresh_button.clicked.connect(self.refresh_scan)
        top.addWidget(self.refresh_button)
        self.export_button = QPushButton("Export report")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_report)
        top.addWidget(self.export_button)
        content_layout.addLayout(top)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._wrap_scroll(self._build_overview()))
        self.stack.addWidget(self._wrap_scroll(self._build_hardware()))
        self.stack.addWidget(self._wrap_scroll(self._build_tools()))
        self.stack.addWidget(self._wrap_scroll(self._build_performance()))
        content_layout.addWidget(self.stack, 1)
        outer.addWidget(content, 1)

        self.setStyleSheet(STYLESHEET)
        self.refresh_scan()

    @staticmethod
    def _wrap_scroll(page: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setObjectName("pageScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(page)
        return scroll

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(205)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(17, 22, 17, 18)
        layout.setSpacing(8)

        brand = QVBoxLayout()
        brand.setSpacing(2)
        wordmark = make_label("NEXUS", "")
        wordmark.setFont(QFont("Sans Serif", 20, QFont.Weight.Bold))
        brand.addWidget(wordmark)
        brand.addWidget(make_label("GAMING HUB  /  0.1", "eyebrow"))
        layout.addLayout(brand)
        layout.addSpacing(25)

        for text, index in (("Overview", 0), ("Hardware", 1), ("Toolkit", 2), ("Performance", 3)):
            button = QPushButton(text)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.change_page(i))
            self.nav_buttons.append(button)
            layout.addWidget(button)
        self.nav_buttons[0].setChecked(True)

        layout.addStretch(1)
        layout.addWidget(make_label("GAMING-FIRST\nDESKTOP LINUX", "eyebrow"))
        layout.addWidget(make_label("Performance controls are opt-in and limited to the selected game. No permanent tuning or driver changes.", "muted"))
        return sidebar

    def _build_overview(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)

        hero = QFrame()
        hero.setObjectName("hero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(21, 17, 21, 17)
        hero_layout.setSpacing(7)
        hero_layout.addWidget(make_label("READY WHEN YOU ARE", "eyebrow"))
        hero_layout.addWidget(make_label("Your gaming environment, at a glance.", "pageTitle"))
        hero_layout.addWidget(make_label(
            "Check graphics support, performance tools and connected controllers without changing system settings.",
            "bodyText",
        ))
        layout.addWidget(hero)

        summary = QGridLayout()
        summary.setHorizontalSpacing(12)
        summary.setVerticalSpacing(12)
        self.gpu_value = make_panel("Graphics device", "Scanning…", "PCI display controller")
        self.vulkan_value = make_panel("Vulkan runtime", "Scanning…", "Graphics API detection")
        self.memory_value = make_panel("System memory", "Scanning…", "Available / total")
        summary.addWidget(self.gpu_value, 0, 0)
        summary.addWidget(self.vulkan_value, 0, 1)
        summary.addWidget(self.memory_value, 0, 2)
        layout.addLayout(summary)

        section = QHBoxLayout()
        section.addWidget(make_label("GAMING TOOLKIT", "cardTitle"))
        section.addStretch(1)
        section.addWidget(make_label("Installed components are detected locally", "muted"))
        layout.addLayout(section)

        tools_grid = QGridLayout()
        tools_grid.setHorizontalSpacing(12)
        tools_grid.setVerticalSpacing(12)
        self.tool_labels: dict[str, QLabel] = {}
        for index, name in enumerate(("GameMode", "MangoHud", "Vulkan tools", "Vulkan driver package")):
            panel = QFrame()
            panel.setObjectName("panel")
            box = QVBoxLayout(panel)
            box.setContentsMargins(14, 12, 14, 12)
            line = QHBoxLayout()
            line.addWidget(make_label(name, "cardValue"))
            status = make_label("Checking…", "muted")
            status.setAlignment(Qt.AlignmentFlag.AlignRight)
            line.addWidget(status)
            box.addLayout(line)
            self.tool_labels[name] = status
            tools_grid.addWidget(panel, index // 2, index % 2)
        layout.addLayout(tools_grid)

        launch_row = QHBoxLayout()
        launch_row.addWidget(make_label("QUICK LAUNCH", "cardTitle"))
        launch_row.addStretch(1)
        self.steam_button = QPushButton("Steam not detected")
        self.steam_button.clicked.connect(lambda: self.launch_program("steam"))
        self.lutris_button = QPushButton("Lutris not detected")
        self.lutris_button.clicked.connect(lambda: self.launch_program("lutris"))
        launch_row.addWidget(self.steam_button)
        launch_row.addWidget(self.lutris_button)
        layout.addLayout(launch_row)
        layout.addStretch(1)
        return page

    def _build_hardware(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(13)
        layout.addWidget(make_label("Hardware overview", "pageTitle"))
        layout.addWidget(make_label("Detected from local Linux system interfaces. This page does not benchmark or stress hardware.", "bodyText"))

        self.cpu_text = make_panel("Processor", "Scanning…")
        self.gpu_text = make_panel("Graphics devices", "Scanning…")
        self.renderer_text = make_panel("Active renderer", "Scanning…")
        self.gpu_metrics_text = make_panel("Live GPU telemetry", "Scanning…")
        self.vulkan_text = make_panel("Vulkan devices", "Scanning…")
        self.controller_text = make_panel("Controllers", "Scanning…")
        for panel in (self.cpu_text, self.gpu_text, self.renderer_text, self.gpu_metrics_text, self.vulkan_text, self.controller_text):
            layout.addWidget(panel)
        layout.addStretch(1)
        return page

    def _build_tools(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(13)
        layout.addWidget(make_label("Gaming toolkit", "pageTitle"))
        layout.addWidget(make_label("A transparent inventory of installed utilities. Missing items are reported, never installed automatically.", "bodyText"))
        self.toolkit_rows: dict[str, QLabel] = {}
        for title, description in (
            ("GameMode", "Per-game performance requests through the GameMode daemon."),
            ("MangoHud", "On-screen frame-rate and hardware telemetry overlay."),
            ("Vulkan tools", "Vulkan loader diagnostics and device enumeration."),
            ("Mesa Vulkan driver", "Open graphics driver package for supported Intel and AMD GPUs."),
            ("vkBasalt", "Optional Vulkan post-processing layer."),
            ("Controller diagnostics", "Joystick device detection and local test utility."),
        ):
            panel = QFrame()
            panel.setObjectName("panel")
            box = QVBoxLayout(panel)
            box.setContentsMargins(16, 12, 16, 12)
            header = QHBoxLayout()
            header.addWidget(make_label(title, "cardValue"))
            header.addStretch(1)
            status = make_label("Checking…", "muted")
            header.addWidget(status)
            box.addLayout(header)
            box.addWidget(make_label(description, "bodyText"))
            self.toolkit_rows[title] = status
            layout.addWidget(panel)
        layout.addStretch(1)
        return page

    def _build_performance(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(13)
        layout.addWidget(make_label("NEXUS Performance Engine", "pageTitle"))
        layout.addWidget(make_label(
            "Launch games with supported optimisations. Any performance power profile is held only while that game runs.",
            "bodyText",
        ))

        status_panel = QFrame()
        status_panel.setObjectName("panel")
        status_layout = QVBoxLayout(status_panel)
        status_layout.setContentsMargins(16, 14, 16, 14)
        status_layout.setSpacing(8)
        status_layout.addWidget(make_label("DETECTED INTEGRATIONS", "cardTitle"))
        self.performance_status_labels: dict[str, QLabel] = {}
        for key, title in (
            ("gamemode", "GameMode"),
            ("power", "Performance power profile"),
            ("mangohud", "MangoHud"),
            ("gamescope", "Gamescope"),
            ("zram", "ZRAM memory device"),
        ):
            line = QHBoxLayout()
            line.addWidget(make_label(title, "cardValue"))
            line.addStretch(1)
            label = make_label("Scanning…", "muted")
            line.addWidget(label)
            status_layout.addLayout(line)
            self.performance_status_labels[key] = label
        layout.addWidget(status_panel)

        game_panel = QFrame()
        game_panel.setObjectName("panel")
        game_layout = QVBoxLayout(game_panel)
        game_layout.setContentsMargins(16, 14, 16, 14)
        game_layout.setSpacing(10)
        game_layout.addWidget(make_label("GAME LAUNCH PROFILE", "cardTitle"))

        executable_row = QHBoxLayout()
        self.game_path_input = QLineEdit()
        self.game_path_input.setPlaceholderText("Select a native game executable…")
        executable_row.addWidget(self.game_path_input, 1)
        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self.browse_game)
        executable_row.addWidget(browse_button)
        game_layout.addLayout(executable_row)

        self.game_args_input = QLineEdit()
        self.game_args_input.setPlaceholderText("Optional game arguments")
        game_layout.addWidget(self.game_args_input)

        options_row = QHBoxLayout()
        self.gamemode_check = QCheckBox("GameMode")
        self.gamemode_check.setChecked(True)
        options_row.addWidget(self.gamemode_check)
        self.mangohud_check = QCheckBox("MangoHud overlay")
        options_row.addWidget(self.mangohud_check)
        self.gamescope_check = QCheckBox("Gamescope")
        options_row.addWidget(self.gamescope_check)
        options_row.addStretch(1)
        game_layout.addLayout(options_row)

        gpu_row = QHBoxLayout()
        gpu_row.addWidget(make_label("GPU selection", "cardTitle"))
        self.gpu_mode_combo = QComboBox()
        self.gpu_mode_combo.addItem("Automatic", "auto")
        gpu_row.addWidget(self.gpu_mode_combo)
        gpu_row.addStretch(1)
        game_layout.addLayout(gpu_row)

        launch_row = QHBoxLayout()
        launch_row.addStretch(1)
        self.launch_game_button = QPushButton("Launch with NEXUS Boost")
        self.launch_game_button.setObjectName("primary")
        self.launch_game_button.clicked.connect(self.launch_selected_game)
        launch_row.addWidget(self.launch_game_button)
        game_layout.addLayout(launch_row)
        layout.addWidget(game_panel)

        steam_panel = QFrame()
        steam_panel.setObjectName("hero")
        steam_layout = QVBoxLayout(steam_panel)
        steam_layout.setContentsMargins(16, 13, 16, 13)
        steam_layout.setSpacing(6)
        steam_layout.addWidget(make_label("STEAM LAUNCH OPTION", "eyebrow"))
        steam_layout.addWidget(make_label(
            "Put this in a game's Steam launch options to use NEXUS GameMode and supported performance-profile handling:",
            "bodyText",
        ))
        command_row = QHBoxLayout()
        command_row.addWidget(make_label("nexus-game -- %command%", "cardValue"), 1)
        copy_button = QPushButton("Copy")
        copy_button.clicked.connect(
            lambda: QApplication.clipboard().setText("nexus-game -- %command%")
        )
        command_row.addWidget(copy_button)
        steam_layout.addLayout(command_row)
        layout.addWidget(steam_panel)
        layout.addWidget(make_label(
            "No overclocking, fan-curve changes, process killing or service disabling. Gamescope and MangoHud remain optional.",
            "muted",
        ))
        layout.addStretch(1)
        return page

    def _apply_performance_status(self, status: dict[str, object]) -> None:
        self.performance_status = status
        values = {
            "gamemode": "Available" if status.get("gamemode_available") else "Not installed",
            "power": (
                f"Available · {status.get('active_power_profile', 'unknown')} active ({status.get('power_source', 'power source unknown')})"
                if status.get("power_profile_supported") and status.get("power_profile_available")
                else ("Available, but disabled on battery / unknown power source" if status.get("power_profile_supported") else "No supported performance profile")
            ),
            "mangohud": "Available" if status.get("mangohud_available") else "Not installed",
            "gamescope": "Available" if status.get("gamescope_available") else "Optional · not installed",
            "zram": (
                ", ".join(status.get("zram_devices", []))
                if status.get("zram_active")
                else "Not detected"
            ),
        }
        flags = {
            "gamemode": bool(status.get("gamemode_available")),
            "power": bool(status.get("power_profile_available")),
            "mangohud": bool(status.get("mangohud_available")),
            "gamescope": bool(status.get("gamescope_available")),
            "zram": bool(status.get("zram_active")),
        }
        for key, value in values.items():
            label = self.performance_status_labels[key]
            label.setText(str(value))
            label.setObjectName("statusGood" if flags[key] else "statusOff")
            label.style().unpolish(label)
            label.style().polish(label)

        self.gamemode_check.setEnabled(flags["gamemode"])
        self.gamemode_check.setChecked(flags["gamemode"])
        self.mangohud_check.setEnabled(flags["mangohud"])
        self.gamescope_check.setEnabled(flags["gamescope"])

        current = self.gpu_mode_combo.currentData()
        self.gpu_mode_combo.clear()
        labels = {
            "auto": "Automatic",
            "nvidia": "NVIDIA PRIME offload",
            "amd": "AMD PRIME offload",
        }
        for mode in status.get("gpu_modes", ["auto"]):
            self.gpu_mode_combo.addItem(labels.get(str(mode), str(mode)), str(mode))
        index = self.gpu_mode_combo.findData(current)
        if index >= 0:
            self.gpu_mode_combo.setCurrentIndex(index)

    def browse_game(self) -> None:
        filename, _filter = QFileDialog.getOpenFileName(
            self,
            "Select game executable",
            str(Path.home()),
            "Executable files (*)",
        )
        if filename:
            self.game_path_input.setText(filename)

    def launch_selected_game(self) -> None:
        executable = self.game_path_input.text().strip()
        if not executable:
            QMessageBox.information(self, "Select a game", "Choose a game executable first.")
            return
        path = Path(executable).expanduser()
        if not path.is_file() or not os.access(path, os.X_OK):
            QMessageBox.warning(
                self,
                "Executable unavailable",
                "The selected file is not an executable file for this system.",
            )
            return
        try:
            arguments = shlex.split(self.game_args_input.text(), posix=True)
            plan = build_launch_plan(
                [str(path), *arguments],
                gpu_mode=str(self.gpu_mode_combo.currentData() or "auto"),
                use_gamemode=self.gamemode_check.isChecked(),
                use_mangohud=self.mangohud_check.isChecked(),
                use_gamescope=self.gamescope_check.isChecked(),
            )
            start_game(plan)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Game launch failed", str(error))
            return
        QMessageBox.information(
            self,
            "Game started",
            f"Started {path.name}.\n\nActive integrations: {', '.join(plan.integrations)}",
        )

    def change_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.page_heading.setText(("Overview", "Hardware", "Toolkit", "Performance")[index])
        for number, button in enumerate(self.nav_buttons):
            button.setChecked(number == index)

    def refresh_scan(self) -> None:
        if self.worker and self.worker.isRunning():
            return
        self.refresh_button.setEnabled(False)
        self.refresh_button.setText("Scanning…")
        self.worker = ScanWorker(self)
        self.worker.completed.connect(self.apply_snapshot)
        self.worker.finished.connect(self.scan_finished)
        self.worker.start()

    def scan_finished(self) -> None:
        self.refresh_button.setEnabled(True)
        self.refresh_button.setText("Refresh system scan")

    def apply_snapshot(self, snapshot: object) -> None:
        if not isinstance(snapshot, dict):
            return
        self.snapshot = snapshot
        performance_status = snapshot.get("performance", {})
        if isinstance(performance_status, dict):
            self._apply_performance_status(performance_status)
        self.export_button.setEnabled(True)
        gpus = snapshot.get("gpus", [])
        gpu_text = "; ".join(gpus) if gpus else "No PCI display device reported"
        first_gpu = gpus[0] if gpus else "Not detected"
        self._replace_panel(self.gpu_value, first_gpu, "PCI display controller")
        self._replace_panel(self.vulkan_value, str(snapshot.get("vulkan_status", "Unknown")), "Graphics API detection")
        self._replace_panel(self.memory_value, str(snapshot.get("memory", "Unavailable")), "Available / total")

        tools = snapshot.get("tools", {})
        if not isinstance(tools, dict):
            tools = {}
        for name, label in self.tool_labels.items():
            label.setText("Installed" if tools.get(name) else "Not detected")
            label.setObjectName("statusGood" if tools.get(name) else "statusOff")
            label.style().unpolish(label)
            label.style().polish(label)

        self._replace_panel(self.cpu_text, str(snapshot.get("cpu", "Unavailable")))
        self._replace_panel(self.gpu_text, gpu_text)
        self._replace_panel(self.renderer_text, str(snapshot.get("renderer", "Unavailable")))
        self._replace_panel(
            self.gpu_metrics_text,
            str(snapshot.get("gpu_metrics_summary", "No supported live telemetry interface detected")),
        )
        vulkan_devices = snapshot.get("vulkan_devices", [])
        self._replace_panel(self.vulkan_text, "; ".join(vulkan_devices) if vulkan_devices else "No Vulkan device reported")
        controllers = snapshot.get("controllers", [])
        self._replace_panel(self.controller_text, ", ".join(controllers) if controllers else "No /dev/input/js* devices detected")

        toolkit_map = {
            "GameMode": "GameMode",
            "MangoHud": "MangoHud",
            "Vulkan tools": "Vulkan tools",
            "Mesa Vulkan driver": "Vulkan driver package",
            "vkBasalt": "vkBasalt",
            "Controller diagnostics": "Controller test",
        }
        for title, key in toolkit_map.items():
            found = bool(tools.get(key))
            self.toolkit_rows[title].setText("Installed" if found else "Not detected")
            self.toolkit_rows[title].setObjectName("statusGood" if found else "statusOff")
            self.toolkit_rows[title].style().unpolish(self.toolkit_rows[title])
            self.toolkit_rows[title].style().polish(self.toolkit_rows[title])

        self._set_launcher(self.steam_button, "steam", "Steam")
        self._set_launcher(self.lutris_button, "lutris", "Lutris")

    def export_report(self) -> None:
        if not self.snapshot:
            QMessageBox.information(
                self,
                "No system report yet",
                "Run the system scan before exporting a hardware report.",
            )
            return

        filename, _selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export NEXUS hardware report",
            str(Path.home() / "nexus-hardware-report.json"),
            "JSON report (*.json)",
        )
        if not filename:
            return

        destination = Path(filename)
        if destination.suffix.lower() != ".json":
            destination = destination.with_suffix(".json")
        try:
            export_system_report(str(destination), self.snapshot)
        except OSError as error:
            QMessageBox.warning(
                self,
                "Report export failed",
                f"Could not save the report: {error}",
            )
            return

        QMessageBox.information(
            self,
            "Report exported",
            "The hardware report was saved locally. It contains device and driver diagnostics, "
            "but no username, hostname, IP address or file paths. It is not uploaded or shared.",
        )

    @staticmethod
    def _replace_panel(panel: QFrame, value: str, detail: str = "") -> None:
        layout = panel.layout()
        if layout is None:
            return
        value_label = layout.itemAt(1).widget()
        value_label.setText(value)
        if detail and layout.count() > 2:
            detail_label = layout.itemAt(2).widget()
            if isinstance(detail_label, QLabel):
                detail_label.setText(detail)

    @staticmethod
    def _set_launcher(button: QPushButton, command: str, label: str) -> None:
        from shutil import which
        available = which(command) is not None
        button.setEnabled(available)
        button.setText(f"Launch {label}" if available else f"{label} not detected")

    def launch_program(self, command: str) -> None:
        from shutil import which
        executable = which(command)
        if not executable:
            QMessageBox.information(
                self,
                "Launcher unavailable",
                f"{command.capitalize()} is not installed. NEXUS Gaming Hub does not install software automatically.",
            )
            return
        result = QProcess.startDetached(executable, [])
        started = result[0] if isinstance(result, tuple) else bool(result)
        if not started:
            QMessageBox.warning(self, "Launch failed", f"Could not start {command}.")

    def closeEvent(self, event: QCloseEvent) -> None:
        # Keep the QThread alive until its bounded system probes finish.
        if self.worker and self.worker.isRunning():
            event.ignore()
            if not getattr(self, "_close_pending", False):
                self._close_pending = True
                self.refresh_button.setEnabled(False)
                self.refresh_button.setText("Finishing scan before closing…")
                self.worker.finished.connect(self.close)
            return
        event.accept()

def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    window = GamingHub()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
