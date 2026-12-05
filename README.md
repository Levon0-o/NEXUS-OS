# NEXUS OS

NEXUS OS is an experimental, **gaming-first desktop Linux distribution** based on Debian 13 (Trixie). It is designed for PC gamers first, while remaining a complete desktop for browsing, school, development and everyday work. It is not a console-only system and it is not a finished operating system.

## Current status

- [x] Debian live-build foundation and project documentation
- [x] KDE Plasma desktop, networking, audio and firmware package selection
- [x] Gaming foundation: GameMode, MangoHud, Vulkan utilities, Mesa Vulkan drivers and joystick tools
- [x] Static validation and Debian Trixie package-resolution CI
- [ ] Successful ISO build
- [ ] Boot test in a virtual machine
- [ ] Installer integration and installation test
- [ ] GPU-specific driver validation on real AMD, Intel and NVIDIA hardware
- [ ] Steam/Proton and other launcher setup workflow

**No ISO has been built or boot-tested from this repository yet.** Do not install this project on a production machine.

## Product direction

NEXUS OS is **gaming-first, not gaming-only**:

- A normal KDE desktop remains the primary session.
- Gaming diagnostics and performance tools are included from the first boot.
- Steam, Proton, third-party launchers and proprietary GPU drivers will be explicit setup choices, not silently installed defaults.
- A controller-first / TV interface is a later optional mode, not the default desktop.
- No FPS gains or universal game compatibility are promised.

See [Gaming direction](docs/GAMING.md) for the technical scope and limitations.

## Design targets

| Area | Target |
| --- | --- |
| Base | Debian 13 (Trixie) |
| Architecture | amd64 |
| Desktop | KDE Plasma, Wayland-capable session |
| Display manager | SDDM |
| Init / services | systemd |
| Networking | NetworkManager |
| Audio | PipeWire |
| Installer | Calamares is a future target; not integrated yet |
| Package management | APT; optional Flatpak integration later |
| Boot | GRUB EFI + BIOS configuration; not yet tested |

The APT sources include Debian `main`, `contrib`, `non-free` and `non-free-firmware`. Enabling a repository component does not install every package in it. The default image package lists remain explicit and reviewable.

## Repository layout

- `auto/config` — live-build configuration source
- `config/package-lists/` — desktop and gaming packages included in the live image
- `build/` — guarded configuration and build entry points
- `scripts/` — static and package-resolution checks
- `docs/` — architecture, gaming, design, security and build notes
- `.github/workflows/` — automated source validation

## Validate the source tree

Run from the repository root:

```sh
bash scripts/validate-config.sh
```

The GitHub Actions workflow additionally resolves the full package set against Debian Trixie and validates live-build's configuration options. These checks do **not** prove that the image boots.

## Build

Use a disposable Debian 13 amd64 build machine or VM with sufficient free disk space. The build script requires root because live-build does; it does not repartition disks or install packages on the host.

```sh
sudo bash build/check-environment.sh --require-root
sudo bash build/build.sh
```

Read [docs/BUILDING.md](docs/BUILDING.md) before building. Never run an experimental OS installer against a machine containing data you need.

## Project documents

- [Architecture](docs/ARCHITECTURE.md)
- [Gaming direction](docs/GAMING.md)
- [Build guide](docs/BUILDING.md)
- [Design principles](docs/DESIGN.md)
- [Security model](docs/SECURITY.md)
- [Roadmap](docs/ROADMAP.md)

## License

Original project files are licensed under GNU GPL-3.0-or-later. Debian packages and third-party components retain their own licenses. See [LICENSE](LICENSE).
