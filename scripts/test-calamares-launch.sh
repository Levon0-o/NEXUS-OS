#!/bin/sh
# Launch the NEXUS Calamares UI in a disposable virtual display.
# This intentionally does not advance through the installer or run install jobs.
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
config_dir="$repo_root/config/includes.chroot/etc/calamares"

fail() {
  printf 'CALAMARES SMOKE TEST FAILED: %s\n' "$*" >&2
  exit 1
}

[ -f "$config_dir/settings.conf" ] || fail "NEXUS Calamares settings.conf is missing."
branding_dir="$config_dir/branding/nexus"
[ -s "$branding_dir/nexus-mark.svg" ] || fail "NEXUS Calamares product logo is missing."
[ -s "$branding_dir/nexus-default.webp" ] || fail "NEXUS Calamares welcome image is missing."
grep -Fq 'images:' "$branding_dir/branding.desc" || fail "The NEXUS branding descriptor has no images map."
wallpaper_source="$repo_root/config/includes.chroot/usr/share/backgrounds/nexus/nexus-default.webp"
wallpaper_target="/usr/share/backgrounds/nexus/nexus-default.webp"
[ -s "$wallpaper_source" ] || fail "The packaged NEXUS installer slideshow image is missing."
install -D -m 0644 "$wallpaper_source" "$wallpaper_target"
for command_name in calamares xvfb-run dbus-run-session timeout; do
  command -v "$command_name" >/dev/null 2>&1 || fail "Missing smoke-test command: $command_name"
done

for package in calamares calamares-settings-debian; do
  package_status=$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)
  [ "$package_status" = "installed" ] || fail "Required Debian package is not installed: $package"
done

log_file=$(mktemp)
cleanup() {
  rm -f "$log_file"
}
trap cleanup EXIT HUP INT TERM

status=0
cp -a "$config_dir/." /etc/calamares/

xvfb-run -a dbus-run-session -- \
  timeout --signal=TERM --kill-after=3s 18s \
  calamares -D 8 >"$log_file" 2>&1 || status=$?

# A timeout is expected: the GUI should remain open and idle, not exit or
# perform an installation. Any earlier exit means the UI failed to launch.
if [ "$status" -ne 124 ]; then
  cat "$log_file" >&2
  fail "Calamares did not remain open for the smoke-test window (exit status $status)."
fi

if grep -Eiq \
  'ERROR: FATAL|could not find module|cannot load module|failed to load module|unknown module|module[[:space:]]+["'\\''"]?[^[:space:]"'\\''"]+["'\\''"]?[[:space:]]+(is[[:space:]]+)?not found' \
  "$log_file"; then
  cat "$log_file" >&2
  fail "Calamares reported a missing or unloadable configured module."
fi

printf 'Calamares UI startup passed: NEXUS configuration loaded and remained open for 18 seconds. No install action was performed.\n'
