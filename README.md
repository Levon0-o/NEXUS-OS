# NEXUS OS

NEXUS OS is a free desktop distribution built from Debian Stable. This repository is the 0.1.0 foundation: live-build configuration, a Calamares setup, package lists, and four small desktop tools. It is not a finished operating system and it does not contain an ISO.

| | |
| --- | --- |
| Base | Debian 13 (trixie), current stable |
| Architecture | amd64 |
| Init | systemd |
| Desktop | KDE Plasma, Wayland session |
| Display manager | SDDM |
| Bootloader | GRUB (EFI and BIOS) |
| Installer | Calamares 3.3 configuration shipped in-tree |
| Packages | APT, plus Flatpak with no remote pre-enabled |
| Audio | PipeWire, WirePlumber, pipewire-pulse |
| Network | NetworkManager |

Debian's own packages keep their licenses. Original files in this repository are under the GNU GPL v3 or later. See [LICENSE](LICENSE).

## What is here

- `auto/config` selects Debian trixie, amd64, GRUB, systemd, and a hybrid ISO.
- `config/package-lists/` is the software set. Proprietary clients are not listed.
- `config/includes.chroot/etc/calamares/` is the installer configuration.
- `build/build.sh` is the only supported way to start a build.
- `applications/` holds the welcome, sources, update, and monitor tools. The build copies them into the image.

## ISO status

No ISO has been built from this tree in the environment that created it. `build/build.sh` is written to fail if `lb build` fails or if it cannot find an ISO afterwards. It does not print a success line without that file. Nothing here has been boot-tested.

## Build, when you have a Debian build machine

The build needs root, live-build, and a lot of disk. It does not install those tools for you.

```sh
bash scripts/validate-config.sh
sudo bash build/check-environment.sh --require-root
sudo bash build/build.sh --isolated
```

Details, host packages, and the GitHub Actions workflow are in [docs/BUILDING.md](docs/BUILDING.md).

## Live session

| | |
| --- | --- |
| User | `live` |
| Password | `live` |
| Hostname | `nexus` |

The installer forbids the name `live` and removes that account from the installed system. Choose a different account in Calamares.

## Project documents

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/BUILDING.md](docs/BUILDING.md)
- [docs/DESIGN.md](docs/DESIGN.md)
- [docs/SECURITY.md](docs/SECURITY.md)
- [docs/ROADMAP.md](docs/ROADMAP.md)
