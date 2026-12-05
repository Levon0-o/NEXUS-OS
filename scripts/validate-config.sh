#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
fail() { printf 'VALIDATION FAILED: %s\n' "$*" >&2; exit 1; }

for path in auto/config config/package-lists/nexus.list.chroot build/check-environment.sh build/configure.sh build/build.sh scripts/validate-packages.sh; do
  [ -f "$path" ] || fail "Missing required file: $path"
done
for path in docs/ARCHITECTURE.md docs/BUILDING.md docs/DESIGN.md docs/SECURITY.md docs/ROADMAP.md; do
  [ -f "$path" ] || fail "Missing project document: $path"
done

for path in auto/config build/check-environment.sh build/configure.sh build/build.sh scripts/validate-packages.sh; do
  sh -n "$path"
done

grep -q -- '--distribution trixie' auto/config || fail "Expected Debian Trixie target."
grep -q -- '--architectures amd64' auto/config || fail "Expected amd64 target."
grep -q -- '--checksums sha256' auto/config || fail "Expected SHA-256 image checksums."

packages=config/package-lists/nexus.list.chroot
duplicates=$(sed 's/#.*//' "$packages" | awk 'NF {print $1}' | sort | uniq -d)
[ -z "$duplicates" ] || fail "Duplicate package entries: $duplicates"
invalid=$(sed 's/#.*//' "$packages" | awk 'NF && $1 !~ /^[a-z0-9][a-z0-9+.-]*$/ {print $1}')
[ -z "$invalid" ] || fail "Invalid package entry: $invalid"

if grep -RniE '(^|[;&[:space:]])(mkfs([.][[:alnum:]]+)?|parted|fdisk|sfdisk|wipefs|dd)([[:space:]]|$)' build scripts auto config; then
  fail "Potentially destructive disk operation detected in build sources."
fi

printf 'Static checks passed. Package availability, ISO build and boot remain separate verification steps.\n'
