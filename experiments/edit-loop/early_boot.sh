#!/bin/sh
# Boot one kernel image with early serial output and no KASLR, then read every
# CPU's registers, the boot CPU's stack and the printk buffer, and name the
# function of each code address. For an image that hangs before its console
# (tree B run of 2026-11-07: the AOT image printed nothing). A panic hangs
# (panic=0), so its registers and buffer stay readable.
# usage: early_boot.sh BZIMAGE VMLINUX OUT [SECONDS [STACK]]
# QEMU_ARGS adds QEMU options, for example port I/O traces:
#   QEMU_ARGS="-trace enable=apm_io_write -trace enable=memory_region_ops_read"
set -u
image=$(realpath "$1") vmlinux=$2 out=$3 seconds=${4:-90} stack=${5:-}
mkdir -p "$out"
# The printk buffer keeps every message even when no console printed it.
log=$(nm -S "$vmlinux" | awk '$4 == "__log_buf" { print "0x" $1, "0x" $2 }')
{ sleep "$seconds"; echo "info registers -a"; echo "x/160gx ${stack:-0xffffffff82203b00}"; sleep 1;
  echo "info registers"; echo "memsave ${log% *} $((${log#* })) log_buf.bin"; sleep 2; echo quit; } |
  # The monitor reads a leading '/' in a file name as division: name it relative to OUT.
  (cd "$out" && qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048 -kernel "$image" \
    -append "console=ttyS0 earlyprintk=serial,ttyS0,115200 ignore_loglevel nokaslr panic=0" \
    -display none -no-reboot -serial file:serial.log -monitor stdio ${QEMU_ARGS:-} > monitor.log 2>&1)
grep -o 'RIP=[0-9a-f]*' "$out/monitor.log" | cut -d= -f2 | while read -r rip; do
  echo "$rip $(addr2line -f -e "$vmlinux" "0x$rip" | head -1)"
done > "$out/rips.txt"
# Code addresses on the stack, outermost last.
grep -o '0xffffffff8[0-9a-f]*' "$out/monitor.log" | while read -r value; do
  echo "$value $(addr2line -f -e "$vmlinux" "$value" | head -1)"
done | grep -v ' ??$' > "$out/stack.txt"
strings -n 3 "$out/log_buf.bin" > "$out/log_buf.txt" 2>/dev/null
tail -40 "$out/serial.log"
cat "$out/rips.txt" "$out/stack.txt"
tail -60 "$out/log_buf.txt"
