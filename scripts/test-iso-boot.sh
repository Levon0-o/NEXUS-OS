#!/bin/sh
set -eu

fail() { printf 'ISO BOOT TEST FAILED: %s\n' "$*" >&2; exit 1; }

iso=${1:-}
[ -n "$iso" ] || fail "Pass the ISO path as the first argument."
[ -f "$iso" ] || fail "ISO file does not exist: $iso"

for command_name in qemu-system-x86_64 timeout grep awk; do
  command -v "$command_name" >/dev/null 2>&1 || fail "Missing test utility: $command_name"
done

tmpdir=$(mktemp -d)
qemu_pid=""

cleanup() {
  if [ -n "$qemu_pid" ] && kill -0 "$qemu_pid" 2>/dev/null; then
    kill "$qemu_pid" 2>/dev/null || true
    wait "$qemu_pid" 2>/dev/null || true
  fi
  rm -rf "$tmpdir"
}
trap cleanup EXIT INT TERM

boot_one() {
  mode=$1
  machine=$2
  shift 2
  log="$tmpdir/$mode-serial.log"
  : > "$log"

  printf 'Starting %s boot test for %s\n' "$mode" "$iso"
  qemu-system-x86_64 \
    -machine "$machine" \
    -m 4096 \
    -smp 2 \
    -vga std \
    -cdrom "$iso" \
    -boot order=d \
    -display none \
    -serial "file:$log" \
    -monitor none \
    -no-reboot \
    -no-shutdown \
    "$@" &
  qemu_pid=$!

  elapsed=0
  reached_graphics=0
  while [ "$elapsed" -lt 300 ]; do
    if grep -Eiq 'Reached target.*(Graphical Interface|graphical.target)|Started sddm.service|Started.*Simple Desktop Display Manager' "$log"; then
      reached_graphics=1
      break
    fi

    if ! kill -0 "$qemu_pid" 2>/dev/null; then
      wait "$qemu_pid" || true
      qemu_pid=""
      cp "$log" "$outdir/$mode-serial.log"
      tail -n 80 "$log" >&2 || true
      fail "$mode QEMU exited before the graphical display manager started."
    fi

    sleep 2
    elapsed=$((elapsed + 2))
  done

  if [ "$reached_graphics" -ne 1 ]; then
    cp "$log" "$outdir/$mode-serial.log"
    tail -n 100 "$log" >&2 || true
    fail "$mode boot did not reach the graphical target/display manager within 300 seconds."
  fi

  printf '%s boot test reached the graphical target/display manager after approximately %s seconds.\n' "$mode" "$elapsed"
  cp "$log" "${NEXUS_BOOT_LOG_DIR:-build/output}/$mode-serial.log"
  kill "$qemu_pid" 2>/dev/null || true
  wait "$qemu_pid" 2>/dev/null || true
  qemu_pid=""
}

outdir=${NEXUS_BOOT_LOG_DIR:-build/output}
mkdir -p "$outdir"

# Legacy BIOS boot path.
boot_one bios pc,accel=tcg

# UEFI boot path. Do not silently skip it: a missing OVMF package is a test error.
ovmf_code=""
ovmf_vars=""
for candidate in /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_CODE.fd; do
  if [ -f "$candidate" ]; then ovmf_code=$candidate; break; fi
done
for candidate in /usr/share/OVMF/OVMF_VARS_4M.fd /usr/share/OVMF/OVMF_VARS.fd; do
  if [ -f "$candidate" ]; then ovmf_vars=$candidate; break; fi
done
[ -n "$ovmf_code" ] || fail "OVMF UEFI firmware code image was not found."
[ -n "$ovmf_vars" ] || fail "OVMF UEFI variables template was not found."

cp "$ovmf_vars" "$tmpdir/OVMF_VARS.fd"
boot_one uefi q35,accel=tcg \
  -drive "if=pflash,format=raw,readonly=on,file=$ovmf_code" \
  -drive "if=pflash,format=raw,file=$tmpdir/OVMF_VARS.fd"

printf 'BIOS and UEFI boot tests passed. This verifies boot to the graphical target, not physical hardware compatibility.\n'
