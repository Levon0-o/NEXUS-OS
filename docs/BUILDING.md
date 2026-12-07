# Building NEXUS OS

## Status

The build scripts are an initial implementation and have not yet produced a verified ISO. The GitHub Actions validation workflow checks shell syntax, live-build configuration options and APT dependency simulation against Debian 13. That workflow does not build or boot an ISO.

## Recommended environment

Use a disposable Debian 13 (Trixie) amd64 VM. Do not use a daily-driver installation as the build host. Allocate at least 4 CPU cores, 8 GiB RAM and 30 GiB free disk; more disk is preferable.

Standard GitHub-hosted Linux runners have a smaller temporary SSD allocation than this project's 30 GiB minimum. The automated workflow therefore validates source configuration and package resolution only; it deliberately does not attempt an ISO build on an undersized runner. Use a runner with at least 30 GiB free disk for the image build.

Install prerequisites on the disposable VM using Debian packages:

```sh
sudo apt update
sudo apt install live-build debootstrap xorriso squashfs-tools rsync cpio
```

Then clone the repository and run:

```sh
cd NEXUS-OS
bash scripts/validate-config.sh
bash build/check-environment.sh
bash build/configure.sh
sudo bash build/check-environment.sh --require-root
sudo bash build/build.sh
```

The build script requires root for live-build. It does not repartition disks or install packages on the host. It refuses to overwrite an existing `chroot/`, `binary/`, or `cache/` directory.

The configuration script removes only live-build's generated configuration files (`config/common`, `config/bootstrap`, `config/chroot`, `config/binary`, `config/source`, and `config/build`) before regenerating them. It does not remove package lists or other tracked files.

## Package lists

All files ending in `.list.chroot` under `config/package-lists/` are included in the live image. The CI package check simulates installation of the union of those lists against Debian Trixie. Keep package names unique across lists.

## Output

A successful live-build run should produce an ISO under `binary/`; the script copies it to `build/output/` and writes an adjacent `SHA256SUMS` file. The output directory is ignored by Git. A printed build success does not imply the ISO has been boot-tested.

## Automated hosted build

The repository includes a dedicated workflow that reclaims disk space on a disposable standard GitHub runner, starts a privileged Debian Trixie container, builds the ISO, and runs BIOS and UEFI boot checks with QEMU. The build job requires at least 30 GB free after runner cleanup; if the runner cannot provide that space, it stops before invoking live-build. The produced ISO, checksum and boot logs are uploaded as a seven-day workflow artifact.

The automated QEMU check first inspects the GRUB configuration embedded in the ISO, requiring the live entry as the default and a visible five-second timeout. BIOS and UEFI guests then boot without injected keyboard input; the check passes only when SDDM starts in both modes. It does not validate physical GPUs, Wi-Fi, sound output, suspend/resume, or installation to disk. The source-validation workflow also installs Debian's Calamares packages and verifies that each configured installer module has an installed descriptor; this does not replace end-to-end installation testing.

## Required verification

1. Confirm the build log has no unresolved package or bootloader errors.
2. Verify the ISO checksum against `build/output/SHA256SUMS`.
3. Boot the ISO in a disposable UEFI VM.
4. Test networking, audio, display, shutdown and reboot.
5. Test GameMode and MangoHud in a supported graphics environment.
6. Test the existing Calamares integration only against disposable BIOS and UEFI virtual disks; never use a disk containing data that matters.
7. Repeat with a BIOS VM if BIOS boot is claimed.

Do not install an untested image on physical hardware.
