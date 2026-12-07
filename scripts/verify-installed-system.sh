#!/bin/sh
# Read-only post-install checks for a NEXUS OS VM or physical test machine.
# Run from a logged-in KDE session. This script never changes system state.
set -u

passed=0
warnings=0
failed=0

pass() { printf '[PASS] %s\n' "$1"; passed=$((passed + 1)); }
warn() { printf '[WARN] %s\n' "$1"; warnings=$((warnings + 1)); }
fail() { printf '[FAIL] %s\n' "$1" >&2; failed=$((failed + 1)); }

require_command() {
  if command -v "$1" >/dev/null 2>&1; then
    pass "Command available: $1"
  else
    fail "Required command missing: $1"
  fi
}

require_package() {
  package=$1
  status=$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)
  if [ "$status" = "installed" ]; then
    pass "Package installed: $package"
  else
    fail "Required package not installed: $package"
  fi
}

optional_package() {
  package=$1
  status=$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)
  if [ "$status" = "installed" ]; then
    pass "Optional package installed: $package"
  else
    warn "Optional gaming package not installed: $package"
  fi
}

require_service() {
  unit=$1
  description=$2
  if systemctl is-active --quiet "$unit"; then
    pass "$description is active"
  else
    fail "$description is not active"
  fi
}

printf 'NEXUS OS / POST-INSTALL VERIFICATION\n'
printf 'Read-only checks; no package, driver, boot or partition changes will be made.\n\n'

require_command systemctl
require_command dpkg-query

if [ "$(systemctl get-default 2>/dev/null || true)" = "graphical.target" ]; then
  pass "Default systemd target is graphical.target"
else
  fail "Default systemd target is not graphical.target"
fi

require_service sddm.service "SDDM display manager"
require_service NetworkManager.service "NetworkManager"

if [ -r /etc/os-release ] &&
   grep -Fxq 'ID=nexus' /etc/os-release &&
   grep -Fxq 'ID_LIKE=debian' /etc/os-release; then
  pass "NEXUS OS release identity and Debian compatibility metadata are present"
else
  fail "NEXUS OS release identity is missing or invalid"
fi

for package in kde-plasma-desktop sddm network-manager pipewire wireplumber python3-psutil; do
  require_package "$package"
done

for command_name in nexus-welcome nexus-gaming-hub nexus-game nexus-system-monitor; do
  require_command "$command_name"
done

for package in gamemode mangohud mesa-vulkan-drivers vulkan-tools joystick; do
  optional_package "$package"
done

if [ -n "${XDG_SESSION_TYPE:-}" ] && [ -n "${XDG_CURRENT_DESKTOP:-}" ]; then
  pass "Desktop session detected: ${XDG_CURRENT_DESKTOP} / ${XDG_SESSION_TYPE}"
else
  warn "No graphical session variables detected; run this from the KDE desktop."
fi

if systemctl --user is-active --quiet pipewire.service 2>/dev/null; then
  pass "User PipeWire service is active"
else
  warn "User PipeWire service is not active in this session"
fi

if systemctl --user is-active --quiet wireplumber.service 2>/dev/null; then
  pass "User WirePlumber service is active"
else
  warn "User WirePlumber service is not active in this session"
fi

if command -v vulkaninfo >/dev/null 2>&1; then
  if vulkaninfo --summary >/dev/null 2>&1; then
    pass "Vulkan loader can enumerate at least one device"
  else
    warn "Vulkan device enumeration failed; inspect GPU driver and VM graphics configuration"
  fi
else
  warn "vulkaninfo is not installed; GPU API validation was skipped"
fi

printf '\nResults: %s passed, %s warnings, %s failed.\n' "$passed" "$warnings" "$failed"
if [ "$failed" -ne 0 ]; then
  exit 1
fi
printf 'Core desktop checks passed. Warnings require review before a hardware compatibility claim.\n'
