#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
fail() { printf 'PACKAGE CHECK FAILED: %s\n' "$*" >&2; exit 1; }

[ -r /etc/os-release ] || fail "Cannot identify the package-check environment."
. /etc/os-release
[ "${ID:-}" = "debian" ] || fail "Run package resolution on Debian."
[ "${VERSION_CODENAME:-}" = "trixie" ] || fail "Package resolution must target Debian Trixie."
command -v apt-get >/dev/null 2>&1 || fail "apt-get is unavailable."

packages=$(sed 's/#.*//' config/package-lists/nexus.list.chroot | awk 'NF {print $1}' | tr '\n' ' ')
[ -n "$packages" ] || fail "The package list is empty."

# Intentional word splitting: the validated file contains one package name per line.
# shellcheck disable=SC2086
apt-get --simulate install $packages
printf 'APT resolved the complete NEXUS OS package set successfully. No packages were installed.\n'
