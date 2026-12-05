# Roadmap

## Phase 0 — source foundation

- [x] Establish Debian live-build repository structure
- [x] Add static validation and guarded build entry points
- [x] Add CI checks for configuration and package resolution
- [x] Confirm live-build configuration options on a clean Debian 13 CI runner
- [x] Resolve the declared package set and dependencies against Debian Trixie

## Phase 1 — first bootable ISO

- [ ] Build in a clean Debian 13 environment
- [ ] Publish build logs and checksums
- [ ] Boot-test UEFI and BIOS modes in VMs
- [ ] Verify desktop, network, audio and shutdown

## Phase 2 — installer

- [ ] Select and pin supported Calamares version
- [ ] Implement and review installer configuration
- [ ] Test install, reboot, user creation and disk safety in disposable VMs

## Phase 3 — NEXUS desktop

- [ ] Welcome and first-run experience
- [ ] Settings integration
- [ ] Update interface with a verified update path
- [ ] System monitor using real operating-system metrics

## Phase 4 — gaming and hardware

- [ ] Steam/Proton as an explicit opt-in
- [ ] Document AMD, Intel and NVIDIA driver paths
- [ ] Controller and peripheral testing
- [ ] Performance and suspend/resume testing

## Phase 5 — release engineering

- [ ] Reproducible build investigation
- [ ] Signed checksums and release provenance
- [ ] Security review and upgrade policy
- [ ] Hardware compatibility matrix
