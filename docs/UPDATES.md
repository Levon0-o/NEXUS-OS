# NEXUS Updates

NEXUS uses KDE Discover with Debian's PackageKit APT backend for the graphical
software and system-update interface. The core image includes
`kde-config-updates` so update behavior can be configured through KDE.

## Current policy

- Updates are user-reviewed and user-initiated through Discover.
- Automatic package installation is not enabled by the NEXUS package selection.
- NEXUS does not add third-party APT repositories.
- The installed APT sources must remain aligned with Debian Trixie and its
  security/updates suites.
- Firmware updates are exposed through the existing fwupd integration when
  supported by the device.

A future NEXUS Update Center may add release-channel information, update
history, restart requirements and a clear security-update indicator. It must
use APT/PackageKit rather than a second independent package manager.

## Verification still required

The live ISO pipeline checks package resolution, not update behavior on an
installed system. Before release, test update discovery, authorization,
package installation, interrupted transactions and reboot-required reporting
inside an installed NEXUS VM.
