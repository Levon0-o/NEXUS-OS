#!/bin/sh
set -eu

fail() {
    printf 'NEXUS ISO CONTENT CHECK FAILED: %s\n' "$*" >&2
    exit 1
}

[ "$#" -eq 1 ] || fail "Pass the built ISO path as the only argument."
iso=$1
[ -f "$iso" ] || fail "ISO file does not exist: $iso"

for command_name in xorriso unsquashfs grep mktemp; do
    command -v "$command_name" >/dev/null 2>&1 ||
        fail "Required verification tool is missing: $command_name"
done

tmpdir=$(mktemp -d)
cleanup() {
    rm -rf -- "$tmpdir"
}
trap cleanup EXIT HUP INT TERM

squashfs="$tmpdir/filesystem.squashfs"
if ! xorriso -osirrox on -indev "$iso" \
    -extract /live/filesystem.squashfs "$squashfs" >/dev/null 2>&1; then
    fail "Could not extract /live/filesystem.squashfs from the ISO."
fi
[ -s "$squashfs" ] || fail "The ISO's live filesystem image is missing or empty."

release=$(unsquashfs -cat "$squashfs" usr/lib/os-release 2>/dev/null) ||
    fail "Could not read /usr/lib/os-release from the live filesystem."
for expected in \
    'NAME="NEXUS OS"' \
    'PRETTY_NAME="NEXUS OS 0.1.0"' \
    'ID=nexus' \
    'ID_LIKE=debian' \
    'VERSION_CODENAME=trixie' \
    'VERSION_ID=0.1.0'; do
    printf '%s\n' "$release" | grep -Fxq "$expected" ||
        fail "NEXUS release metadata is missing: $expected"
done

debian_release=$(unsquashfs -cat "$squashfs" usr/lib/os-release.debian 2>/dev/null) ||
    fail "The original Debian release metadata was not preserved in the ISO."
printf '%s\n' "$debian_release" | grep -Fxq 'ID=debian' ||
    fail "The preserved Debian release metadata does not identify Debian."

etc_release_listing=$(unsquashfs -ll "$squashfs" etc/os-release 2>/dev/null) ||
    fail "Could not inspect /etc/os-release in the live filesystem."
printf '%s\n' "$etc_release_listing" |
    grep -Fq 'etc/os-release -> ../usr/lib/os-release' ||
    fail "/etc/os-release is not the expected relative symlink."

printf 'NEXUS ISO identity verified: ID=nexus, ID_LIKE=debian; original Debian metadata and relative symlink preserved.\n'
