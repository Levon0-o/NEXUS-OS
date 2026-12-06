# Architecture

## Current build model

NEXUS OS targets a Debian 13 (Trixie) amd64 live image built with Debian live-build. The repository is the source of truth; generated live-build state and image outputs are excluded from version control.

## Intended runtime

- systemd for service management
- KDE Plasma desktop with Wayland-capable session
- SDDM display manager
- NetworkManager for connectivity
- PipeWire and WirePlumber for audio
- Discover for user-reviewed software and update operations
- APT for Debian packages
- An explicit desktop gaming foundation package list

## Package boundaries

The default desktop list owns common desktop, network, audio, firmware, first-run and desktop software-center packages. The gaming list owns game-related runtime utilities and graphics diagnostics. GPU vendor drivers and game launchers are separate installation choices; do not duplicate them across package lists.

## NEXUS desktop applications

- NEXUS Welcome provides first-run navigation and stores only a per-user completion marker.
- NEXUS Gaming Hub provides local read-only gaming and hardware diagnostics.
- The Welcome application launches standard desktop applications from a fixed allowlist; it does not install software or apply system changes.

## Boundaries

The build system creates an image; it must never install NEXUS OS onto the machine performing the build. Installation and disk layout are separate concerns and must be handled by a tested installer workflow.

Calamares is a future integration target. Its configuration and module sequence must not be presented as production-ready until tested against the exact Debian package versions and in a virtual machine.
