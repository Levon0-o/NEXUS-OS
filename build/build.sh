#!/bin/sh
set -eu

fail() { printf 'BUILD ERROR: %s\n' "$*" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || fail "Run inside a disposable Debian 13 amd64 build VM with sudo."
repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repo_root"

bash scripts/validate-config.sh
bash build/check-environment.sh --require-root

if [ -e chroot ] || [ -e binary ] || [ -e cache ]; then
  fail "Existing live-build output detected. Review it manually; this script will not clean it."
fi

bash build/configure.sh

printf 'Starting live-build in %s\n' "$repo_root"
lb build

iso=$(find binary -maxdepth 1 -type f -name '*.iso' -print -quit)
[ -n "$iso" ] || fail "live-build returned without producing an ISO."

mkdir -p build/output
iso_name=$(basename "$iso")
cp -- "$iso" "build/output/$iso_name"
(
  cd build/output
  sha256sum "$iso_name" > SHA256SUMS
)
printf 'ISO created: %s\n' "build/output/$iso_name"
printf 'SHA256 recorded in build/output/SHA256SUMS. The ISO has not been boot-tested.\n'
