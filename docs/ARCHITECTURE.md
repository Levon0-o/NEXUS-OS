# Architecture

## Current build model

NEXUS OS targets a Debian 13 (Trixie) amd64 live image built with Debian live-build. The repository is the source of truth; generated build state and image outputs are excluded from version control.

## Intended runtime

- systemd for service management
- KDE Plasma desktop with Wayland-capable session
- SDDM display manager
- NetworkManager for connectivity
- PipeWire and WirePlumber for audio
- Discover for user-reviewed software and update operations
- Power Profiles Daemon for user-selected and process-scoped performance power profiles
- APT for Debian packages

## NEXUS desktop applications

- NEXUS Welcome provides first-run navigation and stores only a per-user completion marker.
- NEXUS Gaming Hub provides local hardware diagnostics and a user-controlled Performance page.
- NEXUS System Monitor provides read-only CPU, memory, process, network, storage and CPU/system thermal telemetry. GPU diagnostics remain in Gaming Hub.
- NEXUS Performance Engine wraps a selected game with supported integrations and uses process-scoped power-profile holds.
- The nexus-game CLI supports Steam launch options without invoking a shell.

## Distribution identity

NEXUS publishes `ID=nexus` and `ID_LIKE=debian` through the system vendor's
`/usr/lib/os-release`. A local dpkg diversion keeps Debian's packaged release
metadata at `/usr/lib/os-release.debian`, so future `base-files` upgrades
continue to update the preserved upstream copy without replacing NEXUS identity.
The conventional relative `/etc/os-release` symlink remains unchanged in the installed
system. If Debian live-build supplies a regular `/etc/os-release` file in the
build chroot, the hook preserves it byte-for-byte at `/etc/os-release.debian`
before restoring the relative symlink; it does not require the two upstream
release files to be identical.

## Package boundaries

The default desktop list owns common desktop, network, audio, firmware, first-run and power-profile packages. The gaming list owns GameMode, MangoHud, Vulkan runtime diagnostics and controller utilities. GPU vendor drivers and game launchers are separate installation choices.

## Performance safety boundary

- No global CPU/GPU overclocking, fan-curve or kernel-parameter changes.
- No service disabling or background-process termination.
- GameMode is the primary game-session manager. Power Profiles Daemon is used as a fallback only when GameMode is disabled, preventing overlapping system-profile managers.
- Hybrid GPU variables are only exposed when the matching hardware and driver are detected.
- Optional wrappers are checked before use and commands use argv arrays with shell=False.

## Installation boundary

The build system creates an image; it must never install NEXUS OS onto the machine performing the build. Installation and disk layout are separate concerns and must be handled by a tested installer workflow.

Calamares is integrated using Debian's maintained `calamares` and `calamares-settings-debian` packages. NEXUS supplies its product branding, install sequence, explicit install confirmation and no-preselected partition action. CI parses the settings and verifies that every configured module has an installed `module.desc`. This is a package/configuration preflight only; the installer is not production-ready until BIOS and UEFI installations to disposable virtual disks and first boots have been tested.