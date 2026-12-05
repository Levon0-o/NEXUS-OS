# Security model

## Current guarantees

- Build scripts do not repartition or format disks.
- Build scripts do not install packages on the host.
- Proprietary drivers and game launchers are not selected by the default package lists.
- Generated build products are excluded from Git.
- No credentials or signing keys belong in this repository.

## Repository components

The image's APT sources expose Debian `main`, `contrib`, `non-free` and `non-free-firmware`. Those components provide access to optional packages; enabling them does not automatically install packages. The selected package lists remain the installation policy.

## Gaming-specific security

- Do not silently enable third-party repositories or execute remote installer scripts.
- Do not install proprietary GPU drivers without identifying the GPU and explaining the change.
- Steam-related udev rules can grant local users access to input-emulation devices such as `/dev/uinput`; any such package must be a deliberate, documented choice.
- Do not disable Secure Boot, kernel protections or security services for unverified performance gains.
- Any future tuning must be opt-in and reversible.

## Limitations

This project has not undergone a security audit. It has no verified update-signing pipeline, reproducible-build attestation, installer hardening review or release process. Do not treat it as suitable for sensitive workloads.

## Release requirements

Before a public release, define image provenance, checksum publication, signing-key custody, update trust, vulnerability response and a documented support policy.
