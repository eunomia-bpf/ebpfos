#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../../.." && pwd)
out=${1:?output directory required}
image=${2:?image with current-task KOperation and syscall test-run required}
plugin=${3:?P plugin required}
mkdir -p "$out/rootfs/bin" "$out/rootfs/dev" "$out/rootfs/proc" "$out/rootfs/sys"
out=$(CDPATH='' cd -- "$out" && pwd)
cc -std=c11 -O2 -Wall -Wextra -Werror \
  -I "$root/kernel/tools/include/uapi" -I "$root/kernel/tools/lib" \
  "$root/experiments/p-planner/kop-pointer-tags/task-address/runner.c" \
  -o "$out/rootfs/bin/runner" -l:libbpf.so.1 -lelf -lz
sh "$root/kernel/scripts/extract-vmlinux" "$image" > "$out/vmlinux"
"$out/rootfs/bin/runner" --btf "$out/vmlinux" > "$out/ids.txt"
read -r task_id pid_offset < "$out/ids.txt"
clang -O2 -g -fshort-wchar -DPID_OFFSET="$pid_offset" -emit-llvm -c \
  "$root/experiments/p-planner/kop-pointer-tags/task-address/fixture.c" -o "$out/source.bc"
P_X86_RECORD="$out/forms.tsv" opt -load-pass-plugin="$plugin" \
  -passes=p-x86-inventory -disable-output "$out/source.bc" > "$out/inventory.log" 2>&1
python3 - "$out" <<'PY'
import csv,pathlib,sys
out=pathlib.Path(sys.argv[1])
rows=list(csv.reader((out/'forms.tsv').open(),delimiter='\t'))
fields=['id','kind','family','asm_or_intrinsic_b64','constraints_b64','signature_b64','side_effect','call_kind','sites','sources','components','lowering']
for variant,rule in [('fallback','current_task'),('bound','kop_current_task')]:
 with (out/(variant+'.tsv')).open('w') as stream:
  w=csv.DictWriter(stream,fields,delimiter='\t',lineterminator='\n');w.writeheader()
  for i,r in enumerate(rows):
   kind,assembly,constraints,signature,function,side_effect,call_kind=r
   if kind!='asm':continue
   w.writerow(dict(id=i,kind=kind,family='current',asm_or_intrinsic_b64=assembly,
                   constraints_b64=constraints,signature_b64=signature,
                   side_effect=side_effect,call_kind=call_kind,
                   sites=1,sources=1,components=1,lowering=rule))
PY
for variant in fallback bound; do
  P_X86_TABLE="$out/$variant.tsv" P_X86_KOP_CURRENT_TASK_BTF_ID="$task_id" \
    opt -load-pass-plugin="$plugin" -passes=p-x86-lower,globaldce,verify \
    "$out/source.bc" -o "$out/$variant.bc" > "$out/$variant-lower.log" 2>&1
  llc -mtriple=bpf -mcpu=v3 -filetype=obj "$out/$variant.bc" \
    -o "$out/rootfs/bin/$variant.o" > "$out/$variant-codegen.log" 2>&1
done
cp /bin/busybox "$out/rootfs/bin/busybox"
ldd "$out/rootfs/bin/runner" |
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
echo TASK_ADDRESS_GUEST_BEGIN
/bin/runner /bin/fallback.o /bin/bound.o
echo TASK_ADDRESS_PROBE_RC=$?
echo TASK_ADDRESS_GUEST_END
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
  -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot > "$out/guest.log" 2>&1
rc=$?
set -e
echo "$rc" > "$out/qemu-exit-code.txt"
test "$rc" -eq 0
grep -q 'smp: Brought up 1 node, 4 CPUs' "$out/guest.log"
grep -q TASK_ADDRESS_PROBE_PASS "$out/guest.log"
grep -q TASK_ADDRESS_PROBE_RC=0 "$out/guest.log"
