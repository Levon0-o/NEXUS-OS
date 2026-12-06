#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
fail() { printf 'VALIDATION FAILED: %s\n' "$*" >&2; exit 1; }

for path in auto/config config/package-lists/nexus.list.chroot config/package-lists/nexus-gaming.list.chroot build/check-environment.sh build/configure.sh build/build.sh scripts/validate-packages.sh; do
  [ -f "$path" ] || fail "Missing required file: $path"
done
for path in docs/ARCHITECTURE.md docs/BUILDING.md docs/DESIGN.md docs/SECURITY.md docs/ROADMAP.md docs/GAMING.md docs/WELCOME.md docs/INSTALLER.md docs/UPDATES.md docs/HARDWARE-VALIDATION.md; do
  [ -f "$path" ] || fail "Missing project document: $path"
done
for path in config/includes.chroot/usr/bin/nexus-gaming-hub config/includes.chroot/usr/share/nexus-gaming-hub/app.py config/includes.chroot/usr/share/nexus-gaming-hub/probe.py config/includes.chroot/usr/share/nexus-gaming-hub/performance.py config/includes.chroot/usr/share/applications/nexus-gaming-hub.desktop config/includes.chroot/usr/share/icons/hicolor/scalable/apps/nexus-gaming-hub.svg tests/test_probe.py tests/test_app.py tests/test_performance.py; do
  [ -f "$path" ] || fail "Missing Gaming Hub source: $path"
done
for path in config/includes.chroot/usr/bin/nexus-welcome config/includes.chroot/usr/bin/nexus-game config/includes.chroot/usr/share/nexus-welcome/app.py config/includes.chroot/usr/share/applications/nexus-welcome.desktop config/includes.chroot/etc/xdg/autostart/nexus-welcome.desktop tests/test_welcome.py; do
  [ -f "$path" ] || fail "Missing NEXUS Welcome source: $path"
done

for path in config/includes.chroot/usr/share/applications/calamares-install-debian.desktop config/includes.chroot/etc/xdg/autostart/calamares-desktop-icon.desktop config/includes.chroot/etc/calamares/settings.conf config/includes.chroot/etc/calamares/modules/partition.conf config/includes.chroot/etc/calamares/modules/welcome.conf config/includes.chroot/etc/calamares/branding/nexus/branding.desc tests/test_installer_config.py; do
  [ -f "$path" ] || fail "Missing Calamares installer source: $path"
done

for path in auto/config build/check-environment.sh build/configure.sh build/build.sh scripts/validate-packages.sh scripts/test-iso-boot.sh config/includes.chroot/usr/bin/nexus-welcome scripts/verify-installed-system.sh; do
  sh -n "$path" || fail "Shell syntax error in $path"
done

grep -q -- '--distribution trixie' auto/config || fail "Expected Debian Trixie target."
grep -q -- '--architectures amd64' auto/config || fail "Expected amd64 target."
grep -q -- '--checksums sha256' auto/config || fail "Expected SHA-256 image checksums."
grep -q -- '--bootappend-live' auto/config || fail "Expected explicit live boot arguments."
desktop_target="config/includes.chroot/etc/systemd/system/default.target"
[ -L "$desktop_target" ] || fail "The live system must default to the graphical target."
[ "$(readlink "$desktop_target")" = "/lib/systemd/system/graphical.target" ] || fail "The default systemd target must point to graphical.target."
display_manager="config/includes.chroot/etc/systemd/system/graphical.target.wants/sddm.service"
[ -L "$display_manager" ] || fail "SDDM must be enabled for the graphical desktop."
[ "$(readlink "$display_manager")" = "/lib/systemd/system/sddm.service" ] || fail "The graphical target must start SDDM."
for package in live-boot live-config live-config-systemd live-tools user-setup plasma-discover kde-config-updates calamares calamares-settings-debian power-profiles-daemon; do
  grep -q "^$package$" config/package-lists/nexus.list.chroot || fail "Missing required desktop/live package: $package"
done
grep -q -- '--archive-areas "main contrib non-free non-free-firmware"' auto/config || fail "Expected documented Debian archive components."
grep -q '^Name=Install NEXUS OS

package_files=$(find config/package-lists -type f -name '*.list.chroot' -print | sort)
[ -n "$package_files" ] || fail "No live-build package lists found."

duplicates=$(
  for file in $package_files; do
    sed 's/#.*//' "$file"
  done | awk 'NF {print $1}' | sort | uniq -d
)
[ -z "$duplicates" ] || fail "Duplicate package entries across package lists: $duplicates"

invalid=$(
  for file in $package_files; do
    sed 's/#.*//' "$file"
  done | awk 'NF && $1 !~ /^[a-z0-9][a-z0-9+.-]*$/ {print $1}'
)
[ -z "$invalid" ] || fail "Invalid package entry: $invalid"

dangerous_commands=$(find build scripts auto config -type f -exec grep -niE '(^|[;&[:space:]])(mkfs([.][[:alnum:]]+)?|parted|fdisk|sfdisk|wipefs|dd)([[:space:]]|$)' {} + || true)
[ -z "$dangerous_commands" ] || fail "Potentially destructive disk operation detected in build sources: $dangerous_commands"

printf 'Static checks passed. Package availability, ISO build and boot remain separate verification steps.\n'
 config/includes.chroot/usr/share/applications/calamares-install-debian.desktop || fail "Expected a NEXUS-branded package-owned installer entry."
grep -q '^Exec=pkexec calamares

package_files=$(find config/package-lists -type f -name '*.list.chroot' -print | sort)
[ -n "$package_files" ] || fail "No live-build package lists found."

duplicates=$(
  for file in $package_files; do
    sed 's/#.*//' "$file"
  done | awk 'NF {print $1}' | sort | uniq -d
)
[ -z "$duplicates" ] || fail "Duplicate package entries across package lists: $duplicates"

invalid=$(
  for file in $package_files; do
    sed 's/#.*//' "$file"
  done | awk 'NF && $1 !~ /^[a-z0-9][a-z0-9+.-]*$/ {print $1}'
)
[ -z "$invalid" ] || fail "Invalid package entry: $invalid"

dangerous_commands=$(find build scripts auto config -type f -exec grep -niE '(^|[;&[:space:]])(mkfs([.][[:alnum:]]+)?|parted|fdisk|sfdisk|wipefs|dd)([[:space:]]|$)' {} + || true)
[ -z "$dangerous_commands" ] || fail "Potentially destructive disk operation detected in build sources: $dangerous_commands"

printf 'Static checks passed. Package availability, ISO build and boot remain separate verification steps.\n'
 config/includes.chroot/usr/share/applications/calamares-install-debian.desktop || fail "Expected pkexec to launch Calamares."

package_files=$(find config/package-lists -type f -name '*.list.chroot' -print | sort)
[ -n "$package_files" ] || fail "No live-build package lists found."

duplicates=$(
  for file in $package_files; do
    sed 's/#.*//' "$file"
  done | awk 'NF {print $1}' | sort | uniq -d
)
[ -z "$duplicates" ] || fail "Duplicate package entries across package lists: $duplicates"

invalid=$(
  for file in $package_files; do
    sed 's/#.*//' "$file"
  done | awk 'NF && $1 !~ /^[a-z0-9][a-z0-9+.-]*$/ {print $1}'
)
[ -z "$invalid" ] || fail "Invalid package entry: $invalid"

dangerous_commands=$(find build scripts auto config -type f -exec grep -niE '(^|[;&[:space:]])(mkfs([.][[:alnum:]]+)?|parted|fdisk|sfdisk|wipefs|dd)([[:space:]]|$)' {} + || true)
[ -z "$dangerous_commands" ] || fail "Potentially destructive disk operation detected in build sources: $dangerous_commands"

printf 'Static checks passed. Package availability, ISO build and boot remain separate verification steps.\n'
