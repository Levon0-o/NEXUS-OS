# Hardware and installed-system validation

This document defines the first repeatable post-install test. It is not a
hardware compatibility guarantee.

## Run the read-only verifier

After installing NEXUS in a disposable VM and signing into KDE, run:

    bash scripts/verify-installed-system.sh

The verifier checks the graphical systemd target, SDDM, NetworkManager,
essential desktop packages, NEXUS launchers, selected gaming packages, user
audio services and whether Vulkan can enumerate a device. It does not install
or remove packages, change drivers, edit boot settings, benchmark hardware or
write to disks.

A warning is not an automatic failure. For example, Vulkan may not enumerate a
device in a virtual machine without 3D acceleration. Record the VM graphics
configuration and the warning instead of claiming GPU support.

## Required VM matrix

| Test | BIOS VM | UEFI VM |
| --- | --- | --- |
| Live ISO reaches SDDM | Passed in QEMU | Passed in QEMU |
| Calamares opens with NEXUS branding | Pending | Pending |
| No partition option is preselected | Pending | Pending |
| Installation to a disposable empty virtual disk | Pending | Pending |
| Installed system boots to SDDM | Pending | Pending |
| NetworkManager starts | Pending | Pending |
| PipeWire and WirePlumber start after login | Pending | Pending |
| NEXUS Welcome appears on first login | Pending | Pending |
| Gaming Hub and nexus-game launch | Pending | Pending |
| Discover can list updates without auto-installing | Pending | Pending |

The first automated candidate (`20f2fd4`) reached SDDM in both QEMU firmware modes. A separate CI smoke test also opens Calamares with NEXUS branding and loads its configured modules in Xvfb ([validation run 47804658004](https://github.com/Levon0-o/NEXUS-OS/actions/runs/47804658004)). The Xvfb check is not a BIOS/UEFI installer test. These results do not verify networking, audio, shutdown, disk installation or physical hardware. The corresponding boot logs are recorded in [Actions run 47790736311](https://github.com/Levon0-o/NEXUS-OS/actions/runs/47790736311).

## Physical hardware matrix

Before a release, test real Intel, AMD and supported NVIDIA configurations,
including hybrid laptops. Record GPU model, kernel version, driver package,
Secure Boot state, display session, Vulkan device enumeration and any failures.
Only claim support for configurations actually tested.

Performance comparisons must use the same game build, settings, resolution,
power source, thermal starting state and driver versions. Record frame-time
percentiles as well as average FPS. Avoid reporting improvements from a single
uncontrolled run.
