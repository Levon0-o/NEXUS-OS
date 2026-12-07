# NEXUS Installer

NEXUS OS uses Calamares 3.3 from Debian Trixie with Debian's maintained
Calamares settings package as the module baseline. NEXUS overrides the
top-level sequence, product branding, welcome requirements and partition
defaults in `/etc/calamares`.

## Safety defaults

- No partitioning action is preselected. The user must choose the target
  device and select a partitioning plan deliberately.
- Manual partitioning remains available.
- Calamares asks for an additional confirmation before the installation
  execution phase.
- The normal installer chroot mode is enabled.
- Installer logs are kept local; remote pastebin uploads are disabled.
- Debian's package-owned installer desktop entry is relabeled **Install NEXUS OS** and launches Calamares through PolicyKit. It is removed with the installer package from the installed target, avoiding a stale installer shortcut.
- Debian's settings package supplies the live-media source modules and the
  package-removal step which removes live-session-only packages from the
  installed target before the target initramfs is regenerated.

## Source validation

CI installs `calamares` and `calamares-settings-debian`, parses NEXUS's YAML settings and checks that every module referenced by the installer sequence has an installed `module.desc` in Debian's multiarch Calamares directory or the Debian live-media module directory. It also starts Calamares in Xvfb with a private D-Bus session, checks that the NEXUS branding images load, requires the UI to remain open for the smoke-test window and fails on fatal branding or module-load errors. The test does not advance through the installer, run partitioning jobs or write to a disk; see [validation run 47804658004](https://github.com/Levon0-o/NEXUS-OS/actions/runs/47804658004).

## What is not verified yet

The settings, package selection and module availability are source-validated, not installation-validated. The installer must not be used on a computer containing data that matters until all of these are tested in disposable virtual machines:

1. BIOS/MBR installation and first boot.
2. UEFI/GPT installation and first boot.
3. Manual partitioning and preservation of an existing secondary disk.
4. Bootloader installation and recovery after a failed installation.
5. First-login account, SDDM, NetworkManager, PipeWire and NEXUS Welcome.
6. Install cancellation and failure reporting.

The ISO boot workflow tests only the live session. It does not run Calamares
against a virtual disk and cannot prove that installation is safe or reliable.
