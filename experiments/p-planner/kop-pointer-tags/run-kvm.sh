#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:?result directory required}
image=${2:-$root/.build/kernel-x86_64/arch/x86/boot/bzImage}
data=${3:?C++ p-x86-koperation-data output directory required}
mkdir -p "$out/rootfs/bin" "$out/rootfs/dev" "$out/rootfs/proc" "$out/rootfs/sys"
out=$(CDPATH='' cd -- "$out" && pwd)
cp "$data/pointer_tag.generated.h" "$out/pointer_tag.generated.h"
sh "$root/tools/componentizer/plan/koperation_image_ids.sh" "$image" \
  "$data/btf-bindings.tsv" > "$out/koperation-ids.tsv" 2> "$out/koperation-ids.log"
tab=$(printf '\t')
ptr_tag_id=
while IFS="$tab" read -r operation id; do
  if [ "$operation" = ptr_tag_parts ]; then ptr_tag_id=$id; fi
done < "$out/koperation-ids.tsv"
test -n "$ptr_tag_id"
printf '%s\n' "$ptr_tag_id" > "$out/rootfs/ptr-tag-id"
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$out" \
  -I "$root/kernel/tools/include" -I "$root/kernel/tools/include/uapi" -I "$root/kernel/tools/lib" \
  "$root/experiments/p-planner/kop-pointer-tags/probe.c" \
  -o "$out/rootfs/bin/probe" -l:libbpf.so.1 -lelf -lz
cp /bin/busybox "$out/rootfs/bin/busybox"
ldd "$out/rootfs/bin/probe" |
awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$out/rootfs$(dirname "$lib")"
  cp -L "$lib" "$out/rootfs$lib"
done
cat > "$out/rootfs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
echo PTR_TAG_GUEST_BEGIN
read ptr_tag_id < /ptr-tag-id
/bin/probe "$ptr_tag_id"
echo PTR_TAG_PROBE_RC=$?
echo PTR_TAG_GUEST_END
/bin/busybox reboot -f
INIT
chmod +x "$out/rootfs/init"
test -e "$out/rootfs/dev/console" || mknod "$out/rootfs/dev/console" c 5 1
test -e "$out/rootfs/dev/null" || mknod "$out/rootfs/dev/null" c 1 3
(cd "$out/rootfs" && find . -print | cpio -o -H newc 2> "$out/cpio.log" | gzip -1 > "$out/initramfs.cpio.gz")
sha256sum "$image" > "$out/kernel-image.sha256"
set +e
python3 "$root/tools/kvm_guest/__init__.py" --timeout 240 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
  -kernel "$image" -initrd "$out/initramfs.cpio.gz" \
  -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
  > "$out/guest.log" 2>&1
rc=$?
set -e
echo "$rc" > "$out/qemu-exit-code.txt"
test "$rc" -eq 0
grep -q 'smp: Brought up 1 node, 4 CPUs' "$out/guest.log"
grep -q 'PTR_TAG_PROBE_PASS' "$out/guest.log"
grep -q 'PTR_TAG_PROBE_RC=0' "$out/guest.log"
