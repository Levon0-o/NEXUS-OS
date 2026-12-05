# Architecture

## Current build model

NEXUS OS currently targets a Debian 13 (Trixie) amd64 live image built with Debian live-build. The repository is the source of truth; generated live-build state and image outputs are excluded from version control.

## Intended runtime

- systemd for service management
- KDE Plasma desktop with Wayland as the preferred session
- SDDM display manager
- NetworkManager for connectivity
- PipeWire and WirePlumber for audio
- APT for Debian packages

## Boundaries

The build system creates an image; it must never install NEXUS OS onto the machine performing the build. Installation and disk layout are separate concerns and must be handled by a tested installer workflow.

Calamares is a future integration target. Its configuration and module sequence must not be presented as production-ready until tested against the exact Debian package versions and in a virtual machine.
