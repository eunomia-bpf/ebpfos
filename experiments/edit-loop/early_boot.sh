#!/bin/sh
# Boot one kernel image with early serial output and no KASLR, then read every
# CPU's registers and name the function each one is in. For an image that hangs
# before its console (tree B run of 2026-11-07: the AOT image printed nothing).
# usage: early_boot.sh BZIMAGE VMLINUX OUT [SECONDS]
set -u
image=$1 vmlinux=$2 out=$3 seconds=${4:-90}
mkdir -p "$out"
{ sleep "$seconds"; echo "info registers -a"; sleep 2; echo quit; } |
  qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048 -kernel "$image" \
    -append "console=ttyS0 earlyprintk=serial,ttyS0,115200 ignore_loglevel nokaslr panic=-1" \
    -display none -no-reboot -serial "file:$out/serial.log" -monitor stdio > "$out/monitor.log" 2>&1
grep -o 'RIP=[0-9a-f]*' "$out/monitor.log" | cut -d= -f2 | while read -r rip; do
  echo "$rip $(addr2line -f -e "$vmlinux" "0x$rip" | head -1)"
done > "$out/rips.txt"
tail -40 "$out/serial.log"
cat "$out/rips.txt"
