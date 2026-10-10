#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
out=${1:?results directory required}
image=${2:?kernel bzImage required}
imports=${3:-$root/experiments/p-planner/import-btf-checks.tsv}
mkdir -p "$out/rootfs/bin" "$out/rootfs/dev" "$out/rootfs/proc" "$out/rootfs/sys"
out=$(CDPATH='' cd -- "$out" && pwd)
cc -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/import-callable" \
	"$root/experiments/p-planner/import-callable/load.c" \
	-l:libbpf.so.1 -lelf -lz
cc -O2 -static -o "$out/rootfs/bin/exit" "$root/experiments/e1-carrier/exit.c"
cp /bin/busybox "$out/rootfs/bin/busybox"
python3 - "$imports" "$out/rootfs/imports.txt" <<'PY'
import csv
from pathlib import Path
import sys

with Path(sys.argv[1]).open(newline="") as stream:
    names = sorted({row["callee"] for row in csv.DictReader(stream, delimiter="\t")})
Path(sys.argv[2]).write_text("\n".join(names) + "\n")
PY
ldd "$out/rootfs/bin/import-callable" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
	mkdir -p "$out/rootfs$(dirname "$lib")"
	cp -L "$lib" "$out/rootfs$lib"
done
cat > "$out/rootfs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox dmesg -n 1
echo CALLABLE_GUEST_BEGIN
/bin/import-callable /imports.txt
echo CALLABLE_GUEST_RC=$?
echo CALLABLE_GUEST_END
/bin/busybox sleep 2
/bin/exit
INIT
chmod +x "$out/rootfs/init"
test -e "$out/rootfs/dev/console" || mknod "$out/rootfs/dev/console" c 5 1
test -e "$out/rootfs/dev/null" || mknod "$out/rootfs/dev/null" c 1 3
(cd "$out/rootfs" && find . -print | cpio -o -H newc 2> "$out/cpio.log" | gzip -1 > "$out/initramfs.cpio.gz")
sha256sum "$image" "$imports" > "$out/inputs.sha256"
set +e
timeout 240 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
	-device isa-debug-exit,iobase=0xf4,iosize=0x04 -kernel "$image" \
	-initrd "$out/initramfs.cpio.gz" -append 'console=ttyS0 init=/init panic=-1' \
	-nographic -no-reboot > "$out/guest.log" 2>&1
qemu_rc=$?
set -e
echo "$qemu_rc" > "$out/qemu-exit-code.txt"
test "$qemu_rc" -eq 1
grep -q 'CALLABLE_GUEST_RC=0' "$out/guest.log"
grep -q 'CALLABLE_GUEST_END' "$out/guest.log"
