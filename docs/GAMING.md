# Gaming direction

## Product decision

NEXUS OS is gaming-first, not gaming-only. The main release targets desktop and laptop PC players who still need a normal Linux desktop for everyday tasks. KDE Plasma remains the default environment.

A separate controller-first / TV-style session may be explored later. It must not replace the normal desktop or be advertised as SteamOS-compatible until input handling, suspend/resume, display scaling and hardware support have been tested.

## NEXUS Gaming Hub

The first native utility is a read-only system overview. It can:

- Identify PCI display devices using `lspci`.
- Report the active OpenGL renderer when the current session exposes it.
- Enumerate Vulkan devices when `vulkaninfo` is available.
- Show a compact system memory summary.
- Show GPU temperature/utilisation/VRAM only when a supported NVIDIA driver or AMD sysfs telemetry interface provides real values.
- Detect GameMode, MangoHud, Vulkan utilities, Mesa Vulkan, vkBasalt and joystick diagnostics.
- Detect connected joystick device nodes.
- Launch Steam or Lutris only when already installed.
- Present long hardware/tool pages inside scrollable views for smaller displays.
- Export a local JSON support report containing CPU/GPU, kernel, graphics API, telemetry, controller and tool-status details. Export requires a user-selected file path and excludes usernames, hostnames, IP addresses and file paths; nothing is uploaded.

The app never runs APT, changes repository configuration, installs drivers, adjusts power profiles, changes Secure Boot, or applies performance tweaks. A future installer workflow must explain each change and request confirmation separately.

## Included gaming foundation

The initial gaming package list contains GameMode, MangoHud, Vulkan loader and tools, Mesa Vulkan drivers, vkBasalt and joystick utilities. These provide tooling and part of the graphics stack; they do not prove a particular GPU driver works, make every game compatible, or guarantee higher frame rates.

## Not bundled as defaults yet

- Steam and Proton
- Lutris and other third-party game launchers
- Proprietary NVIDIA driver packages
- Gamescope and a Steam Big Picture / controller-first session

Steam is available as Debian's `steam-installer` package in `contrib`, but amd64 users need i386 multiarch libraries for many Steam games. Gamescope is currently in Trixie Backports, not the main Trixie Stable suite. These pieces should be introduced through a tested setup flow rather than improvised into the first image.

## GPU support strategy

- **AMD:** use the kernel's amdgpu driver and Mesa userspace stack where supported.
- **Intel:** use the in-kernel Intel graphics driver and Mesa userspace stack where supported.
- **NVIDIA:** provide a separately tested path for Debian's proprietary NVIDIA driver. Driver/kernel-module compatibility and Secure Boot need validation.

Do not claim equal support for every GPU generation. The project needs a tested hardware matrix before release.

## Performance policy

NEXUS OS must not apply aggressive CPU, GPU, fan or power settings globally. GameMode is designed to respond to game requests; any future system tuning must be reversible, observable and opt-in. Do not silently disable security features or background services for claimed performance gains.
