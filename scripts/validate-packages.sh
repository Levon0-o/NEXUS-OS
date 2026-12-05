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

package_files=$(find config/package-lists -type f -name '*.list.chroot' -print | sort)
[ -n "$package_files" ] || fail "No live-build package lists found."

packages=$(
  for file in $package_files; do
    sed 's/#.*//' "$file"
  done | awk 'NF {print $1}' | sort -u | tr '\n' ' '
)
[ -n "$packages" ] || fail "The package lists are empty."

# Intentional word splitting: validated files contain one package name per line.
# shellcheck disable=SC2086
apt-get --simulate install $packages
printf 'APT resolved all NEXUS OS package lists successfully. No packages were installed.\n'
