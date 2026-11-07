#!/bin/sh
# Boot one kernel image with early serial output and no KASLR, then read every
# CPU's registers and the boot CPU's stack, and name the function of each code
# address. For an image that hangs before its console (tree B run of
# 2026-11-07: the AOT image printed nothing).
# usage: early_boot.sh BZIMAGE VMLINUX OUT [SECONDS [STACK]]
set -u
image=$1 vmlinux=$2 out=$3 seconds=${4:-90} stack=${5:-}
mkdir -p "$out"
{ sleep "$seconds"; echo "info registers -a"; echo "x/160gx ${stack:-0xffffffff82203b00}"; sleep 1;
  echo "info registers"; sleep 2; echo quit; } |
  qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048 -kernel "$image" \
    -append "console=ttyS0 earlyprintk=serial,ttyS0,115200 ignore_loglevel nokaslr panic=-1" \
    -display none -no-reboot -serial "file:$out/serial.log" -monitor stdio > "$out/monitor.log" 2>&1
grep -o 'RIP=[0-9a-f]*' "$out/monitor.log" | cut -d= -f2 | while read -r rip; do
  echo "$rip $(addr2line -f -e "$vmlinux" "0x$rip" | head -1)"
done > "$out/rips.txt"
# Code addresses on the stack, outermost last.
grep -o '0xffffffff8[0-9a-f]*' "$out/monitor.log" | while read -r value; do
  echo "$value $(addr2line -f -e "$vmlinux" "$value" | head -1)"
done | grep -v ' ??$' > "$out/stack.txt"
tail -40 "$out/serial.log"
cat "$out/rips.txt" "$out/stack.txt"
