"""Reversible per-game performance integration for NEXUS OS.

All game processes are launched with argv arrays and shell=False. The engine
never changes CPU governors, clocks, fan curves, kernel parameters or services.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Sequence

PROFILE_NAMES = ("performance", "balanced", "power-saver")
GPU_MODES = ("auto", "nvidia", "amd")
EXTRA_TOOL_PATHS: dict[str, tuple[str, ...]] = {
    "gamemoderun": ("/usr/games/gamemoderun",),
}


@dataclass(frozen=True)
class LaunchPlan:
    argv: tuple[str, ...]
    environment: Mapping[str, str]
    integrations: tuple[str, ...]


def run_command(
    argv: Sequence[str],
    timeout: float = 2.5,
    environment: Mapping[str, str] | None = None,
) -> tuple[int, str]:
    """Run a bounded read-only command without a shell."""
    try:
        completed = subprocess.run(
            list(argv),
            shell=False,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=dict(environment) if environment is not None else None,
        )
    except (FileNotFoundError, PermissionError, subprocess.TimeoutExpired, OSError):
        return 127, ""
    return completed.returncode, completed.stdout[:12000]


def find_tool(name: str, which: Callable[[str], str | None] = shutil.which) -> str | None:
    """Resolve a known executable, including Debian's optional /usr/games path."""
    found = which(name)
    if found:
        return found
    for candidate in EXTRA_TOOL_PATHS.get(name, ()):
        path = Path(candidate)
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    return None


def parse_available_profiles(output: str) -> set[str]:
    """Parse powerprofilesctl list output without assuming hardware support."""
    found: set[str] = set()
    for line in output.splitlines():
        match = re.match(
            r"^\s*[*\-]?\s*(performance|balanced|power-saver)\s*(?::|\s*$)",
            line,
            flags=re.IGNORECASE,
        )
        if match:
            found.add(match.group(1).lower())
    return found


def read_gpu_vendors(sysfs_root: str = "/sys/class/drm") -> set[str]:
    """Identify GPU vendors from read-only DRM sysfs metadata."""
    vendors: set[str] = set()
    root = Path(sysfs_root)
    if not root.exists():
        return vendors
    vendor_map = {"0x8086": "intel", "0x1002": "amd", "0x10de": "nvidia"}
    for vendor_path in root.glob("card[0-9]/device/vendor"):
        try:
            value = vendor_path.read_text(encoding="ascii", errors="ignore").strip().lower()
        except OSError:
            continue
        if value in vendor_map:
            vendors.add(vendor_map[value])
    return vendors


def detect_gpu_modes(
    sysfs_root: str = "/sys/class/drm",
    available_tools: Mapping[str, str | None] | None = None,
) -> list[str]:
    """Expose PRIME offload only where a hybrid Intel/vendor setup is detected."""
    tools = dict(available_tools) if available_tools is not None else {}
    vendors = read_gpu_vendors(sysfs_root)
    modes = ["auto"]
    if "nvidia" in vendors and len(vendors) > 1:
        nvidia_smi = tools.get("nvidia-smi")
        if available_tools is None:
            nvidia_smi = find_tool("nvidia-smi")
        if nvidia_smi:
            modes.append("nvidia")
    if "intel" in vendors and "amd" in vendors:
        modes.append("amd")
    return modes


def read_power_source(
    sysfs_root: str = "/sys/class/power_supply",
) -> tuple[bool, str]:
    """Allow automatic performance-profile holds on AC or non-battery systems only."""
    root = Path(sysfs_root)
    if not root.exists():
        return False, "Unknown power source"

    has_battery = False
    mains_online: list[bool] = []
    mains_types = {"mains", "usb", "usb_c"}

    for device in root.iterdir():
        try:
            supply_type = (device / "type").read_text(
                encoding="ascii", errors="ignore"
            ).strip().lower()
        except OSError:
            continue

        if supply_type == "battery":
            has_battery = True
        elif supply_type in mains_types:
            try:
                online = (device / "online").read_text(
                    encoding="ascii", errors="ignore"
                ).strip()
            except OSError:
                continue
            if online in {"0", "1"}:
                mains_online.append(online == "1")

    if not has_battery:
        return True, "No battery detected"
    if any(mains_online):
        return True, "AC power"
    if mains_online:
        return False, "Battery power"
    return False, "Power source unknown"


def get_performance_status(
    sysfs_root: str = "/sys/class/drm",
    tool_resolver: Callable[[str], str | None] = find_tool,
    power_supply_root: str = "/sys/class/power_supply",
) -> dict[str, object]:
    """Return real local capability status; this function never changes settings."""
    tools = {
        name: tool_resolver(name)
        for name in ("gamemoderun", "mangohud", "gamescope", "powerprofilesctl", "nvidia-smi")
    }
    profiles: set[str] = set()
    active_profile = "Unavailable"
    profile_tool = tools["powerprofilesctl"]
    if profile_tool:
        list_status, list_output = run_command([profile_tool, "list"])
        if list_status == 0:
            profiles = parse_available_profiles(list_output)
        get_status, current = run_command([profile_tool, "get"])
        if get_status == 0 and current.strip() in PROFILE_NAMES:
            active_profile = current.strip()
    vendors = read_gpu_vendors(sysfs_root)
    gpu_modes = detect_gpu_modes(sysfs_root, tools)
    power_source_allows_profile, power_source = read_power_source(power_supply_root)
    zram_devices = sorted(path.name for path in Path("/sys/block").glob("zram[0-9]*"))
    return {
        "gamemode_available": bool(tools["gamemoderun"]),
        "mangohud_available": bool(tools["mangohud"]),
        "gamescope_available": bool(tools["gamescope"]),
        "power_profile_supported": "performance" in profiles,
        "power_profile_available": "performance" in profiles and power_source_allows_profile,
        "power_source": power_source,
        "power_profiles": sorted(profiles),
        "active_power_profile": active_profile,
        "gpu_vendors": sorted(vendors),
        "gpu_modes": gpu_modes,
        "zram_devices": zram_devices,
        "zram_active": bool(zram_devices),
    }


def _normalise_command(command: Sequence[str]) -> list[str]:
    if not command:
        raise ValueError("Select a game executable first.")
    if any(not isinstance(part, str) or not part or "\x00" in part for part in command):
        raise ValueError("The game command contains an empty or invalid argument.")
    return list(command)


def build_launch_plan(
    command: Sequence[str],
    *,
    gpu_mode: str = "auto",
    use_gamemode: bool = True,
    use_mangohud: bool = False,
    use_gamescope: bool = False,
    use_performance_profile: bool = True,
    available_tools: Mapping[str, str | None] | None = None,
    available_profiles: set[str] | None = None,
    gpu_vendors: set[str] | None = None,
    environment: Mapping[str, str] | None = None,
    power_source_allows_performance: bool | None = None,
) -> LaunchPlan:
    """Build a safe game launch command, falling back only when integrations are absent."""
    argv = _normalise_command(command)
    if gpu_mode not in GPU_MODES:
        raise ValueError(f"Unsupported GPU mode: {gpu_mode}")
    tools = dict(available_tools) if available_tools is not None else {
        name: find_tool(name)
        for name in ("gamemoderun", "mangohud", "gamescope", "powerprofilesctl", "nvidia-smi")
    }
    profiles = set(available_profiles) if available_profiles is not None else set()
    if available_profiles is None and tools.get("powerprofilesctl"):
        profile_status, profile_output = run_command([str(tools["powerprofilesctl"]), "list"])
        if profile_status == 0:
            profiles = parse_available_profiles(profile_output)
    vendors = set(gpu_vendors) if gpu_vendors is not None else read_gpu_vendors()
    profile_allowed = power_source_allows_performance
    if profile_allowed is None:
        profile_allowed, _power_source = read_power_source()
    child_environment = dict(environment) if environment is not None else dict(os.environ)
    integrations: list[str] = []

    if gpu_mode == "nvidia":
        if not ("nvidia" in vendors and len(vendors) > 1 and tools.get("nvidia-smi")):
            raise ValueError("NVIDIA PRIME offload is unavailable on this system.")
        child_environment.update({
            "__NV_PRIME_RENDER_OFFLOAD": "1",
            "__GLX_VENDOR_LIBRARY_NAME": "nvidia",
            "__VK_LAYER_NV_optimus": "NVIDIA_only",
        })
        integrations.append("NVIDIA PRIME")
    elif gpu_mode == "amd":
        if not {"intel", "amd"} <= vendors:
            raise ValueError("AMD PRIME offload is unavailable on this system.")
        child_environment["DRI_PRIME"] = "1"
        integrations.append("AMD PRIME")

    if use_mangohud:
        mangohud = tools.get("mangohud")
        if not mangohud:
            raise ValueError("MangoHud is not installed.")
        argv = [mangohud, "--", *argv]
        integrations.append("MangoHud")
    if use_gamescope:
        gamescope = tools.get("gamescope")
        if not gamescope:
            raise ValueError("Gamescope is not installed.")
        argv = [gamescope, "-f", "--", *argv]
        integrations.append("Gamescope")
    if use_gamemode:
        gamemoderun = tools.get("gamemoderun")
        if not gamemoderun:
            raise ValueError("GameMode is not installed.")
        argv = [gamemoderun, *argv]
        integrations.append("GameMode")

    profile_tool = tools.get("powerprofilesctl")
    if use_performance_profile and not use_gamemode and profile_tool and "performance" in profiles and profile_allowed:
        argv = [
            profile_tool, "launch", "--profile", "performance",
            "--reason", "NEXUS game session", *argv,
        ]
        integrations.append("Performance power hold")
    if not integrations:
        integrations.append("Direct launch; no optimisation integrations available")
    return LaunchPlan(tuple(argv), child_environment, tuple(integrations))


def start_game(plan: LaunchPlan) -> subprocess.Popen[bytes]:
    """Start a game without a shell; wrappers release temporary holds on exit."""
    return subprocess.Popen(
        list(plan.argv),
        env=dict(plan.environment),
        shell=False,
        start_new_session=True,
    )


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point; supports the Steam 'nexus-game -- %command%' pattern."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if "--" not in arguments:
        print("Usage: nexus-game [options] -- GAME [ARG ...]", file=sys.stderr)
        return 2
    separator = arguments.index("--")
    options, command = arguments[:separator], arguments[separator + 1:]
    parser = argparse.ArgumentParser(
        prog="nexus-game",
        description="Launch a game with reversible NEXUS performance integrations.",
    )
    parser.add_argument("--gpu", choices=GPU_MODES, default="auto")
    parser.add_argument("--no-gamemode", action="store_true")
    parser.add_argument("--mangohud", action="store_true")
    parser.add_argument("--gamescope", action="store_true")
    parser.add_argument("--no-performance-profile", action="store_true")
    args = parser.parse_args(options)
    try:
        plan = build_launch_plan(
            command,
            gpu_mode=args.gpu,
            use_gamemode=not args.no_gamemode,
            use_mangohud=args.mangohud,
            use_gamescope=args.gamescope,
            use_performance_profile=not args.no_performance_profile,
        )
        process = start_game(plan)
    except (OSError, ValueError) as error:
        print(f"nexus-game: {error}", file=sys.stderr)
        return 1
    return process.wait()


if __name__ == "__main__":
    raise SystemExit(main())
