# Changelog

## 0.1.0

Foundation only. No image has been built or boot-tested from this tag of the tree.

- Debian 13 (trixie) amd64 live-build configuration.
- KDE Plasma, SDDM, Wayland session pin, NetworkManager, PipeWire.
- GRUB for EFI and BIOS. EFI id left at `debian`.
- Firmware from `main` and `non-free-firmware`. No `contrib` or `non-free`.
- Calamares 3.3 settings using stock modules and an in-tree brand.
- Gaming list limited to packages in Debian stable main.
- Welcome, sources, update, and monitor tools staged into the image at build time.
- Manual GitHub Actions workflow that uploads a log and, only after a real build, an ISO.
