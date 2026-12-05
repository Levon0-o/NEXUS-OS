# Changelog

## Unreleased — gaming-first direction

- Repositioned NEXUS OS as gaming-first while retaining a normal KDE desktop for everyday use.
- Added a dedicated gaming package list with GameMode, MangoHud, Vulkan tools, Mesa Vulkan drivers, vkBasalt and joystick diagnostics.
- Enabled Debian contrib and non-free as available APT components without selecting proprietary applications or drivers by default.
- Expanded CI and package validation to cover every live-build package list.
- Documented opt-in launcher, multiarch, NVIDIA-driver and Gamescope plans.

## Foundation validation

- Added Debian 13 CI for shell syntax, live-build option validation and APT dependency simulation.
- Corrected the obsolete PolicyKit package entry and removed a redundant firmware metapackage.
- Expanded the initial firmware set for common Realtek, Intel, Broadcom, Atheros and graphics devices.
- Added deterministic regeneration of live-build's generated configuration files.
- Added SHA-256 checksums for produced ISO artifacts.
- Kept ISO build, VM boot, installation and physical hardware support explicitly unverified.
