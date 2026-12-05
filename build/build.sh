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

printf 'Starting live-build in %s\n' "$repo_root"
lb config
lb build

iso=$(find binary -maxdepth 1 -type f -name '*.iso' -print -quit)
[ -n "$iso" ] || fail "live-build returned without producing an ISO."
mkdir -p build/output
cp -- "$iso" build/output/
printf 'ISO created: %s\n' "build/output/$(basename "$iso")"
printf 'The ISO has not been boot-tested. Verify it in a VM before any installation attempt.\n'
