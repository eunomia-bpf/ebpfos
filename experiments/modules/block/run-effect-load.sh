#!/bin/sh
# SPDX-License-Identifier: MIT
# Stock-verifier admission diagnostic for block effects and arena strings.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out="$root/.build/kernel-x86_64"
image=${M1_IMAGE:-"$out/arch/x86/boot/bzImage"}
run=${M1_RUN:-"$root/results/m1-effect-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$run/root/bin" "$run/root/dev" "$run/root/proc" "$run/root/sys"
if [ -n "${M1_EFFECT_OBJECT:-}" ]; then
  cp "$M1_EFFECT_OBJECT" "$run/root/effect-probe.o"
else
  clang -target bpf -O2 -g -c \
    "$root/experiments/modules/block/effect-probe.bpf.c" \
    -o "$run/root/effect-probe.o"
fi
if [ -n "${M1_LIBBPF_A:-}" ]; then
  set -- "$M1_LIBBPF_A" -lelf -lz -lzstd
else
  set -- -l:libbpf.so.1 -lelf -lz
fi
if [ -n "${M1_TEST_RUN:-}" ]; then
  loader="$root/experiments/modules/block/arena-load.c"
  touch "$run/root/test-run"
else
  if [ -n "${M1_RELEASE_ARENA_MMAP:-}" ]; then
    loader="$root/experiments/modules/block/arena-load.c"
    touch "$run/root/release-arena-mmap"
  else
    loader="$root/experiments/e1-carrier/load.c"
  fi
fi
cc -O2 -Wall -I"$root/kernel/tools/lib" \
  -o "$run/root/e1-load" "$loader" "$@"
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
  -I"$root/kernel/include/uapi" -o "$run/root/e1-activate" \
  "$root/experiments/e1-carrier/activate.c"
cc -O2 -static -o "$run/root/guest-debug-exit" \
  "$root/tests/component-call-execution/guest-debug-exit.c"
PYTHONPATH="$root/tests/component-call-execution" python3 -c \
  'import package,sys; open(sys.argv[1],"wb").write(package.policy())' \
  "$run/root/policy.bin"
cp /usr/bin/busybox "$run/root/bin/busybox"
if [ "${M1_COMPONENT:-1}" = 1 ]; then
  touch "$run/root/component"
fi
ldd "$run/root/e1-load" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$run/root$(dirname "$lib")"
  cp -L "$lib" "$run/root$lib"
done
cat >"$run/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
echo M1_EFFECT_GUEST_BEGIN
/e1-activate
if [ -e /component ]; then
  if [ -e /test-run ]; then
    E1_COMPONENT=1 M1_TEST_RUN=1 /e1-load /effect-probe.o
  elif [ -e /release-arena-mmap ]; then
    E1_COMPONENT=1 M1_RELEASE_ARENA_MMAP=1 /e1-load /effect-probe.o
  else
    E1_COMPONENT=1 /e1-load /effect-probe.o
  fi
else
  if [ -e /test-run ]; then
    M1_TEST_RUN=1 /e1-load /effect-probe.o
  else
    /e1-load /effect-probe.o
  fi
fi
status=$?
echo "M1_EFFECT_LOAD_RC $status"
/guest-debug-exit "$status"
INIT
chmod +x "$run/root/init"
mknod "$run/root/dev/console" c 5 1
(cd "$run/root" && find . -print0 | cpio --null -o --format=newc) \
  2>"$run/cpio.log" | gzip -1 >"$run/initramfs.gz"
{
  git -C "$root" rev-parse HEAD
  git -C "$root/kernel" rev-parse HEAD
  sha256sum "$image" "$run/root/effect-probe.o"
  printf 'cpus=4 ram_mib=1024\n'
} >"$run/provenance.txt"
set +e
timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
  -device isa-debug-exit,iobase=0xf4,iosize=0x01 \
  -kernel "$image" -initrd "$run/initramfs.gz" \
  -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
  >"$run/guest.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" >"$run/qemu.exit"
printf 'run=%s qemu_exit=%s\n' "$run" "$status"
test "$status" -eq 1
grep -q '^M1_EFFECT_LOAD_RC 0' "$run/guest.log"
