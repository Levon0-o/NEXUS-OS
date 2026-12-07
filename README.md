# NEXUS OS

NEXUS OS is an experimental, **gaming-first desktop Linux distribution** based on Debian 13 (Trixie). It targets PC gamers while remaining a complete desktop for browsing, school, development and everyday work.

## Current status

- [x] Debian live-build foundation and KDE Plasma desktop
- [x] NEXUS OS vendor identity with Debian compatibility metadata
- [x] Automated ISO SquashFS identity verification
- [x] Gaming foundation: GameMode, MangoHud, Vulkan utilities, Mesa Vulkan drivers and joystick tools
- [x] NEXUS Gaming Hub hardware, graphics and gaming diagnostics
- [x] NEXUS Welcome first-run guide with per-user completion state
- [x] NEXUS System Monitor for read-only system-wide telemetry
- [x] NEXUS Performance Engine with per-game GameMode, process-scoped performance profiles and optional overlays
- [x] Hardware-gated hybrid GPU launch options and Steam-compatible nexus-game wrapper
- [x] Debian Trixie CI for source, application and performance-engine tests
- [x] Calamares + Debian live-install module baseline with NEXUS branding
- [x] Calamares UI startup smoke test in Xvfb; branding and configured modules load
- [x] CI validation that all configured Calamares modules are present in Debian packages
- [x] Confirmation-first installer defaults; no partition action preselected
- [x] KDE Discover / PackageKit update foundation; no unattended updates enabled
- [x] Read-only post-install and hardware verification script
- [x] First ISO candidate built and BIOS/UEFI QEMU boots both reached SDDM
- [ ] End-to-end Calamares installation tests in disposable BIOS/UEFI VMs
- [ ] GPU-specific driver validation on real AMD, Intel and NVIDIA hardware
- [ ] Performance benchmarks on representative hardware

**The OS is experimental. Do not install it on a production machine until the installer and hardware support have been validated.**

## Product direction

NEXUS OS is gaming-first, not gaming-only. A normal KDE desktop remains primary. NEXUS Performance Engine applies supported optimisations only to games launched through its wrapper. Steam, Proton, third-party launchers and proprietary GPU drivers remain explicit setup choices. No FPS gains or universal compatibility are promised.

See docs/GAMING.md, docs/WELCOME.md, docs/INSTALLER.md, docs/UPDATES.md, docs/HARDWARE-VALIDATION.md and docs/ARCHITECTURE.md.

## First ISO build

The first ISO candidate (`20f2fd4`) has passed the BIOS and UEFI QEMU boot checks: SDDM started after approximately 104 seconds in BIOS and 98 seconds in UEFI.

A later candidate (`b0bda9b`) with the corrected Calamares branding and partition defaults also passed both firmware boot checks: approximately 70 seconds in BIOS and 62 seconds in UEFI ([Actions run 47805229018](https://github.com/Levon0-o/NEXUS-OS/actions/runs/47805229018)). The build, ISO checksum and serial boot logs are available in [GitHub Actions run 47790736311](https://github.com/Levon0-o/NEXUS-OS/actions/runs/47790736311). This proves the live image reaches the display manager in QEMU; it does not prove installation, physical-hardware support or daily-driver readiness.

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