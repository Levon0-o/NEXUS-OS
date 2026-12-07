"""Read-only system metrics for NEXUS System Monitor."""
from __future__ import annotations
import platform
import time
from pathlib import Path
from typing import Any
import psutil

GPU_SENSOR_MARKERS = ("gpu", "graphics", "nvidia", "amdgpu", "radeon")


def format_rate(rate: float | None) -> str:
    if rate is None:
        return "—"
    value = max(0.0, float(rate))
    for unit in ("B/s", "KiB/s", "MiB/s", "GiB/s"):
        if value < 1024.0 or unit == "GiB/s":
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} GiB/s"


def format_bytes(value: int | float | None) -> str:
    if value is None:
        return "—"
    amount = max(0.0, float(value))
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if amount < 1024.0 or unit == "TiB":
            return f"{amount:.1f} {unit}"
        amount /= 1024.0
    return f"{amount:.1f} TiB"


def format_uptime(seconds: float) -> str:
    total = max(0, int(seconds))
    days, remainder = divmod(total, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes = remainder // 60
    if days:
        return f"{days}d {hours:02d}h"
    if hours:
        return f"{hours}h {minutes:02d}m"
    return f"{minutes}m"


def calculate_network_rates(current, previous, elapsed: float) -> list[dict[str, Any]]:
    """Calculate interface deltas; no synthetic first-sample or loopback rate."""
    if not previous or elapsed <= 0:
        return []
    result = []
    for name, (sent, received) in current.items():
        if name == "lo" or name not in previous:
            continue
        old_sent, old_received = previous[name]
        result.append({
            "name": name,
            "receive": max(0, received - old_received) / elapsed,
            "transmit": max(0, sent - old_sent) / elapsed,
        })
    return sorted(result, key=lambda x: x["receive"] + x["transmit"], reverse=True)


def read_cpu_model(cpuinfo_path: str = "/proc/cpuinfo") -> str:
    try:
        for line in Path(cpuinfo_path).read_text(encoding="utf-8", errors="replace").splitlines():
            key, separator, value = line.partition(":")
            if separator and key.strip().lower() in ("model name", "hardware", "processor"):
                model = value.strip()
                if model and not model.isdigit():
                    return model
    except OSError:
        pass
    return platform.processor() or "Processor name not reported"


def read_system_temperatures() -> list[dict[str, Any]]:
    """Read exposed CPU/system sensors; GPU telemetry stays in Gaming Hub."""
    try:
        sensors = psutil.sensors_temperatures(fahrenheit=False)
    except (AttributeError, OSError, NotImplementedError):
        return []
    result = []
    for sensor_name, entries in sensors.items():
        for entry in entries:
            label = (entry.label or sensor_name).strip()
            identity = f"{sensor_name} {label}".lower()
            if any(marker in identity for marker in GPU_SENSOR_MARKERS) or entry.current is None:
                continue
            try:
                value = float(entry.current)
            except (TypeError, ValueError):
                continue
            if -20.0 <= value <= 150.0:
                result.append({"sensor": label or sensor_name, "celsius": value})
    result.sort(key=lambda item: item["celsius"], reverse=True)
    return result[:8]


class SystemSampler:
    """Collect read-only system snapshots and calculate network counter deltas."""
    def __init__(self) -> None:
        self._previous_network = None
        self._previous_network_time = None

    @staticmethod
    def _network_counters() -> dict[str, tuple[int, int]]:
        result = {}
        for name, item in (psutil.net_io_counters(pernic=True) or {}).items():
            try:
                result[name] = (int(item.bytes_sent), int(item.bytes_recv))
            except (AttributeError, TypeError, ValueError):
                continue
        return result

    @staticmethod
    def _processes(logical_cpus: int) -> list[dict[str, Any]]:
        result = []
        divisor = max(1, logical_cpus)
        try:
            for process in psutil.process_iter(attrs=["pid", "name", "status", "memory_percent"]):
                try:
                    info = process.info
                    result.append({
                        "pid": int(info["pid"]),
                        "name": str(info.get("name") or "Unknown")[:96],
                        "status": str(info.get("status") or "unknown"),
                        "cpu_percent": max(0.0, float(process.cpu_percent(None))) / divisor,
                        "memory_percent": max(0.0, float(info.get("memory_percent") or 0.0)),
                    })
                except (psutil.Error, OSError, KeyError, TypeError, ValueError):
                    continue
        except (psutil.Error, OSError):
            return []
        result.sort(key=lambda p: (p["cpu_percent"], p["memory_percent"]), reverse=True)
        return result[:40]

    def sample(self) -> dict[str, Any]:
        # A short measured interval avoids an uninitialized startup CPU reading.
        cpu_percent = float(psutil.cpu_percent(interval=0.15) or 0.0)
        logical_cpus = int(psutil.cpu_count(logical=True) or 1)
        physical_cpus = psutil.cpu_count(logical=False)
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        disk = psutil.disk_usage("/")
        now = time.monotonic()
        network = self._network_counters()
        elapsed = now - self._previous_network_time if self._previous_network_time is not None else 0
        rates = calculate_network_rates(network, self._previous_network, elapsed)
        self._previous_network, self._previous_network_time = network, now
        try:
            uptime = max(0.0, time.time() - psutil.boot_time())
        except (AttributeError, OSError):
            uptime = 0.0
        return {
            "cpu_model": read_cpu_model(),
            "cpu_percent": min(100.0, max(0.0, cpu_percent)),
            "logical_cpus": logical_cpus,
            "physical_cpus": physical_cpus,
            "memory_total": int(memory.total),
            "memory_used": int(memory.used),
            "memory_available": int(memory.available),
            "memory_percent": min(100.0, max(0.0, float(memory.percent))),
            "swap_total": int(swap.total),
            "swap_used": int(swap.used),
            "swap_percent": min(100.0, max(0.0, float(swap.percent))),
            "disk_total": int(disk.total),
            "disk_used": int(disk.used),
            "disk_percent": min(100.0, max(0.0, float(disk.percent))),
            "uptime_seconds": uptime,
            "network": rates,
            "temperatures": read_system_temperatures(),
            "processes": self._processes(logical_cpus),
        }
