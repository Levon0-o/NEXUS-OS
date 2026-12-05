# Contributing

NEXUS OS is experimental. Prefer small, reviewable changes and make test status explicit.

## Rules

- Keep the build reproducible from Debian's configured repositories.
- Do not add proprietary software or vendor drivers to the default package list.
- Do not download and execute opaque installer scripts during image construction.
- Do not add partitioning, formatting or host-installation logic to build scripts.
- Do not commit generated `chroot/`, `binary/`, `cache/`, ISO images or build outputs.
- Keep secrets, signing keys and personal data out of the repository.
- Document package availability and any repository component changes.
- Never claim an ISO boots or installs unless that exact artifact was tested.

## Before submitting

Run the static checks on any machine with a POSIX shell:

```sh
bash scripts/validate-config.sh
git diff --check
```

On Debian 13 with the `main` and `non-free-firmware` archive areas enabled, also run:

```sh
bash scripts/validate-packages.sh
lb config --validate
```

GitHub Actions runs these checks automatically for pushes and pull requests. Static validation and package simulation are not substitutes for a successful image build and VM test.
