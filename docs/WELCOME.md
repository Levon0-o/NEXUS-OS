# NEXUS Welcome and first-run behavior

NEXUS Welcome is the first-login guide for the KDE Plasma desktop.

## Entry points

- The KDE application menu contains **NEXUS Welcome** for manual use.
- KDE autostart invokes \`nexus-welcome --first-run\`.
- The first-run invocation exits immediately after the current user's setup-completion marker has been saved.
- Closing the window or choosing not to finish does not mark setup as complete; the guide can appear again at the next login.
- The guide remains available from the application menu after completion.

## Available actions

1. Network settings — opens the KDE Network Management settings module.
2. Discover — opens the desktop software/update center for the user to review.
3. System Settings — opens standard KDE desktop preferences.
4. NEXUS Gaming Hub — opens the separate read-only gaming diagnostics application.

Actions use a fixed executable allowlist and argument arrays. They do not use a shell, request root access, install packages, change drivers, tune performance, or apply updates automatically. Discover may request authorization for changes that the user explicitly chooses inside that application.

## State and privacy

The only persisted state is:

\`$XDG_CONFIG_HOME/nexus-os/first-run.json\`

or, when \`XDG_CONFIG_HOME\` is unset:

\`~/.config/nexus-os/first-run.json\`

The file contains only a schema version and a completion boolean. It is written atomically with mode \`0600\`; it contains no account identifier, hostname, hardware inventory, network information, or telemetry. The state is per-user, so a newly created account receives its own first-run guide.

## Validation

The test suite checks marker creation and parsing, file permissions, first-run suppression, the action allowlist, executable resolution, and the Qt window's four setup actions. The desktop entry and autostart entry are validated in Debian CI.
