#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
LANE="$ROOT/experiments/e1-carrier"
RUN=${E1_RUN:-"$ROOT/results/e1-$(date -u +%Y%m%dT%H%M%SZ)"}
IMAGE=${E1_KERNEL_IMAGE:-"$ROOT/.build/e1-upstream/build/arch/x86/boot/bzImage"}
CONFIG=${E1_KERNEL_CONFIG:-"$ROOT/.build/e1-upstream/build/.config"}
mkdir -p "$RUN" "$RUN/rootfs/bin" "$RUN/rootfs/proc" "$RUN/rootfs/sys" "$RUN/rootfs/dev" "$RUN/rootfs/tmp"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
CLANG=${E1_CLANG:-clang}
"$CLANG" --version > "$RUN/clang-version.txt"
git -C "$ROOT/kernel" rev-parse HEAD > "$RUN/kernel-head.txt"
sha256sum "$IMAGE" > "$RUN/kernel-image.sha256"
sha256sum "$ROOT/.build/e1-upstream/linux-7.1.8.tar.xz" > "$RUN/upstream-tarball.sha256"
sha256sum "$ROOT/.build/e1-upstream/linux-7.1.8/fs/pipe.c" > "$RUN/upstream-pipe.sha256"
cp "$CONFIG" "$RUN/kernel.config"
if ! cmp -s "$ROOT/kernel/fs/pipe.c" "$ROOT/.build/e1-upstream/linux-7.1.8/fs/pipe.c"; then
  echo "pinned and upstream fs/pipe.c differ" >&2; exit 1
fi
python3 "$LANE/extract.py" "$RUN/generated_poll.c" pipe_poll
python3 "$LANE/extract.py" "$RUN/generated_release.c" put_pipe_info pipe_release
python3 "$LANE/extract.py" "$RUN/generated_read.c" anon_pipe_get_page anon_pipe_put_page anon_pipe_buf_release pipe_readable pipe_update_tail anon_pipe_read
python3 "$LANE/extract.py" "$RUN/generated_write.c" anon_pipe_get_page anon_pipe_put_page is_packetized pipe_writable anon_pipe_write
python3 "$LANE/extract.py" "$RUN/generated_component.c" anon_pipe_get_page anon_pipe_put_page is_packetized pipe_writable anon_pipe_write anon_pipe_buf_release pipe_readable pipe_update_tail anon_pipe_read pipe_poll put_pipe_info pipe_release
E1_EFFECT_FLAG=
if [ "${E1_USE_L1_EFFECTS:-0}" = 1 ]; then E1_EFFECT_FLAG=-DE1_USE_L1_EFFECTS; fi
for name in ${E1_CASES:-poll release read write}; do
  "$CLANG" -target bpf -O2 -g $E1_EFFECT_FLAG -I /usr/include/x86_64-linux-gnu -I "$LANE" -I "$RUN" -c "$LANE/entry_$name.c" -o "$RUN/$name.o" > "$RUN/$name.clang.log" 2>&1 || true
  if [ -s "$RUN/$name.o" ]; then cp "$RUN/$name.o" "$RUN/rootfs/$name.o"; fi
done
if [ -n "${E1_LIBBPF_A:-}" ]; then
  gcc -O2 -Wall -I "$ROOT/kernel/tools/lib" -o "$RUN/rootfs/e1-load" \
    "$LANE/load.c" "$E1_LIBBPF_A" -lelf -lz
else
  gcc -O2 -Wall -I "$ROOT/kernel/tools/lib" -o "$RUN/rootfs/e1-load" \
    "$LANE/load.c" -l:libbpf.so.1 -lelf -lz
fi
if [ "${E1_COMPONENT:-0}" = 1 ]; then
  gcc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I "$ROOT/kernel/include/uapi" \
    -o "$RUN/rootfs/e1-activate" "$LANE/activate.c"
  PYTHONPATH="$ROOT/tests/component-call-execution" python3 -c \
    'import package,sys; open(sys.argv[1],"wb").write(package.policy())' \
    "$RUN/rootfs/policy.bin"
  : > "$RUN/rootfs/component_mode"
fi
if [ "${E1_EXECUTE:-0}" = 1 ]; then
  test -n "${E1_LIBBPF_A:-}"
  "$CLANG" -target bpf -O2 -g -DE1_USE_L1_EFFECTS -I "$LANE" -I "$RUN" \
    -c "$LANE/entry_component.c" -o "$RUN/rootfs/component.o"
  gcc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I "$ROOT/kernel/include/uapi" -I "$ROOT/kernel/tools/lib" \
    -o "$RUN/rootfs/e1-execute" "$LANE/execute.c" \
    "$E1_LIBBPF_A" -lelf -lz
fi
gcc -O2 -static -o "$RUN/rootfs/e1-exit" "$LANE/exit.c"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
ln -s busybox "$RUN/rootfs/bin/sh"
ldd "$RUN/rootfs/e1-load" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' | while read -r lib; do
  mkdir -p "$RUN/rootfs$(dirname "$lib")"
  cp -L "$lib" "$RUN/rootfs$lib"
done
if [ "${E1_EXECUTE:-0}" = 1 ]; then
  ldd "$RUN/rootfs/e1-execute" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' | while read -r lib; do
    mkdir -p "$RUN/rootfs$(dirname "$lib")"
    cp -L "$lib" "$RUN/rootfs$lib"
  done
fi
printf '%s\n' ${E1_CASES:-poll release read write} > "$RUN/rootfs/cases"
printf '%s\n' "${E1_LOG_LEVEL:-1}" > "$RUN/rootfs/log_level"
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/usr/bin
export E1_LOG_LEVEL=$(/bin/busybox cat /log_level)
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
printf 'E1_GUEST_BEGIN\n'
/bin/busybox uname -a
if [ -f /component_mode ]; then
  export E1_COMPONENT=1
  /e1-activate || { printf 'POLICY_FAIL\n'; /e1-exit; }
fi
for name in $(/bin/busybox cat /cases); do
  printf 'E1_CASE_BEGIN %s\n' "$name"
  if [ -s "/$name.o" ]; then /e1-load "/$name.o"; else printf 'COMPILE_FAIL %s\n' "$name"; fi
  printf 'E1_CASE_END %s\n' "$name"
done
if [ -x /e1-execute ]; then
  /e1-execute
  printf 'E1_EXECUTE_RC=%s\n' "$?"
fi
printf 'E1_GUEST_END\n'
/bin/busybox sleep 3
/e1-exit
/bin/busybox poweroff -f
INIT
chmod +x "$RUN/rootfs/init"
mknod "$RUN/rootfs/dev/console" c 5 1
mknod "$RUN/rootfs/dev/null" c 1 3
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc 2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3072 \
  -device isa-debug-exit,iobase=0xf4,iosize=0x04 -kernel "$IMAGE" -initrd "$RUN/initramfs.cpio.gz" \
  -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
  > "$RUN/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$RUN/qemu-exit-code.txt"
printf 'E1_RUN=%s QEMU_RC=%s\n' "$RUN" "$rc"
if [ "$rc" -ne 1 ] || ! grep -q '^E1_GUEST_END' "$RUN/guest.log" || grep -q '^COMPILE_FAIL' "$RUN/guest.log"; then
  exit 1
fi
if [ "${E1_EXECUTE:-0}" = 1 ] && ! grep -q '^E1_EXECUTE_PASS' "$RUN/guest.log"; then
  exit 1
fi
