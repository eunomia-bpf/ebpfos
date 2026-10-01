#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Replay lane D's pipe trace through Linux and the routed E1 provider in KVM.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
lane="$root/experiments/e1-carrier"
diff="$root/tools/difftest"
out=${E1_DIFF_OUT:-"$root/results/e1-diff-$(date -u +%Y%m%dT%H%M%SZ)"}
image=${E1_KERNEL_IMAGE:-"$root/.build/e1-kernel-lease/arch/x86/boot/bzImage"}
libbpf=${E1_LIBBPF_A:-"$root/.build/e1-libbpf/libbpf.a"}
seed=${1:-7}
ops=${2:-100}
mkdir -p "$out/root/bin" "$out/root/dev" "$out/root/proc" "$out/root/sys" "$out/root/tmp"
test -r /dev/kvm
test -s "$image"
uname -a > "$out/host-uname.txt"
clang --version > "$out/clang-version.txt"
python3 "$lane/extract.py" "$out/generated_component.c" \
  anon_pipe_get_page anon_pipe_put_page is_packetized pipe_writable \
  anon_pipe_write anon_pipe_buf_release pipe_readable pipe_update_tail anon_pipe_read \
  pipe_poll put_pipe_info pipe_release
clang -target bpf -O2 -g -DE1_USE_L1_EFFECTS -I "$lane" -I "$out" \
  -c "$lane/entry_component.c" -o "$out/root/component.o"
cc -std=c11 -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
  -DE1_ADAPTER_ONLY -I "$root/kernel/include/uapi" -I "$root/kernel/tools/lib" \
  -o "$out/root/bin/replay" "$diff/replay.c" "$diff/common.c" \
  "$diff/linux_adapter.c" "$diff/buggy_adapter.c" \
  "$diff/linux_eventfd_adapter.c" "$diff/buggy_eventfd_adapter.c" \
  "$diff/linux_block_adapter.c" "$diff/buggy_block_adapter.c" \
  "$lane/execute.c" "$lane/difftest_adapter.c" "$libbpf" -lelf -lz
cc -std=c11 -O2 -Wall -Wextra -Werror -o "$out/trace" "$diff/trace.c"
if [ -n "${E1_DIFF_TRACE:-}" ]; then
  cp "$E1_DIFF_TRACE" "$out/root/bin/trace.txt"
else
  "$out/trace" pipe "$seed" "$ops" > "$out/root/bin/trace.txt"
fi
"$out/root/bin/replay" --kind pipe --adapter linux \
  < "$out/root/bin/trace.txt" > "$out/root/bin/linux-host.log"
PYTHONPATH="$root/tests/component-call-execution" python3 -c \
  'import package,sys; open(sys.argv[1],"wb").write(package.policy())' \
  "$out/root/policy.bin"
cc -O2 -static -D__EXPORTED_HEADERS__ -I "$root/kernel/include/uapi" \
  -o "$out/root/bin/activate" "$lane/activate.c"
cp /bin/busybox "$out/root/bin/busybox"
ldd "$out/root/bin/replay" | awk \
  '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$out/root$(dirname "$lib")"
  cp -L "$lib" "$out/root$lib"
done
cat > "$out/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys 2>/dev/null || true
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/activate || /bin/busybox poweroff -f
/bin/replay --kind pipe --adapter linux \
  < /bin/trace.txt > /tmp/linux-guest.log
echo "E1_LINUX_RC=$?"
/bin/replay --kind pipe --adapter component \
  --compare-other /tmp/linux-guest.log < /bin/trace.txt
echo "E1_DIFF_RC=$?"
/bin/busybox poweroff -f
INIT
chmod +x "$out/root/init"
(cd "$out/root" && find . -print0 | cpio --null -o --format=newc 2> "$out/cpio.log") |
  gzip -1 > "$out/initramfs.gz"
sha256sum "$image" "$out/root/component.o" "$out/root/bin/trace.txt" > "$out/sha256.txt"
set +e
nice -n 10 timeout 180 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 3072 \
  -kernel "$image" -initrd "$out/initramfs.gz" \
  -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
  > "$out/guest.log" 2>&1
qemu_status=$?
set -e
printf 'out=%s qemu=%s\n' "$out" "$qemu_status"
grep -E 'E1_LINUX_RC=|E1_DIFF_RC=|DIVERGENCE|E1_EXECUTE_FAIL|E1_PROVIDER_LOAD_PASS' "$out/guest.log" || true
grep -q '^E1_LINUX_RC=0' "$out/guest.log"
grep -q '^E1_DIFF_RC=0' "$out/guest.log"
