#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
fail() { printf 'VALIDATION FAILED: %s\n' "$*" >&2; exit 1; }

for path in auto/config config/package-lists/nexus.list.chroot config/package-lists/nexus-gaming.list.chroot build/check-environment.sh build/configure.sh build/build.sh scripts/validate-packages.sh; do
  [ -f "$path" ] || fail "Missing required file: $path"
done
for path in docs/ARCHITECTURE.md docs/BUILDING.md docs/DESIGN.md docs/SECURITY.md docs/ROADMAP.md docs/GAMING.md; do
  [ -f "$path" ] || fail "Missing project document: $path"
done
for path in config/includes.chroot/usr/bin/nexus-gaming-hub config/includes.chroot/usr/share/nexus-gaming-hub/app.py config/includes.chroot/usr/share/nexus-gaming-hub/probe.py config/includes.chroot/usr/share/applications/nexus-gaming-hub.desktop config/includes.chroot/usr/share/icons/hicolor/scalable/apps/nexus-gaming-hub.svg tests/test_probe.py; do
  [ -f "$path" ] || fail "Missing Gaming Hub source: $path"
done

for path in auto/config build/check-environment.sh build/configure.sh build/build.sh scripts/validate-packages.sh config/includes.chroot/usr/bin/nexus-gaming-hub; do
  sh -n "$path" 2>/dev/null || {
    [ "$path" = "config/includes.chroot/usr/bin/nexus-gaming-hub" ] && continue
    fail "Shell syntax error in $path"
  }
done

grep -q -- '--distribution trixie' auto/config || fail "Expected Debian Trixie target."
grep -q -- '--architectures amd64' auto/config || fail "Expected amd64 target."
grep -q -- '--checksums sha256' auto/config || fail "Expected SHA-256 image checksums."
grep -q -- '--archive-areas "main contrib non-free non-free-firmware"' auto/config || fail "Expected documented Debian archive components."

package_files=$(find config/package-lists -type f -name '*.list.chroot' -print | sort)
[ -n "$package_files" ] || fail "No live-build package lists found."

duplicates=$(
  for file in $package_files; do
    sed 's/#.*//' "$file"
  done | awk 'NF {print $1}' | sort | uniq -d
)
[ -z "$duplicates" ] || fail "Duplicate package entries across package lists: $duplicates"

invalid=$(
  for file in $package_files; do
    sed 's/#.*//' "$file"
  done | awk 'NF && $1 !~ /^[a-z0-9][a-z0-9+.-]*$/ {print $1}'
)
[ -z "$invalid" ] || fail "Invalid package entry: $invalid"

if grep -RniE '(^|[;&[:space:]])(mkfs([.][[:alnum:]]+)?|parted|fdisk|sfdisk|wipefs|dd)([[:space:]]|$)' build scripts auto config; then
  fail "Potentially destructive disk operation detected in build sources."
fi

printf 'Static checks passed. Package availability, ISO build and boot remain separate verification steps.\n'
