#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
fail() { printf 'VALIDATION FAILED: %s\n' "$*" >&2; exit 1; }

for path in auto/config config/package-lists/nexus.list.chroot build/check-environment.sh build/build.sh; do
  [ -f "$path" ] || fail "Missing required file: $path"
done

sh -n auto/config
sh -n build/check-environment.sh
sh -n build/build.sh

grep -q -- '--distribution trixie' auto/config || fail "Expected Debian Trixie target."
grep -q -- '--architectures amd64' auto/config || fail "Expected amd64 target."

packages=config/package-lists/nexus.list.chroot
duplicates=$(sed 's/#.*//' "$packages" | awk 'NF {print $1}' | sort | uniq -d)
[ -z "$duplicates" ] || fail "Duplicate package entries: $duplicates"
invalid=$(sed 's/#.*//' "$packages" | awk 'NF && $1 !~ /^[a-z0-9][a-z0-9+.-]*$/ {print $1}')
[ -z "$invalid" ] || fail "Invalid package entry: $invalid"

if grep -RniE 'curl[^|]*\| *sh|wget[^|]*\| *sh|mkfs\.|parted +/dev|dd +if=.*of=/dev' build scripts auto config; then
  fail "Potentially unsafe host/destructive command detected."
fi

printf 'Static checks passed. Package availability, ISO build and boot remain unverified.\n'
