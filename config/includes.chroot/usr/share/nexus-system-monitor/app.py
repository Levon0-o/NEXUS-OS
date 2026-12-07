"""NEXUS System Monitor — a lightweight, read-only desktop monitor."""
from __future__ import annotations
import sys
from datetime import datetime
from typing import Any
from PyQt6.QtCore import QThread, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QCloseEvent, QFont
from PyQt6.QtWidgets import (
    QApplication, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
    QMainWindow, QPushButton, QProgressBar, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)
from monitor import SystemSampler, format_bytes, format_rate, format_uptime

APP_NAME = "NEXUS System Monitor"
STYLESHEET = """
QMainWindow, QWidget#root { background: #0c0f14; color: #e7eaf0; }
QWidget { color: #e7eaf0; }
QFrame#panel { background: #131922; border: 1px solid #27313d; border-radius: 9px; }
QFrame#hero { background: #171d26; border: 1px solid #303a47; border-left: 3px solid #dc5361; border-radius: 9px; }
QLabel { color: #e7eaf0; }
QLabel#eyebrow { color: #e15b67; font-size: 10px; font-weight: 700; letter-spacing: 2px; }
QLabel#pageTitle { font-size: 25px; font-weight: 700; }
QLabel#cardTitle { color: #97a1b0; font-size: 10px; font-weight: 700; letter-spacing: 1px; }
QLabel#cardValue { font-size: 21px; font-weight: 700; }
QLabel#bodyText { color: #aab3c0; font-size: 12px; }
QLabel#muted { color: #8993a2; font-size: 11px; }
QLabel#status { color: #8bc7a3; font-size: 11px; font-weight: 600; }
QPushButton { background: #202936; color: #e7eaf0; border: 1px solid #344151; border-radius: 6px; padding: 8px 12px; font-weight: 600; }
QPushButton:hover { background: #293545; border-color: #536276; }
QPushButton:pressed { background: #17202a; }
QPushButton:checked { background: #2b2027; border-color: #a84652; }
QPushButton:disabled { color: #657080; background: #171d25; border-color: #2a333f; }
QProgressBar { background: #202936; border: 0; border-radius: 3px; height: 6px; }
QProgressBar::chunk { background: #dc5361; border-radius: 3px; }
QTableWidget { background: #10151c; alternate-background-color: #151d27; border: 1px solid #27313d; border-radius: 7px; gridline-color: #27313d; selection-background-color: #3a2730; selection-color: #ffffff; }
QHeaderView::section { background: #18212c; color: #aab3c0; border: 0; border-bottom: 1px solid #303a47; padding: 8px; font-size: 10px; font-weight: 700; }
QScrollBar:vertical { background: #10151c; width: 8px; margin: 3px 1px; }
QScrollBar::handle:vertical { background: #394655; border-radius: 4px; min-height: 28px; }
"""

def label(text: str, object_name: str = "") -> QLabel:
    widget = QLabel(text)
    widget.setWordWrap(True)
    if object_name:
        widget.setObjectName(object_name)
    return widget


def make_panel(title: str) -> tuple[QFrame, QLabel, QLabel]:
    frame = QFrame()
    frame.setObjectName("panel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(15, 13, 15, 13)
    layout.setSpacing(7)
    layout.addWidget(label(title.upper(), "cardTitle"))
    value, detail = label("—", "cardValue"), label("Waiting for first sample", "muted")
    layout.addWidget(value)
    layout.addWidget(detail)
    return frame, value, detail


def make_metric_card(title: str):
    frame, value, detail = make_panel(title)
    bar = QProgressBar()
    bar.setRange(0, 100)
    bar.setTextVisible(False)
    frame.layout().addWidget(bar)
    frame.setMinimumHeight(116)
    return frame, value, detail, bar


class SampleWorker(QThread):
    completed = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, sampler: SystemSampler):
        super().__init__()
        self.sampler = sampler

    def run(self):
        try:
            self.completed.emit(self.sampler.sample())
        except Exception as error:
            self.failed.emit(str(error))


class SystemMonitor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1180, 820)
        self.setMinimumSize(900, 650)
        self.sampler = SystemSampler()
        self.worker: SampleWorker | None = None

        root = QWidget()
        root.setObjectName("root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(25, 20, 25, 20)
        outer.setSpacing(15)
        self.setCentralWidget(root)

        top = QHBoxLayout()
        heading = QVBoxLayout()
        heading.setSpacing(3)
        heading.addWidget(label("NEXUS / SYSTEM", "eyebrow"))
        heading.addWidget(label("System Monitor", "pageTitle"))
        top.addLayout(heading)
        top.addStretch(1)
        self.status_label = label("INITIALISING", "status")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(self.status_label)
        self.refresh_button = QPushButton("Refresh now")
        self.refresh_button.clicked.connect(self.refresh)
        top.addWidget(self.refresh_button)
        self.pause_button = QPushButton("Pause")
        self.pause_button.setCheckable(True)
        self.pause_button.toggled.connect(self.toggle_updates)
        top.addWidget(self.pause_button)
        outer.addLayout(top)

        hero = QFrame()
        hero.setObjectName("hero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(18, 14, 18, 14)
        hero_layout.setSpacing(5)
        hero_layout.addWidget(label("LIVE SYSTEM TELEMETRY", "eyebrow"))
        hero_layout.addWidget(label("A read-only view of your system's current workload.", "bodyText"))
        hero_layout.addWidget(label("No process controls, overclocking, driver changes or automatic tuning.", "muted"))
        outer.addWidget(hero)

        metrics = QGridLayout()
        metrics.setHorizontalSpacing(12)
        metrics.setVerticalSpacing(12)
        self.metric_labels = {}
        for index, (key, title) in enumerate((
            ("cpu", "Processor load"), ("memory", "Memory usage"),
            ("disk", "Root filesystem"), ("uptime", "System uptime"),
        )):
            card, value, detail, bar = make_metric_card(title)
            self.metric_labels[key] = (value, detail, bar)
            metrics.addWidget(card, 0, index)
        outer.addLayout(metrics)

        middle = QHBoxLayout()
        middle.setSpacing(12)
        network_panel = QFrame()
        network_panel.setObjectName("panel")
        network_layout = QVBoxLayout(network_panel)
        network_layout.setContentsMargins(15, 13, 15, 13)
        network_layout.setSpacing(8)
        network_layout.addWidget(label("NETWORK INTERFACES", "cardTitle"))
        self.network_summary = label("Waiting for traffic sample", "bodyText")
        self.network_details = label("Rates become available after the next refresh.", "muted")
        network_layout.addWidget(self.network_summary)
        network_layout.addWidget(self.network_details)
        network_layout.addStretch(1)
        middle.addWidget(network_panel, 3)

        thermal_panel = QFrame()
        thermal_panel.setObjectName("panel")
        thermal_layout = QVBoxLayout(thermal_panel)
        thermal_layout.setContentsMargins(15, 13, 15, 13)
        thermal_layout.setSpacing(8)
        thermal_layout.addWidget(label("CPU & SYSTEM THERMALS", "cardTitle"))
        self.thermal_value = label("Not reported", "cardValue")
        self.thermal_detail = label("Only kernel-exposed sensors are shown. GPU sensors remain in Gaming Hub.", "muted")
        thermal_layout.addWidget(self.thermal_value)
        thermal_layout.addWidget(self.thermal_detail)
        thermal_layout.addStretch(1)
        middle.addWidget(thermal_panel, 2)
        outer.addLayout(middle)

        process_panel = QFrame()
        process_panel.setObjectName("panel")
        process_layout = QVBoxLayout(process_panel)
        process_layout.setContentsMargins(15, 13, 15, 13)
        process_layout.setSpacing(8)
        process_header = QHBoxLayout()
        process_header.addWidget(label("TOP PROCESSES", "cardTitle"))
        process_header.addStretch(1)
        self.process_count = label("—", "muted")
        process_header.addWidget(self.process_count)
        process_layout.addLayout(process_header)
        self.process_table = QTableWidget(0, 5)
        self.process_table.setHorizontalHeaderLabels(["PID", "PROCESS", "STATE", "CPU", "MEMORY"])
        self.process_table.setAlternatingRowColors(True)
        self.process_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.process_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.process_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.process_table.verticalHeader().setVisible(False)
        header = self.process_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for column in (2, 3, 4):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        self.process_table.setMinimumHeight(230)
        self.process_table.setSortingEnabled(False)
        process_layout.addWidget(self.process_table)
        outer.addWidget(process_panel, 1)

        footer = QHBoxLayout()
        self.cpu_model_label = label("Processor: detecting…", "muted")
        footer.addWidget(self.cpu_model_label, 1)
        self.updated_label = label("No sample yet", "muted")
        self.updated_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        footer.addWidget(self.updated_label)
        outer.addLayout(footer)

        self.setStyleSheet(STYLESHEET)
        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.refresh()

    def toggle_updates(self, paused: bool):
        if paused:
            self.timer.stop()
            self.pause_button.setText("Resume")
            self.status_label.setText("PAUSED")
        else:
            self.timer.start()
            self.pause_button.setText("Pause")
            self.status_label.setText("LIVE")
            self.refresh()

    def refresh(self):
        if self.worker is not None and self.worker.isRunning():
            return
        self.refresh_button.setEnabled(False)
        self.status_label.setText("SAMPLING")
        self.worker = SampleWorker(self.sampler)
        self.worker.completed.connect(self.apply_snapshot)
        self.worker.failed.connect(self.show_error)
        self.worker.finished.connect(self.sample_finished)
        self.worker.start()

    def sample_finished(self):
        self.refresh_button.setEnabled(True)
        self.worker = None

    @staticmethod
    def set_metric(value_label, detail_label, bar, value, detail, percentage):
        value_label.setText(value)
        detail_label.setText(detail)
        if percentage is None:
            bar.setValue(0)
            bar.setVisible(False)
        else:
            bar.setVisible(True)
            bar.setValue(int(min(100, max(0, round(percentage)))))

    def apply_snapshot(self, snapshot: dict[str, Any]):
        cpu = snapshot["cpu_percent"]
        value, detail, bar = self.metric_labels["cpu"]
        self.set_metric(value, detail, bar, f"{cpu:.1f}%",
            f"{snapshot['logical_cpus']} logical cores · {snapshot['physical_cpus'] or 'Unknown'} physical", cpu)

        memory = snapshot["memory_percent"]
        value, detail, bar = self.metric_labels["memory"]
        self.set_metric(value, detail, bar, f"{memory:.1f}%",
            f"{format_bytes(snapshot['memory_used'])} used of {format_bytes(snapshot['memory_total'])} · {format_bytes(snapshot['memory_available'])} available\\n"
            f"Swap: {format_bytes(snapshot['swap_used'])} of {format_bytes(snapshot['swap_total'])} "
            f"({snapshot['swap_percent']:.1f}%)",
            memory)

        disk = snapshot["disk_percent"]
        value, detail, bar = self.metric_labels["disk"]
        self.set_metric(value, detail, bar, f"{disk:.1f}%",
            f"{format_bytes(snapshot['disk_used'])} used of {format_bytes(snapshot['disk_total'])}", disk)

        value, detail, bar = self.metric_labels["uptime"]
        self.set_metric(value, detail, bar, format_uptime(snapshot["uptime_seconds"]),
            "Time since the last system boot", None)

        network = snapshot["network"]
        if network:
            self.network_summary.setText(f"{len(network)} non-loopback interfaces reporting traffic")
            self.network_details.setText("\n".join(
                f"{item['name']}: ↓ {format_rate(item['receive'])}  ↑ {format_rate(item['transmit'])}"
                for item in network[:5]
            ))
        else:
            self.network_summary.setText("Waiting for traffic sample")
            self.network_details.setText("No non-loopback interface delta is available yet. Virtual interfaces may expose separate counters.")

        temperatures = snapshot["temperatures"]
        if temperatures:
            hottest = temperatures[0]
            self.thermal_value.setText(f"{hottest['celsius']:.1f} °C")
            self.thermal_detail.setText(hottest["sensor"] + " · " + "  |  ".join(
                f"{item['sensor']}: {item['celsius']:.1f} °C" for item in temperatures[:4]
            ))
        else:
            self.thermal_value.setText("Not reported")
            self.thermal_detail.setText("No CPU/system temperature sensors are exposed by this kernel or driver.")

        processes = snapshot["processes"]
        self.process_table.setRowCount(len(processes))
        for row, process in enumerate(processes):
            values = (
                str(process["pid"]), process["name"], process["status"],
                f"{process['cpu_percent']:.1f}%", f"{process['memory_percent']:.1f}%",
            )
            for column, text in enumerate(values):
                item = QTableWidgetItem(text)
                if column in (0, 3, 4):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.process_table.setItem(row, column, item)

        self.process_count.setText(f"{len(processes)} shown · read-only")
        self.cpu_model_label.setText(snapshot["cpu_model"])
        self.updated_label.setText("Updated " + datetime.now().astimezone().strftime("%H:%M:%S"))
        self.status_label.setText("LIVE")

    def show_error(self, message: str):
        self.status_label.setText("SAMPLE ERROR")
        self.updated_label.setText(message[:180] or "Unknown sampling error")

    def closeEvent(self, event: QCloseEvent):
        self.timer.stop()
        if self.worker is not None and self.worker.isRunning():
            self.worker.wait()
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setFont(QFont("Sans Serif", 10))
    window = SystemMonitor()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
