# NEXUS OS

NEXUS OS is an experimental, **gaming-first desktop Linux distribution** based on Debian 13 (Trixie). It targets PC gamers while remaining a complete desktop for browsing, school, development and everyday work.

## Current status

- [x] Debian live-build foundation and KDE Plasma desktop
- [x] Gaming foundation: GameMode, MangoHud, Vulkan utilities, Mesa Vulkan drivers and joystick tools
- [x] NEXUS Gaming Hub hardware, graphics and gaming diagnostics
- [x] NEXUS Welcome first-run guide with per-user completion state
- [x] NEXUS System Monitor for read-only system-wide telemetry
- [x] NEXUS Performance Engine with per-game GameMode, process-scoped performance profiles and optional overlays
- [x] Hardware-gated hybrid GPU launch options and Steam-compatible nexus-game wrapper
- [x] Debian Trixie CI for source, application and performance-engine tests
- [x] Calamares + Debian live-install module baseline with NEXUS branding
- [x] CI validation that all configured Calamares modules are present in Debian packages
- [x] Confirmation-first installer defaults; no partition action preselected
- [x] KDE Discover / PackageKit update foundation; no unattended updates enabled
- [x] Read-only post-install and hardware verification script
- [ ] Successful ISO build and BIOS/UEFI boot tests
- [ ] End-to-end Calamares installation tests in disposable BIOS/UEFI VMs
- [ ] GPU-specific driver validation on real AMD, Intel and NVIDIA hardware
- [ ] Performance benchmarks on representative hardware

**The OS is experimental. Do not install it on a production machine until the installer and hardware support have been validated.**

## Product direction

NEXUS OS is gaming-first, not gaming-only. A normal KDE desktop remains primary. NEXUS Performance Engine applies supported optimisations only to games launched through its wrapper. Steam, Proton, third-party launchers and proprietary GPU drivers remain explicit setup choices. No FPS gains or universal compatibility are promised.

See docs/GAMING.md, docs/WELCOME.md, docs/INSTALLER.md, docs/UPDATES.md, docs/HARDWARE-VALIDATION.md and docs/ARCHITECTURE.md.

## First ISO build

The dedicated ISO build workflow uses a disposable GitHub runner, builds inside Debian Trixie and tests BIOS and UEFI boot in QEMU. Boot diagnostics (serial output, QEMU guest errors, bootloader configuration and VGA screenshots on failure) are uploaded separately from the multi-gigabyte ISO. Only a successful build and both SDDM startup tests count as the first-bootable-ISO milestone.

## Validate

~~~sh
bash scripts/validate-config.sh
python3 -m unittest discover -s tests -v
~~~

CI also resolves the Debian package set and validates live-build configuration. These checks do not prove that the image boots.

## Build

Use a disposable Debian 13 amd64 build machine or VM with sufficient free disk space. The build script requires root because live-build does; it does not repartition disks or install packages on the host.

~~~sh
sudo bash build/check-environment.sh --require-root
sudo bash build/build.sh
~~~

Read docs/BUILDING.md before building. Never run an experimental OS installer against a machine containing data you need.