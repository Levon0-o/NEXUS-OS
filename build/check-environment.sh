#!/bin/sh
set -eu

require_root=0
[ "${1:-}" = "--require-root" ] && require_root=1

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
command -v lb >/dev/null 2>&1 || fail "live-build (lb) is not installed."
command -v dpkg >/dev/null 2>&1 || fail "dpkg is unavailable."
[ "$(dpkg --print-architecture)" = "amd64" ] || fail "Build architecture must be amd64."
. /etc/os-release
[ "${ID:-}" = "debian" ] || fail "Use a Debian build host or disposable Debian VM."
[ "${VERSION_CODENAME:-}" = "trixie" ] || fail "Use Debian 13 (Trixie) for the initial build."
[ "$require_root" -eq 0 ] || [ "$(id -u)" -eq 0 ] || fail "Run this check with sudo."
command -v xorriso >/dev/null 2>&1 || fail "xorriso is missing."
command -v debootstrap >/dev/null 2>&1 || fail "debootstrap is missing."

free_kb=$(df -Pk . | awk 'NR==2 {print $4}')
[ "${free_kb:-0}" -ge 30000000 ] || fail "At least 30 GiB free space is recommended; less is available."
printf 'Environment checks passed. This does not guarantee package resolution or a successful ISO.\n'
