#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"

fail() {
  printf 'VALIDATION FAILED: %s\n' "$*" >&2
  exit 1
}

required_files="
auto/config
config/package-lists/nexus.list.chroot
config/package-lists/nexus-gaming.list.chroot
build/check-environment.sh
build/configure.sh
build/build.sh
scripts/validate-packages.sh
scripts/test-calamares-launch.sh
scripts/test-iso-boot.sh
scripts/verify-iso-contents.sh
config/hooks/live/9998-nexus-os-release.hook.chroot
config/hooks/live/9999-nexus-grub-timeout.hook.binary
tests/test_bootloader.py
tests/test_iso_contents.py
scripts/verify-installed-system.sh
docs/ARCHITECTURE.md
docs/BUILDING.md
docs/DESIGN.md
docs/SECURITY.md
docs/ROADMAP.md
docs/GAMING.md
docs/WELCOME.md
docs/INSTALLER.md
docs/UPDATES.md
docs/HARDWARE-VALIDATION.md
config/includes.chroot/usr/bin/nexus-gaming-hub
config/includes.chroot/usr/share/nexus-gaming-hub/app.py
config/includes.chroot/usr/share/nexus-gaming-hub/probe.py
config/includes.chroot/usr/share/nexus-gaming-hub/performance.py
config/includes.chroot/usr/share/applications/nexus-gaming-hub.desktop
config/includes.chroot/usr/share/icons/hicolor/scalable/apps/nexus-gaming-hub.svg
tests/test_probe.py
tests/test_app.py
tests/test_performance.py
config/includes.chroot/usr/bin/nexus-welcome
config/includes.chroot/usr/bin/nexus-game
config/includes.chroot/usr/share/nexus-welcome/app.py
config/includes.chroot/usr/share/applications/nexus-welcome.desktop
config/includes.chroot/etc/xdg/autostart/nexus-welcome.desktop
tests/test_welcome.py
config/includes.chroot/usr/share/applications/calamares-install-debian.desktop
config/includes.chroot/etc/xdg/autostart/calamares-desktop-icon.desktop
config/includes.chroot/etc/calamares/settings.conf
config/includes.chroot/etc/calamares/modules/partition.conf
config/includes.chroot/etc/calamares/modules/welcome.conf
config/includes.chroot/etc/calamares/branding/nexus/branding.desc
tests/test_installer_config.py
config/includes.chroot/usr/bin/nexus-set-default-wallpaper
config/includes.chroot/usr/bin/nexus-system-monitor
config/includes.chroot/usr/share/nexus-system-monitor/app.py
config/includes.chroot/usr/share/nexus-system-monitor/monitor.py
config/includes.chroot/usr/share/applications/nexus-system-monitor.desktop
config/includes.chroot/usr/share/icons/hicolor/scalable/apps/nexus-system-monitor.svg
tests/test_monitor.py
tests/test_release_identity.py
config/includes.chroot/usr/share/backgrounds/nexus/nexus-default.webp
config/includes.chroot/etc/xdg/autostart/nexus-default-wallpaper.desktop
tests/test_wallpaper.py
"

for path in $required_files; do
  [ -e "$path" ] || fail "Missing required file: $path"
done

for path in auto/config build/check-environment.sh build/configure.sh build/build.sh scripts/validate-packages.sh scripts/test-iso-boot.sh scripts/verify-iso-contents.sh scripts/test-calamares-launch.sh scripts/verify-installed-system.sh config/includes.chroot/usr/bin/nexus-welcome config/includes.chroot/usr/bin/nexus-set-default-wallpaper config/hooks/live/9998-nexus-os-release.hook.chroot config/hooks/live/9999-nexus-grub-timeout.hook.binary; do
  sh -n "$path" || fail "Shell syntax error in $path"
done

grep -q -- '--distribution trixie' auto/config || fail "Expected Debian Trixie target."
release_hook="config/hooks/live/9998-nexus-os-release.hook.chroot"
grep -q 'ID=nexus' "$release_hook" || fail "The NEXUS release hook must set ID=nexus."
grep -q 'ID_LIKE=debian' "$release_hook" || fail "The NEXUS release hook must preserve Debian compatibility metadata."
grep -q -- '--local --add --rename' "$release_hook" || fail "The release hook must use a local dpkg diversion to preserve Debian's original file."
grep -q 'os-release.debian' "$release_hook" || fail "The release hook must preserve the original Debian release file."
grep -q 'regular-file' "$release_hook" || fail "The release hook must safely handle a regular Debian /etc/os-release file."
grep -Fq 'mv -- "$etc_release_path" "$etc_backup_path"' "$release_hook" || fail "The release hook must preserve a regular /etc/os-release file before replacing it."
grep -q -- '--architectures amd64' auto/config || fail "Expected amd64 target."
grep -q -- '--checksums sha256' auto/config || fail "Expected SHA-256 image checksums."
grep -q -- '--bootappend-live' auto/config || fail "Expected explicit live boot arguments."
grep -Fq 'set timeout=5' config/hooks/live/9999-nexus-grub-timeout.hook.binary || fail "The binary hook must apply the automatic GRUB timeout."
grep -Fq 'set default=0' config/hooks/live/9999-nexus-grub-timeout.hook.binary || fail "The binary hook must default to the live entry."
grep -Fq -- '-extract /boot/grub/grub.cfg' scripts/test-iso-boot.sh || fail "The ISO test must inspect the GRUB configuration stored in the built image."
grep -q -- '--archive-areas "main contrib non-free non-free-firmware"' auto/config || fail "Expected documented Debian archive components."
desktop_target="config/includes.chroot/etc/systemd/system/default.target"
[ -L "$desktop_target" ] || fail "The live system must default to the graphical target."
[ "$(readlink "$desktop_target")" = "/lib/systemd/system/graphical.target" ] || fail "The default systemd target must point to graphical.target."

display_manager="config/includes.chroot/etc/systemd/system/graphical.target.wants/sddm.service"
[ -L "$display_manager" ] || fail "SDDM must be enabled for the graphical desktop."
[ "$(readlink "$display_manager")" = "/lib/systemd/system/sddm.service" ] || fail "The graphical target must start SDDM."

[ -L "$desktop_target" ] || fail "The live system must default to the graphical target."
[ "$(readlink "$desktop_target")" = "/lib/systemd/system/graphical.target" ] || fail "The default systemd target must point to graphical.target."

[ -L "$display_manager" ] || fail "SDDM must be enabled for the graphical desktop."
[ "$(readlink "$display_manager")" = "/lib/systemd/system/sddm.service" ] || fail "The graphical target must start SDDM."

for package in live-boot live-config live-config-systemd live-tools user-setup plasma-discover kde-config-updates calamares calamares-settings-debian power-profiles-daemon plasma-workspace qt6-image-formats-plugins python3-psutil; do
  grep -q "^$package$" config/package-lists/nexus.list.chroot || fail "Missing required desktop/live package: $package"
done

installer_desktop="config/includes.chroot/usr/share/applications/calamares-install-debian.desktop"
grep -q '^Name=Install NEXUS OS$' "$installer_desktop" || fail "Expected a NEXUS-branded package-owned installer entry."
grep -q '^Exec=pkexec calamares$' "$installer_desktop" || fail "Expected pkexec to launch Calamares."
[ ! -e config/includes.chroot/usr/bin/nexus-installer ] || fail "Do not ship an unowned installer wrapper that can become stale after installation."
[ ! -e config/includes.chroot/usr/share/applications/nexus-installer.desktop ] || fail "Use the package-owned installer desktop entry to avoid stale shortcuts."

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

# Do not follow systemd symlinks in config/includes.chroot when scanning.
dangerous_commands=$(find build scripts auto config -type f -exec grep -niE '(^|[;&[:space:]])(mkfs([.][[:alnum:]]+)?|parted|fdisk|sfdisk|wipefs|dd)([[:space:]]|$)' {} + || true)
[ -z "$dangerous_commands" ] || fail "Potentially destructive disk operation detected in build sources: $dangerous_commands"

wallpaper_script="config/includes.chroot/usr/bin/nexus-set-default-wallpaper"
wallpaper_entry="config/includes.chroot/etc/xdg/autostart/nexus-default-wallpaper.desktop"
wallpaper_image="config/includes.chroot/usr/share/backgrounds/nexus/nexus-default.webp"
[ -s "$wallpaper_image" ] || fail "The NEXUS default wallpaper must be present in the live filesystem."
grep -q 'plasma-apply-wallpaperimage --fill-mode preserveAspectCrop' "$wallpaper_script" || fail "The default wallpaper must preserve its aspect ratio."
grep -q default-wallpaper-applied "$wallpaper_script" || fail "The default wallpaper must be applied only once per user."
grep -Fq Exec=nexus-set-default-wallpaper "$wallpaper_entry" || fail "The default wallpaper autostart entry must invoke the NEXUS helper."
printf 'Static checks passed. Package availability, ISO build and boot remain separate verification steps.\n'
