# Contributing

Changes should keep the image buildable from Debian's archive without extra binaries.

- Do not add proprietary packages to the default lists. Steam, the NVIDIA proprietary driver, and similar software stay opt-in and out of this repository.
- Do not enable `contrib` or `non-free`. `non-free-firmware` is the firmware exception and it is documented in `docs/SECURITY.md`.
- If a package is not in Debian 13, do not paper over it with a downloaded `.deb`. Record it in `docs/ROADMAP.md`.
- Calamares may only name modules that exist in Debian's `calamares` package, unless you also ship that module and its helper in this tree.
- Shell scripts must not partition, wipe, or install packages on the host. Root is for debootstrap inside the build tree.
- Do not commit `chroot/`, `binary/`, `cache/`, or ISO files.
- Run `bash scripts/validate-config.sh` before sending a change. That check does not build an ISO.
- Say when something is untested. Do not describe a boot or an install that you did not run.

There is no project mailing list yet. Use the forge that hosts this repository once one exists.
