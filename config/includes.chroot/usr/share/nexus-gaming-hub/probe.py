"""Read-only hardware and gaming capability probes for NEXUS OS."""

from __future__ import annotations

import csv
import json
import platform
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

def run_command(
    command: list[str], timeout: float = 6.0
) -> tuple[int, str]:
    """Run a fixed argv without a shell and return (status, stdout)."""
    try:
        completed = subprocess.run(
            command,
            shell=False,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (FileNotFoundError, PermissionError, subprocess.TimeoutExpired, OSError):
        return 127, ""
    return completed.returncode, completed.stdout[:24000]


def parse_gpu_devices(lspci_output: str) -> list[str]:
    """Extract display-controller descriptions from lspci output."""
    results: list[str] = []
    pattern = re.compile(
        r"^(?:[0-9a-f:.]+\s+)?(?:VGA compatible controller|3D controller|Display controller):\s*(.+)$",
        re.IGNORECASE,
    )
    for line in lspci_output.splitlines():
        match = pattern.search(line.strip())
        if match:
            name = match.group(1).strip()
            if name and name not in results:
                results.append(name)
    return results


def parse_renderer(glxinfo_output: str) -> str:
    """Return the active OpenGL renderer if glxinfo reports one."""
    for line in glxinfo_output.splitlines():
        if "OpenGL renderer string:" in line:
            return line.split("OpenGL renderer string:", 1)[1].strip()
    return ""


def parse_vulkan_devices(vulkan_output: str) -> list[str]:
    """Extract Vulkan device names from vulkaninfo's summary output."""
    results: list[str] = []
    pattern = re.compile(r"deviceName\s*=\s*(.+)", re.IGNORECASE)
    for line in vulkan_output.splitlines():
        match = pattern.search(line)
        if match:
            name = match.group(1).strip()
            if name and name not in results:
                results.append(name)
    return results


def parse_meminfo(meminfo: str) -> tuple[int, int]:
    """Return (total_kib, available_kib); zeroes mean unavailable."""
    values: dict[str, int] = {}
    for line in meminfo.splitlines():
        match = re.match(r"^(MemTotal|MemAvailable):\s+(\d+)", line)
        if match:
            values[match.group(1)] = int(match.group(2))
    total = values.get("MemTotal", 0)
    available = values.get("MemAvailable", 0)
    return total, min(available, total) if total else 0


def format_memory(meminfo: str) -> str:
    total, available = parse_meminfo(meminfo)
    if not total:
        return "Unavailable"
    total_gib = total / 1024 / 1024
    available_gib = available / 1024 / 1024
    return f"{available_gib:.1f} GiB available / {total_gib:.1f} GiB"


def read_cpu_model(cpuinfo_path: str = "/proc/cpuinfo") -> str:
    try:
        content = Path(cpuinfo_path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "Unavailable"
    for line in content.splitlines():
        if line.startswith(("model name", "Hardware", "Processor")):
            _, _, value = line.partition(":")
            if value.strip():
                return value.strip()
    return "Unavailable"


def package_installed(package: str) -> bool:
    """Check dpkg state without invoking a shell or changing the system."""
    if not shutil.which("dpkg-query"):
        return False
    status, output = run_command(
        ["dpkg-query", "-W", "-f=${Status}", package],
        timeout=2.0,
    )
    return status == 0 and output.strip() == "install ok installed"


def executable_available(name: str) -> bool:
    return shutil.which(name) is not None


def parse_nvidia_smi(output: str) -> dict[str, object] | None:
    """Parse one nvidia-smi CSV telemetry row; unknown fields stay unavailable."""
    rows = list(csv.reader(output.splitlines()))
    if not rows or len(rows[0]) < 6:
        return None
    fields = [field.strip() for field in rows[0]]

    def number(value: str) -> int | None:
        if not value or value.upper() in {"N/A", "[NOT SUPPORTED]"}:
            return None
        try:
            return int(float(value))
        except ValueError:
            return None

    if not fields[0]:
        return None
    return {
        "vendor": "NVIDIA",
        "name": fields[0],
        "driver": fields[1] or None,
        "temperature_c": number(fields[2]),
        "utilization_percent": number(fields[3]),
        "memory_used_mib": number(fields[4]),
        "memory_total_mib": number(fields[5]),
    }


def read_nvidia_metrics() -> list[dict[str, object]]:
    """Read NVIDIA telemetry when the vendor utility and driver are available."""
    if not executable_available("nvidia-smi"):
        return []
    status, output = run_command(
        [
            "nvidia-smi",
            "--query-gpu=name,driver_version,temperature.gpu,utilization.gpu,memory.used,memory.total",
            "--format=csv,noheader,nounits",
        ],
        timeout=3.0,
    )
    if status != 0:
        return []
    rows = list(csv.reader(output.splitlines()))
    metrics: list[dict[str, object]] = []
    for row in rows:
        parsed = parse_nvidia_smi(",".join(row))
        if parsed:
            metrics.append(parsed)
    return metrics


def read_amd_sysfs_metrics(
    sysfs_root: str = "/sys/class/drm",
) -> list[dict[str, object]]:
    """Read AMD GPU busy percentage and temperature from read-only sysfs nodes."""
    results: list[dict[str, object]] = []
    root = Path(sysfs_root)
    if not root.exists():
        return results

    for device_path in sorted(root.glob("card[0-9]/device")):
        try:
            vendor = (device_path / "vendor").read_text(
                encoding="ascii", errors="ignore"
            ).strip().lower()
        except OSError:
            continue
        if vendor != "0x1002":
            continue

        record: dict[str, object] = {
            "vendor": "AMD",
            "name": f"AMD GPU ({device_path.parent.name})",
        }
        try:
            busy = int(
                (device_path / "gpu_busy_percent").read_text(
                    encoding="ascii", errors="ignore"
                ).strip()
            )
            if 0 <= busy <= 100:
                record["utilization_percent"] = busy
        except (OSError, ValueError):
            pass

        for temperature_path in sorted(
            device_path.glob("hwmon/hwmon*/temp*_input")
        ):
            try:
                millidegrees = int(
                    temperature_path.read_text(
                        encoding="ascii", errors="ignore"
                    ).strip()
                )
            except (OSError, ValueError):
                continue
            if 0 < millidegrees < 150000:
                record["temperature_c"] = round(millidegrees / 1000)
                break

        if "utilization_percent" in record or "temperature_c" in record:
            results.append(record)
    return results


def format_gpu_metrics(metrics: list[dict[str, object]]) -> str:
    """Format only telemetry values explicitly supplied by a driver."""
    if not metrics:
        return "No supported live telemetry interface detected"

    lines: list[str] = []
    for metric in metrics:
        details: list[str] = []
        if metric.get("temperature_c") is not None:
            details.append(f"{metric['temperature_c']} °C")
        if metric.get("utilization_percent") is not None:
            details.append(f"{metric['utilization_percent']}% load")
        if metric.get("memory_used_mib") is not None and metric.get("memory_total_mib") is not None:
            details.append(
                f"{metric['memory_used_mib']} / {metric['memory_total_mib']} MiB VRAM"
            )
        if details:
            lines.append(f"{metric.get('name', metric.get('vendor', 'GPU'))}: " + " · ".join(details))
        else:
            lines.append(f"{metric.get('name', metric.get('vendor', 'GPU'))}: telemetry unavailable")
    return "\n".join(lines)




def read_os_release(path: str = "/etc/os-release") -> dict[str, str]:
    """Read a small, non-identifying subset of operating-system metadata."""
    allowed = {"PRETTY_NAME", "ID", "VERSION_ID", "VERSION_CODENAME"}
    values: dict[str, str] = {}
    try:
        lines = Path(path).read_text(
            encoding="utf-8", errors="replace"
        ).splitlines()
    except OSError:
        return values
    for line in lines:
        key, separator, value = line.partition("=")
        if separator and key in allowed:
            values[key] = value.strip().strip('"').strip("'")
    return values


def build_system_report(
    snapshot: dict[str, object],
    os_release_path: str = "/etc/os-release",
    kernel_release: str | None = None,
) -> dict[str, object]:
    """Build a support report without usernames, hostnames, IPs or file paths."""
    os_info = read_os_release(os_release_path)
    tools = snapshot.get("tools", {})
    if not isinstance(tools, dict):
        tools = {}
    gpu_metrics = snapshot.get("gpu_metrics", [])
    if not isinstance(gpu_metrics, list):
        gpu_metrics = []

    def as_string_list(value: object) -> list[str]:
        if not isinstance(value, list):
            return []
        return [str(item) for item in value]

    return {
        "report_version": 1,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "operating_system": {
            "name": os_info.get("PRETTY_NAME", "Unknown"),
            "id": os_info.get("ID", "unknown"),
            "version": os_info.get("VERSION_ID", "unknown"),
            "codename": os_info.get("VERSION_CODENAME", "unknown"),
            "kernel": kernel_release or platform.release(),
        },
        "hardware": {
            "cpu": str(snapshot.get("cpu", "Unavailable")),
            "memory": str(snapshot.get("memory", "Unavailable")),
            "graphics_devices": as_string_list(snapshot.get("gpus")),
            "active_opengl_renderer": str(snapshot.get("renderer", "Unavailable")),
            "vulkan_status": str(snapshot.get("vulkan_status", "Unknown")),
            "vulkan_devices": as_string_list(snapshot.get("vulkan_devices")),
            "gpu_telemetry": gpu_metrics,
            "controllers": as_string_list(snapshot.get("controllers")),
        },
        "gaming_software": {
            str(name): bool(installed) for name, installed in tools.items()
        },
        "privacy": {
            "contains_username": False,
            "contains_hostname": False,
            "contains_ip_addresses": False,
            "contains_file_paths": False,
            "local_only": True,
        },
    }


def export_system_report(
    path: str,
    snapshot: dict[str, object],
    os_release_path: str = "/etc/os-release",
    kernel_release: str | None = None,
) -> None:
    """Write a user-requested JSON diagnostics report to the chosen local path."""
    report = build_system_report(
        snapshot,
        os_release_path=os_release_path,
        kernel_release=kernel_release,
    )
    Path(path).write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + chr(10),
        encoding="utf-8",
    )


def scan_system() -> dict[str, object]:
    """Collect a compact, read-only snapshot for the desktop hub."""
    lspci_status, lspci_output = run_command(["lspci"], timeout=4.0)
    gpu_devices = parse_gpu_devices(lspci_output) if lspci_status == 0 else []

    gl_status, gl_output = run_command(["glxinfo", "-B"], timeout=6.0)
    renderer = parse_renderer(gl_output) if gl_status == 0 else ""

    vulkan_status, vulkan_output = run_command(
        ["vulkaninfo", "--summary"], timeout=9.0
    )
    vulkan_devices = (
        parse_vulkan_devices(vulkan_output) if vulkan_status == 0 else []
    )

    try:
        meminfo = Path("/proc/meminfo").read_text(
            encoding="utf-8", errors="replace"
        )
    except OSError:
        meminfo = ""

    gpu_metrics = read_nvidia_metrics() + read_amd_sysfs_metrics()

    tools = {
        "GameMode": package_installed("gamemode"),
        "MangoHud": package_installed("mangohud")
        and executable_available("mangohud"),
        "Vulkan tools": executable_available("vulkaninfo"),
        "Vulkan driver package": package_installed("mesa-vulkan-drivers"),
        "vkBasalt": package_installed("vkbasalt"),
        "Controller test": executable_available("jstest"),
    }

    controllers = sorted(
        path.name for path in Path("/dev/input").glob("js*")
    ) if Path("/dev/input").exists() else []

    return {
        "cpu": read_cpu_model(),
        "memory": format_memory(meminfo),
        "gpus": gpu_devices,
        "renderer": renderer or "Not reported by the active display session",
        "vulkan_devices": vulkan_devices,
        "vulkan_status": "Detected" if vulkan_devices else "Not detected",
        "gpu_metrics": gpu_metrics,
        "gpu_metrics_summary": format_gpu_metrics(gpu_metrics),
        "tools": tools,
        "controllers": controllers,
    }
