# Gaming direction

## Product decision

NEXUS OS is gaming-first, not gaming-only. The main release targets desktop and laptop PC players who still need a normal Linux desktop for everyday tasks. KDE Plasma remains the default environment.

A separate controller-first / TV-style session may be explored later. It must not replace the normal desktop or be advertised as SteamOS-compatible until input handling, suspend/resume, display scaling and hardware support have been tested.

## Included gaming foundation

The initial gaming package list contains:

- GameMode for opt-in, per-game performance requests.
- MangoHud for a configurable graphics and performance overlay.
- Vulkan loader and tools for graphics API support and diagnostics.
- Mesa Vulkan drivers for supported Intel and AMD graphics hardware.
- vkBasalt as an optional Vulkan post-processing layer.
- Joystick utilities for controller diagnostics.

These packages provide tooling and part of the graphics stack. They do not prove that a particular GPU driver works, make every game compatible, or guarantee higher frame rates.

## Not bundled as defaults yet

- Steam and Proton
- Lutris and other third-party game launchers
- Proprietary NVIDIA driver packages
- Gamescope and a Steam Big Picture / controller-first session

Steam's Debian package requires 32-bit dependencies and an explicit multiarch setup. Lutris is in Debian's `contrib` archive. Gamescope is currently listed in Trixie Backports, not the main Trixie Stable suite. These pieces should be introduced through a tested setup flow rather than improvised into the first image.

The APT source configuration exposes `contrib` and `non-free` so users can choose supported proprietary components later. They are not selected by the default package list.

## GPU support strategy

- **AMD:** use the kernel's amdgpu driver and Mesa userspace stack where supported.
- **Intel:** use the in-kernel Intel graphics driver and Mesa userspace stack where supported.
- **NVIDIA:** keep the open Mesa stack available, but provide a separately tested path for Debian's proprietary NVIDIA driver. Driver/kernel-module compatibility and Secure Boot need validation.

Do not claim equal support for every GPU generation. The project needs a tested hardware matrix before release.

## Performance policy

NEXUS OS must not apply aggressive CPU, GPU, fan or power settings globally. GameMode is designed to respond to game requests; any future system tuning must be reversible, observable and opt-in. Do not silently disable security features or background services for claimed performance gains.

## Future gaming setup

A NEXUS Gaming Setup application may later:

1. Detect GPU model and active driver using local system information.
2. Explain supported and unsupported driver paths.
3. Offer the user a choice of Steam, Lutris and other supported launchers.
4. Configure i386 multiarch only when required and with clear disclosure.
5. Offer optional overlays and performance utilities.
6. Verify Vulkan availability and report missing components.
7. Make no changes until the user approves them.

Every installer or driver action must be logged, reversible where practical, and must never repartition a disk.
