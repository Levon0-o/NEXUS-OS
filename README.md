# NEXUS OS

NEXUS OS is an experimental, **gaming-first desktop Linux distribution** based on Debian 13 (Trixie). It is designed for PC gamers first, while remaining a complete desktop for browsing, school, development and everyday work. It is not a console-only system and it is not a finished operating system.

## Current status

- [x] Debian live-build foundation and project documentation
- [x] KDE Plasma desktop, networking, audio and firmware package selection
- [x] Gaming foundation: GameMode, MangoHud, Vulkan utilities, Mesa Vulkan drivers and joystick tools
- [x] NEXUS Gaming Hub initial implementation for read-only hardware and tool detection
- [x] Vendor-aware GPU temperature and utilisation detection with no invented readings
- [x] Explicit local JSON hardware report export with privacy-limited fields
- [x] Headless Qt smoke test for startup and page navigation
- [x] NEXUS Welcome first-run guide with per-user completion state and explicit desktop actions
- [x] Debian Trixie CI for package resolution, static checks and application unit tests
- [ ] Successful ISO build
- [ ] Boot test in a virtual machine
- [ ] Installer integration and installation test
- [ ] GPU-specific driver validation on real AMD, Intel and NVIDIA hardware
- [ ] Steam/Proton and other launcher setup workflow

**No ISO has been built and boot-tested successfully from this repository yet.** Do not install this project on a production machine.

## Product direction

NEXUS OS is **gaming-first, not gaming-only**:

- A normal KDE desktop remains the primary session.
- Gaming diagnostics and performance tools are included from the first boot.
- NEXUS Gaming Hub reports local hardware and installed tools without changing system settings.
- NEXUS Welcome gives first-time users direct access to networking, Discover, KDE preferences and Gaming Hub.
- Steam, Proton, third-party launchers and proprietary GPU drivers will be explicit setup choices, not silently installed defaults.
- A controller-first / TV interface is a later optional mode, not the default desktop.
- No FPS gains or universal game compatibility are promised.

See [Gaming direction](docs/GAMING.md) and [Welcome behavior](docs/WELCOME.md) for the application boundaries and limitations.

## First ISO build

The dedicated [ISO build workflow](.github/workflows/build-iso.yml) runs only when build inputs change or when started manually. It frees space on its disposable GitHub runner, builds inside a privileged Debian Trixie container, then boots the resulting image through BIOS and UEFI QEMU paths. The ISO and logs are uploaded as a seven-day workflow artifact.

The workflow stops before building if it cannot recover at least 30 GB of runner disk space. A successful package-validation run is not an ISO build; only a successful build and both QEMU boot checks count as this milestone.

## Validate the source tree

Run from the repository root:

\`\`\`sh
bash scripts/validate-config.sh
python3 -m unittest discover -s tests -v
\`\`\`

The GitHub Actions workflow additionally resolves the full package set against Debian Trixie, validates live-build's configuration options and runs hardware-probe and desktop-app unit tests. These checks do **not** prove that the image boots.

## Build

Use a disposable Debian 13 amd64 build machine or VM with sufficient free disk space. The build script requires root because live-build does; it does not repartition disks or install packages on the host.

\`\`\`sh
sudo bash build/check-environment.sh --require-root
sudo bash build/build.sh
\`\`\`

Read [docs/BUILDING.md](docs/BUILDING.md) before building. Never run an experimental OS installer against a machine containing data you need.
