# Roadmap

## Phase 0 — source foundation

- [x] Establish Debian live-build repository structure
- [x] Add static validation and guarded build entry points
- [x] Add CI checks for configuration and package resolution
- [x] Resolve desktop and gaming package dependencies against Debian Trixie
- [x] Add NEXUS Gaming Hub read-only diagnostics and unit tests
- [x] Add explicit local hardware-report export
- [x] Add NEXUS Welcome first-run experience

## Phase 1 — first bootable gaming-first ISO

- [x] Build first ISO candidate in a clean Debian 13 environment
- [x] Upload ISO checksum and boot diagnostics as CI artifacts
- [x] Boot-test UEFI and BIOS modes in QEMU; both reached SDDM
- [ ] Verify desktop, network, audio and shutdown
- [ ] Confirm GameMode and MangoHud launch correctly
- [ ] Verify NEXUS Gaming Hub launches from the KDE application menu
- [x] Add Calamares with Debian live-install modules and NEXUS branding
- [x] Smoke-test Calamares UI and configured module loading in Xvfb
- [x] Require explicit install confirmation and keep partition choice unselected
- [ ] Run end-to-end installation and first boot in disposable BIOS/UEFI VMs

## Phase 2 — graphics and controller validation

- [ ] Test Intel and AMD Mesa Vulkan paths
- [ ] Test supported NVIDIA driver installation and Secure Boot behavior
- [ ] Test hybrid GPU offload on real Intel/NVIDIA and Intel/AMD hardware
- [ ] Test gamepad detection and mapping
- [x] Add a read-only post-install verification script and hardware test matrix
- [ ] Populate the compatibility matrix using real Intel, AMD and NVIDIA test systems

## Phase 3 — NEXUS Performance Engine

- [x] Add per-game GameMode launch wrapping
- [x] Hold a supported performance power profile only for the game process lifetime
- [x] Add opt-in MangoHud and Gamescope wrappers
- [x] Add hardware-gated NVIDIA/AMD hybrid GPU offload options
- [x] Add Steam-compatible nexus-game wrapper
- [ ] Benchmark default vs NEXUS game launch on representative hardware
- [ ] Validate profile hold release on normal exit and forced game exit

## Phase 4 — launcher and game setup

- [ ] Implement an opt-in Steam / Proton setup path with i386 multiarch
- [ ] Evaluate Lutris and other launchers
- [ ] Evaluate Gamescope from Trixie Backports with explicit package pinning
- [ ] Build NEXUS Gaming Setup with explain-before-change behavior

## Phase 5 — NEXUS desktop

- [x] Welcome and first-run experience with per-user state
- [ ] Settings integration beyond standard KDE modules
- [x] Add KDE Discover / PackageKit APT update interface foundation
- [ ] Verify update discovery, authorization and installation in an installed VM
- [ ] Decide whether unattended security updates should remain an explicit opt-in
- [x] NEXUS System Monitor with read-only CPU, memory, process, network, storage and CPU/system thermal metrics

## Phase 6 — optional console-style experience

- [ ] Prototype controller-first / TV session separately from KDE desktop
- [ ] Test suspend/resume, display scaling and controller navigation
- [ ] Do not make it the default session before broad hardware testing

## Phase 7 — release engineering

- [ ] Reproducible build investigation
- [ ] Signed checksums and release provenance
- [ ] Security review and upgrade policy
- [ ] Hardware compatibility matrix