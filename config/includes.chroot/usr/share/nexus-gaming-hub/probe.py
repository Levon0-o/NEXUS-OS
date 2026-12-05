"""Read-only hardware and gaming capability probes for NEXUS OS."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Iterable


def run_command(
    command: list[str], timeout: float = 6.0
) -> tuple[int, str]:
    """Run a fixed argv without a shell and return (status, stdout)."""
    try:
        completed = subprocess.run(
            command,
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

    tools = {
        "GameMode": package_installed("gamemode")
        and executable_available("gamemoded"),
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
        "tools": tools,
        "controllers": controllers,
    }
