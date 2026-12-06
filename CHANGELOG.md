# Changelog

## Unreleased — first ISO build pipeline

- Added explicit Debian Live runtime packages for the live boot and first-boot session.
- Added a dedicated hosted ISO build workflow with temporary disk reclamation and a hard free-space guard.
- Added QEMU BIOS and UEFI boot checks that wait for graphical-target/display-manager startup.
- Added serial boot diagnostics for the CI-built image and artifact upload for ISO, checksums and logs.


## Unreleased — NEXUS Gaming Hub

- Added the first native NEXUS Gaming Hub desktop application.
- Added read-only GPU, OpenGL, Vulkan, memory, gaming-tool and controller detection.
- Added Steam and Lutris quick launch when those programs are already installed.
- Added unit tests for hardware-output parsing, safe command execution and local report export.
- Added user-triggered JSON hardware report export with a documented privacy boundary.
- Added Python 3 and PyQt6 to the desktop package set.
- Added CI checks for application syntax and unit tests.
- The app does not install software, drivers or apply performance settings.

## Gaming-first direction

- Repositioned NEXUS OS as gaming-first while retaining a normal KDE desktop for everyday use.
- Added a dedicated gaming package list with GameMode, MangoHud, Vulkan tools, Mesa Vulkan drivers, vkBasalt and joystick diagnostics.
- Enabled Debian contrib and non-free as available APT components without selecting proprietary applications or drivers by default.
- Expanded CI and package validation to cover every live-build package list.
- Documented opt-in launcher, multiarch, NVIDIA-driver and Gamescope plans.
