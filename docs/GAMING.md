# Gaming direction

## Product decision

NEXUS OS is gaming-first, not gaming-only. KDE Plasma remains the default environment for desktop and laptop PCs.

A controller-first / TV-style session may be explored separately. It must not replace the normal desktop or be advertised as SteamOS-compatible until input handling, suspend/resume, display scaling and hardware support have been tested.

## NEXUS Gaming Hub

The native Gaming Hub provides read-only PCI graphics-device detection, OpenGL/Vulkan reporting, system memory information, driver-exposed GPU telemetry, controller discovery and privacy-limited local JSON support reports.

Its Performance page supports user-selected game launches through the NEXUS Performance Engine. It does not run APT, install drivers, change Secure Boot, overclock hardware, alter fan curves, kill background processes or disable system services.

## NEXUS Performance Engine

The engine composes launch-time integrations without a shell:

- GameMode requests its reversible optimisations for the lifetime of the game process.
- GameMode is the primary temporary CPU/platform performance manager. NEXUS does not layer a second power-profile manager over it.
- If GameMode is disabled for a launch, Power Profiles Daemon can provide a process-scoped performance-profile fallback when the profile exists and AC power is detected; the hold ends with the game process.
- NVIDIA PRIME and AMD DRI_PRIME are exposed only when the corresponding hybrid GPU arrangement is detected.
- MangoHud is an optional per-game overlay.
- Gamescope is an optional fullscreen/scaling wrapper when installed; it is not pulled into the base image from Backports.
- ZRAM status is reported when a device is already present. NEXUS does not create or resize swap devices automatically.

Steam launch example:

~~~text
nexus-game --mangohud -- %command%
~~~

The wrapper uses fixed argv arrays and shell=False. Game arguments are passed as arguments, not interpreted as shell syntax. Explicitly requested but unavailable integrations produce an error.

## GPU support strategy

- AMD: use the kernel's amdgpu driver and Mesa userspace stack where supported.
- Intel: use the in-kernel Intel graphics driver and Mesa userspace stack where supported.
- NVIDIA: provide a separately tested path for Debian's proprietary NVIDIA driver. Driver/kernel-module compatibility and Secure Boot need validation.

Do not claim equal support for every GPU generation. A tested hardware matrix is required before release.

## Performance policy

NEXUS does not globally force CPU governors, clocks, GPU performance levels, fan curves or power profiles. Performance settings are applied only for a user-selected game and only through supported system interfaces.

The engine deliberately avoids overclocking, arbitrary process priority changes, kernel-parameter tweaks, service disabling and claims of guaranteed FPS gains. Performance improvements must be measured on actual hardware.