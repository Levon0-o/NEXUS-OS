# Building NEXUS OS

## Status

The build scripts are an initial implementation and have not yet produced a verified ISO. Package availability, live-build option compatibility and boot behavior still require CI/VM validation.

## Recommended environment

Use a disposable Debian 13 (Trixie) amd64 VM. Do not use a daily-driver installation as the build host. Allocate at least 4 CPU cores, 8 GiB RAM and 30 GiB free disk; more disk is preferable.

Install prerequisites on the disposable VM using Debian packages:

```sh
sudo apt update
sudo apt install live-build debootstrap xorriso squashfs-tools
```

Then clone the repository and run:

```sh
cd NEXUS-OS
bash scripts/validate-config.sh
sudo bash build/check-environment.sh --require-root
sudo bash build/build.sh
```

The build script refuses to run without root, refuses a non-Trixie/non-amd64 host, checks free space, and refuses to overwrite existing live-build output directories. It does not partition disks or install packages on the host.

## Output

A successful live-build run should produce an ISO under `binary/`; the script copies it to `build/output/`. The output directory is ignored by Git. A printed build success does not imply the ISO has been boot-tested.

## Required verification

1. Confirm the build log has no unresolved package or bootloader errors.
2. Verify the ISO checksum.
3. Boot the ISO in a disposable UEFI VM.
4. Test networking, audio, display, shutdown and reboot.
5. Test installer behavior only after a separate installer integration is implemented.
6. Repeat with a BIOS VM if BIOS boot is claimed.

Do not install an untested image on physical hardware.
