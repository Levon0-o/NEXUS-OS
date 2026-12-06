# Roadmap

## Phase 0 — source foundation

- [x] Establish Debian live-build repository structure
- [x] Add static validation and guarded build entry points
- [x] Add CI checks for configuration and package resolution
- [x] Confirm live-build configuration options on a clean Debian 13 CI runner
- [x] Resolve desktop and gaming package dependencies against Debian Trixie
- [x] Add NEXUS Gaming Hub read-only diagnostics and unit tests
- [x] Add explicit local hardware-report export

## Phase 1 — first bootable gaming-first ISO

- [x] Add an isolated GitHub Actions ISO build workflow
- [ ] Build in a clean Debian 13 environment
- [ ] Publish build logs and checksums
- [ ] Boot-test UEFI and BIOS modes in VMs
- [ ] Verify desktop, network, audio and shutdown
- [ ] Confirm GameMode and MangoHud launch correctly
- [ ] Verify NEXUS Gaming Hub launches from the KDE application menu

## Phase 2 — graphics and controller validation

- [ ] Test Intel and AMD Mesa Vulkan paths
- [ ] Test supported NVIDIA driver installation and Secure Boot behavior
- [ ] Test gamepad detection and mapping
- [ ] Create a documented hardware compatibility matrix

## Phase 3 — launcher and game setup

- [ ] Implement an opt-in Steam / Proton setup path with i386 multiarch
- [ ] Evaluate Lutris and other launchers
- [ ] Evaluate Gamescope from Trixie Backports with explicit package pinning
- [ ] Build NEXUS Gaming Setup with explain-before-change behavior

## Phase 4 — NEXUS desktop

- [x] Welcome and first-run experience with per-user state
- [ ] Settings integration beyond standard KDE modules
- [ ] Update interface with a verified update path
- [ ] System monitor using real operating-system metrics

## Phase 5 — optional console-style experience

- [ ] Prototype controller-first / TV session separately from KDE desktop
- [ ] Test suspend/resume, display scaling and controller navigation
- [ ] Do not make it the default session before broad hardware testing

## Phase 6 — release engineering

- [ ] Reproducible build investigation
- [ ] Signed checksums and release provenance
- [ ] Security review and upgrade policy
- [ ] Hardware compatibility matrix
