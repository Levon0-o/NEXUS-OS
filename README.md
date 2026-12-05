# NEXUS OS

NEXUS OS is an experimental, community-built desktop Linux distribution based on Debian 13 (Trixie). This repository is in its **foundation stage**: it contains an initial live-build configuration, guarded build scripts, documentation and automated source validation. It is not a finished operating system.

## Current status

- [x] Repository structure and project documentation
- [x] Initial Debian live-build configuration
- [x] Initial desktop and firmware package selection
- [x] Static configuration validator
- [x] CI checks for live-build configuration and APT package resolution
- [ ] Successful ISO build
- [ ] Boot test in a virtual machine
- [ ] Installer integration and installation test
- [ ] Hardware testing on Intel, AMD and NVIDIA systems

**No ISO has been built or boot-tested from this repository yet.** Do not install this project on a production machine.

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
| Package management | APT; Flatpak is optional |
| Boot | GRUB EFI + BIOS configuration; not yet tested |

The default package set uses Debian archive packages, including the `non-free-firmware` archive for device firmware. Proprietary gaming clients and vendor drivers are not silently bundled. Hardware support and gaming compatibility will vary by device.

## Repository layout

- `auto/config` — live-build configuration source
- `config/package-lists/` — packages included in the live image
- `build/` — guarded configuration and build entry points
- `scripts/` — static and package-resolution checks
- `docs/` — architecture, design, security and build notes
- `.github/workflows/` — automated source validation

## Validate the source tree

Run from the repository root:

```sh
bash scripts/validate-config.sh
```

The GitHub Actions workflow additionally resolves the complete package list against Debian Trixie and validates live-build's configuration options. These checks do **not** prove that the image boots.

## Build

Use a disposable Debian 13 amd64 build machine or VM with sufficient free disk space. The build script requires root because live-build does; it does not repartition disks or install packages on the host.

```sh
sudo bash build/check-environment.sh --require-root
sudo bash build/build.sh
```

Read [docs/BUILDING.md](docs/BUILDING.md) before building. Never run an experimental OS installer against a machine containing data you need.

## Project documents

- [Architecture](docs/ARCHITECTURE.md)
- [Build guide](docs/BUILDING.md)
- [Design principles](docs/DESIGN.md)
- [Security model](docs/SECURITY.md)
- [Roadmap](docs/ROADMAP.md)

## License

Original project files are licensed under GNU GPL-3.0-or-later. Debian packages and other third-party components retain their own licenses. See [LICENSE](LICENSE).
