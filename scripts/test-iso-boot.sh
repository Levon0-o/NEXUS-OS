#!/bin/sh
set -eu

fail() { printf 'ISO BOOT TEST FAILED: %s\n' "$*" >&2; exit 1; }

iso=${1:-}
[ -n "$iso" ] || fail "Pass the ISO path as the first argument."
[ -f "$iso" ] || fail "ISO file does not exist: $iso"

for command_name in qemu-system-x86_64 grep awk sleep cp tail mktemp python3; do
  command -v "$command_name" >/dev/null 2>&1 || fail "Missing test utility: $command_name"
done

tmpdir=$(mktemp -d)
qemu_pid=""
outdir=${NEXUS_BOOT_LOG_DIR:-build/output}
mkdir -p "$outdir"
outdir_abs=$(CDPATH= cd -- "$outdir" && pwd)

send_grub_enter() {
  monitor_socket=$1
  python3 - "$monitor_socket" <<'PY'
import os
import socket
import sys
import time

socket_path = sys.argv[1]
deadline = time.monotonic() + 15
while not os.path.exists(socket_path) and time.monotonic() < deadline:
    time.sleep(0.1)
if not os.path.exists(socket_path):
    raise SystemExit("QEMU monitor socket did not appear")

with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as monitor:
    monitor.settimeout(3)
    monitor.connect(socket_path)
    try:
        monitor.recv(4096)  # QEMU monitor greeting and prompt
    except (OSError, TimeoutError):
        pass
    monitor.sendall(b"sendkey ret" + bytes([10]))
    try:
        monitor.recv(4096)  # command response
    except (OSError, TimeoutError):
        pass
PY
}

capture_screen() {
  monitor_socket=$1
  destination=$2
  python3 - "$monitor_socket" "$destination" <<'PY'
import os
import socket
import sys
import time

socket_path, destination = sys.argv[1:3]
deadline = time.monotonic() + 8
while not os.path.exists(socket_path) and time.monotonic() < deadline:
    time.sleep(0.1)
if not os.path.exists(socket_path):
    raise SystemExit(1)

try:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as monitor:
        monitor.settimeout(2)
        monitor.connect(socket_path)
        try:
            monitor.recv(4096)
        except (OSError, TimeoutError):
            pass
        monitor.sendall(("screendump " + destination + "\n").encode())
        end = time.monotonic() + 4
        while time.monotonic() < end and not os.path.isfile(destination):
            try:
                monitor.recv(4096)
            except (OSError, TimeoutError):
                time.sleep(0.1)
except OSError:
    raise SystemExit(1)

if not os.path.isfile(destination) or os.path.getsize(destination) < 128:
    raise SystemExit(1)
PY
}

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
  monitor_socket="$tmpdir/$mode-monitor.sock"
  qemu_log="$outdir_abs/$mode-qemu.log"
  screenshot="$outdir_abs/$mode-screen.ppm"
  : > "$log"
  : > "$qemu_log"

  printf 'Starting %s boot test for %s\n' "$mode" "$iso"
  qemu-system-x86_64 \
    -machine "$machine" \
    -m 4096 \
    -smp 2 \
    -vga std \
    -cdrom "$iso" \
    -boot order=d,menu=on,splash-time=10000 \
    -display none \
    -serial "file:$log" \
    -monitor "unix:$monitor_socket,server,nowait" \
    -no-reboot \
    -no-shutdown \
    -d guest_errors \
    -D "$qemu_log" \
    "$@" &
  qemu_pid=$!

  # GRUB can wait indefinitely at its menu in headless QEMU. Select the
  # default live entry explicitly so this test exercises the guest OS.
  sleep 4
  send_grub_enter "$monitor_socket" || fail "Could not select the default GRUB live entry in $mode mode."

  elapsed=0
  reached_sddm=0
  while [ "$elapsed" -lt 300 ]; do
    if grep -Eiq 'Started sddm.service|Started.*Simple Desktop Display Manager' "$log"; then
      reached_sddm=1
      break
    fi

    if ! kill -0 "$qemu_pid" 2>/dev/null; then
      wait "$qemu_pid" || true
      qemu_pid=""
      cp "$log" "$outdir/$mode-serial.log"
      capture_screen "$monitor_socket" "$screenshot" || true
      tail -n 80 "$log" >&2 || true
      fail "$mode QEMU exited before the SDDM started."
    fi

    sleep 2
    elapsed=$((elapsed + 2))
  done

  if [ "$reached_sddm" -ne 1 ]; then
    cp "$log" "$outdir/$mode-serial.log"
    capture_screen "$monitor_socket" "$screenshot" || printf 'Could not capture %s VGA screenshot.\\n' "$mode" >&2
    tail -n 100 "$log" >&2 || true
    fail "$mode boot did not reach the SDDM display manager within 300 seconds."
  fi

  printf '%s boot test reached the SDDM display manager after approximately %s seconds.\n' "$mode" "$elapsed"
  cp "$log" "${NEXUS_BOOT_LOG_DIR:-build/output}/$mode-serial.log"
  kill "$qemu_pid" 2>/dev/null || true
  wait "$qemu_pid" 2>/dev/null || true
  qemu_pid=""
}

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

printf 'BIOS and UEFI boot tests passed: SDDM started in both modes. Physical hardware compatibility remains unverified.\n'
