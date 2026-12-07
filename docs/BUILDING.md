# Building NEXUS OS

## Status

The first NEXUS ISO candidate (`20f2fd4`) was built in a clean Debian 13 environment. Its BIOS and UEFI QEMU boot tests both reached SDDM: approximately 104 seconds for BIOS and 98 seconds for UEFI. The build, checksum and serial boot logs are retained in [GitHub Actions run 47790736311](https://github.com/Levon0-o/NEXUS-OS/actions/runs/47790736311). This is a verified live-boot milestone, not an installation or physical-hardware compatibility claim.

## Recommended environment

Use a disposable Debian 13 (Trixie) amd64 VM. Do not use a daily-driver installation as the build host. Allocate at least 4 CPU cores, 8 GiB RAM and 30 GiB free disk; more disk is preferable.

The automated workflow reclaims unused preinstalled tool directories on its disposable GitHub-hosted runner, then checks that at least 30 GB remain free before starting. If the threshold is not met, it stops without invoking live-build. The successful candidate build demonstrated that this cleanup path can provide sufficient space.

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

Before booting, the automated build extracts the live SquashFS and verifies the NEXUS `os-release` identity, Debian compatibility metadata, preserved Debian release file and relative `/etc/os-release` symlink. A Debian CI regression test builds a small synthetic ISO to exercise both the passing and failing identity-check paths. The QEMU check then inspects the GRUB configuration embedded in the ISO, requiring the live entry as the default and a visible five-second timeout. BIOS and UEFI guests then boot without injected keyboard input; the check passes only when SDDM starts in both modes. It does not validate physical GPUs, Wi-Fi, sound output, suspend/resume, or installation to disk. The source-validation workflow also installs Debian's Calamares packages and verifies that each configured installer module has an installed descriptor; this does not replace end-to-end installation testing.

## Required verification

1. Confirm the build log has no unresolved package or bootloader errors.
2. Verify the ISO checksum against `build/output/SHA256SUMS`.
3. Boot the ISO in a disposable UEFI VM.
4. Test networking, audio, display, shutdown and reboot.
5. Test GameMode and MangoHud in a supported graphics environment.
6. Test the existing Calamares integration only against disposable BIOS and UEFI virtual disks; never use a disk containing data that matters.
7. Repeat with a BIOS VM if BIOS boot is claimed.

Do not install an untested image on physical hardware.
