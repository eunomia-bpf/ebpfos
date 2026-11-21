# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# Capture the kernel's actual boot CPU feature words in a matching KVM guest.
set -eu
repo=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
image=${1:?kernel bzImage required}
vmlinux=${2:?matching vmlinux required}
run=${3:?result directory required}
mkdir -p "$run"
run=$(CDPATH='' cd -- "$run" && pwd)
mkdir -p "$run/bpftool"
# Retained compiler depfiles can name generated headers relative to an old
# source build. Resolve them in this same output tree without clearing it.
make -C "$repo/kernel/tools/bpf/bpftool" OUTPUT="$run/bpftool/" VPATH="$run/bpftool" -j"$(nproc)"
mkdir -p "$run/rootfs/bin" "$run/rootfs/proc" "$run/rootfs/sys" "$run/rootfs/dev"
"$run/bpftool/bpftool" btf dump file "$vmlinux" format c > "$run/vmlinux.h"
clang-18 -target bpf -D__TARGET_ARCH_x86 -O2 -g -Wno-missing-declarations \
  -I "$run" -I "$repo/kernel/tools/lib" \
  -I "$run/bpftool/libbpf/include/bpf" \
  -c "$repo/tools/componentizer/sections/guest_features.bpf.c" \
  -o "$run/rootfs/guest_features.bpf.o"
gcc -O2 -Wall -I "$repo/kernel/tools/lib" \
  -o "$run/rootfs/guest_features" \
  "$repo/tools/componentizer/sections/guest_features.c" \
  "$run/bpftool/libbpf/libbpf.a" -lelf -lz -lzstd
cp /usr/bin/busybox "$run/rootfs/bin/busybox"
ln -sf busybox "$run/rootfs/bin/sh"
ldd "$run/rootfs/guest_features" | awk \
  '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$run/rootfs$(dirname "$lib")"
  cp -L "$lib" "$run/rootfs$lib"
done
cat > "$run/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/usr/bin
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
echo FEATURE_GUEST_BEGIN
/guest_features /guest_features.bpf.o
echo FEATURE_CAPTURE_RC $?
echo FEATURE_GUEST_END
/bin/busybox reboot -f
INIT
chmod +x "$run/rootfs/init"
test -e "$run/rootfs/dev/console" || mknod "$run/rootfs/dev/console" c 5 1
test -e "$run/rootfs/dev/null" || mknod "$run/rootfs/dev/null" c 1 3
(cd "$run/rootfs" && find . -print | cpio -o -H newc 2> "$run/cpio.log" | gzip -1 > "$run/initramfs.cpio.gz")
set +e
python3 "$repo/tools/kvm_guest/command.py" 600 "$image" "$run/initramfs.cpio.gz" \
  'console=ttyS0 init=/init panic=-1' -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
  -device isa-debug-exit,iobase=0xf4,iosize=0x04 > "$run/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$run/qemu-exit-code.txt"
python3 - "$run" "$image" <<'PY'
import pathlib
import re
import shutil
import sys

run = pathlib.Path(sys.argv[1])
image = pathlib.Path(sys.argv[2])
log = (run / "guest.log").read_text(errors="replace")
# Reboot printk can split shell boundary markers on the serial console: a
# printk line lands inside "FEATURE_CAPTURE_RC 0" and leaves the marker and its
# status in two fragments. Interleaving is therefore allowed - every fragment
# of the marker in order, and the status on a line of its own - while the
# three facts that close the result stay required: the qemu exit code, the
# marker being present, and its status being 0.
if (run / "qemu-exit-code.txt").read_text().strip() not in {"0", "1"} or \
        "FEATURE_CAPTURE" not in log or \
        re.search(r"FEATURE_CAPTURE_RC 0|^RC 0$", log, re.M) is None:
    raise SystemExit("guest feature capture failed; inspect guest.log")
matches = re.findall(r"FEATURE_WORD (\d+) ([0-9a-fA-F]{8})", log)
words = {int(i): int(value, 16) for i, value in matches}
if len(matches) != 24 or set(words) != set(range(24)):
    raise SystemExit("missing or duplicate feature words")
with (run / "feature-bits.tsv").open("w") as output:
    output.write("# boot_cpu_data.x86_capability, 4-vCPU matching guest\n")
    output.write("# cpu_count=4\n")
    for i in range(24 * 32):
        output.write(f"{i}\t{words[i // 32] >> (i % 32) & 1}\tguest\n")
print("captured 768 guest feature and bug bits")
PY
}
