# Security model

## Current guarantees

- Build scripts do not repartition or format disks.
- Build scripts do not install packages on the host.
- No proprietary driver or gaming client is silently bundled.
- Generated build products are excluded from Git.
- No credentials or signing keys belong in this repository.

## Limitations

This project has not undergone a security audit. It has no verified update-signing pipeline, reproducible-build attestation, installer hardening review or release process. Do not treat it as suitable for sensitive workloads.

## Release requirements

Before a public release, define image provenance, checksum publication, signing-key custody, update trust, vulnerability response and a documented support policy.
