# Changelog

## Unreleased — foundation validation

- Added Debian 13 CI for shell syntax, live-build option validation and APT dependency simulation.
- Corrected the obsolete PolicyKit package entry and removed a redundant firmware metapackage.
- Expanded the initial firmware set for common Realtek, Intel, Broadcom, Atheros and graphics devices.
- Added deterministic regeneration of live-build's generated configuration files.
- Added SHA-256 checksums for produced ISO artifacts.
- Kept ISO build, VM boot, installation and physical hardware support explicitly unverified.

## 0.1.0 — initial repository reset

- Replaced unrelated template files with a minimal Debian live-build source tree.
- Added static validation and guarded build entry points.
- Removed the uploaded archive from the repository.
