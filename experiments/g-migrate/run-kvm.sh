#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
run=${G_RUN:-"$root/results/g-migrate-$(date -u +%Y%m%dT%H%M%SZ)"}
build=${G_BUILD:-"$root/.build/kernel-x86_64"}
image=${G_IMAGE:-"$build/arch/x86/boot/bzImage"}
eventfd_arch=${G_EVENTFD_ARCH_OBJ:-"$root/results/z-eventfd-arch-final-20261001/eventfd.o"}
pipe_arch=${G_PIPE_ARCH_OBJ:-"$root/results/z-arch-20261001/pipe.o"}
mkdir -p "$run/module" "$run/root/bin" "$run/root/dev" "$run/root/proc" "$run/root/sys"
run=$(CDPATH='' cd -- "$run" && pwd)
cp "$image" "$run/kernel.bzImage"
cp "$build/vmlinux" "$run/vmlinux"
cp "$build/drivers/block/brd.ko" "$run/brd.ko"
cp "$eventfd_arch" "$run/eventfd-arch.o"
cp "$pipe_arch" "$run/pipe-arch.o"
pahole --btf_encode_detached="$run/eventfd-arena.btf" "$run/eventfd-arch.o"
pahole --btf_encode_detached="$run/pipe-arena.btf" "$run/pipe-arch.o"
pahole --btf_encode_detached="$run/brd.btf" "$run/brd.ko"
sh "$root/tools/componentizer/migrate/build.sh" "$run/gm-gen"
G_ARENA_BTF="$run/eventfd-arena.btf:$run/pipe-arena.btf" \
"$run/gm-gen" "$run/vmlinux" \
  "$root/tools/componentizer/migrate/rules.tsv" \
  "$root/experiments/e2-ownership/sync-cutover.yaml" \
  "$run/module/generated.h" "$run/quiesce.txt" \
  eventfd_ctx pipe_inode_info pipe_buffer
"$run/gm-gen" "$run/brd.btf" \
  "$root/tools/componentizer/migrate/rules.tsv" \
  "$root/experiments/e2-ownership/sync-cutover.yaml" \
  "$run/module/brd-generated.h" "$run/brd-quiesce.txt" brd_device
cp "$root/experiments/g-migrate/oracle.c" "$run/module/oracle.c"
cp "$root/experiments/g-migrate/brd-oracle.c" "$run/module/brd-oracle.c"
cp "$root/tools/componentizer/migrate/graph.c" "$run/module/graph.c"
cp "$root/tools/componentizer/migrate/graph.h" "$run/module/graph.h"
cp "$root/tools/componentizer/migrate/schema.h" "$run/module/schema.h"
cp "$root/experiments/g-migrate/live.h" "$run/module/live.h"
cat >"$run/module/Makefile" <<'EOF'
obj-m := g_oracle.o
g_oracle-y := oracle.o brd-oracle.o graph.o
EOF
make -s -C "$build" M="$run/module" modules \
  >"$run/module-build.log" 2>&1
cc -O2 -static -Wall -Wextra -Werror \
  "$root/experiments/g-migrate/workload.c" -o "$run/root/bin/g-workload"
if [ "${G_QUIESCE:-0}" = 1 ]; then
  cc -O2 -static -Wall -Wextra -Werror -Wno-error=cpp -pthread \
    -I"$root/kernel/include/uapi" \
    "$root/experiments/g-migrate/quiesce-workload.c" \
    -o "$run/root/bin/g-quiesce"
fi
if [ "${G_ARENA:-0}" = 1 ]; then
  make -s -C "$root/kernel" O="$build" headers_install \
    INSTALL_HDR_PATH="$run/headers" > "$run/headers.log" 2>&1
  clang -target bpf -O2 -g -c \
    "$root/experiments/g-migrate/arena-probe.bpf.c" \
    -o "$run/root/arena-probe.bpf.o"
  cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I"$run/headers/include" -I"$root/kernel/tools/lib" \
    -I"$build/tools/bpf/resolve_btfids/libbpf/include" \
    "$root/experiments/g-migrate/arena-workload.c" \
    "$root/tools/componentizer/migrate/live_arena.c" \
    "$root/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
    -lelf -lz -lzstd -o "$run/root/bin/g-arena"
  if [ -n "${G_CUTOVER_HOST_BIN:-}" ]; then
    cp "$G_CUTOVER_HOST_BIN" "$run/root/bin/g-provider"
    printf '%s\n' "${G_CUTOVER_TARGET:-eventfd}" \
      > "$run/root/g-provider-target"
  fi
fi
cc -O2 -static -Wall -Wextra -Werror \
  "$root/experiments/g-migrate/guest-exit.c" -o "$run/root/bin/g-exit"
cp /usr/bin/busybox "$run/root/bin/busybox"
cp "$run/module/g_oracle.ko" "$run/root/g_oracle.ko"
cat >"$run/root/init" <<'EOF'
#!/bin/busybox sh
export PATH=/bin
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
echo G_GUEST_BEGIN
/bin/busybox uname -a
/bin/busybox insmod /g_oracle.ko
if [ "$?" -ne 0 ]; then echo G_MODULE_FAIL; /bin/g-exit 1; fi
/bin/g-workload
rc=$?
echo "G_WORKLOAD_RC $rc"
if [ "$rc" -eq 0 ] && [ -x /bin/g-quiesce ]; then
  /bin/g-quiesce
  rc=$?
  echo "G_QUIESCE_RC $rc"
fi
if [ "$rc" -eq 0 ] && [ -x /bin/g-arena ]; then
  if [ -x /bin/g-provider ]; then
    /bin/g-arena /bin/g-provider "$(cat /g-provider-target)"
  else
    /bin/g-arena
  fi
  rc=$?
  echo "G_ARENA_RC $rc"
fi
/bin/g-exit "$rc"
EOF
chmod +x "$run/root/init"
mknod "$run/root/dev/console" c 5 1
(cd "$run/root" && find . -print | cpio -o -H newc) 2>"$run/cpio.log" | gzip -1 >"$run/initramfs.gz"
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
  -device isa-debug-exit,iobase=0xf4,iosize=0x04 -kernel "$run/kernel.bzImage" \
  -initrd "$run/initramfs.gz" -append 'console=ttyS0 init=/init panic=-1' \
  -nographic -no-reboot >"$run/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" >"$run/qemu-exit-code.txt"
printf 'G_RUN=%s QEMU_RC=%s\n' "$run" "$rc"
test "$rc" -eq 1
grep -q '^G_GUEST_EXIT status=0' "$run/guest.log"
grep -q 'G_ORACLE_OK eventfd_count=12 pipe_bytes=13' "$run/guest.log"
grep -q 'G_MIGRATE type=eventfd_ctx.* equal=1' "$run/guest.log"
grep -q 'G_MIGRATE type=pipe_inode_info.* equal=1' "$run/guest.log"
grep -q 'G_MIGRATE type=brd_device synthetic=1.* equal=1' "$run/guest.log"
if [ "${G_QUIESCE:-0}" = 1 ]; then
  grep -q '^G_QUIESCE_ORACLE_OK' "$run/guest.log"
  grep -q 'G_QUIESCE eventfd blocked_reader=1 drained=1' "$run/guest.log"
  grep -q 'G_QUIESCE pipe blocked_writer=1 drained=1' "$run/guest.log"
fi
if [ "${G_ARENA:-0}" = 1 ]; then
  if [ -n "${G_CUTOVER_HOST_BIN:-}" ]; then
    if [ "${G_EXPECT_PROVIDER_ABORT:-0}" = 1 ]; then
      grep -q '^G_PROVIDER_ABORT_PASS' "$run/guest.log"
    else
      grep -q '^G_PROVIDER_CUTOVER_PASS' "$run/guest.log"
    fi
  else
    grep -q '^G_LIVE_ARENA_PASS native_retained=1' "$run/guest.log"
  fi
fi
