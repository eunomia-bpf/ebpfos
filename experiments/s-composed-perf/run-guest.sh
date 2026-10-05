#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=${1:?matching kernel image required}
run=${2:?raw result directory required}
build=${S_BUILD:-$root/.build/tools/s-composed-perf}
mkdir -p "$build" "$run"
build=$(cd "$build" && pwd)
run=$(cd "$run" && pwd)
sh "$root/experiments/s-composed-perf/check-link.sh" "$build" > "$run/build.log" 2>&1
gcc -O2 -Wall -Wextra -I "$root/kernel/tools/lib" "$root/experiments/s-composed-perf/measure.c" \
  -o "$build/measure" -l:libbpf.so.1 -lelf -lz > "$run/driver-build.log" 2>&1
fs=$build/rootfs
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys" "$fs/tmp"
cp "$build/measure" "$fs/measure"
cp "$build/direct.o" "$build/inline.o" "$fs/"
cp /usr/bin/busybox "$fs/bin/busybox"
ln -sf busybox "$fs/bin/sh"
ldd "$build/measure" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$fs$(dirname "$lib")"
  cp -L "$lib" "$fs$lib"
done
printf '%s\n' 'hello from the initramfs' > "$fs/hello"
printf '%s\n' "${S_BUSYBOX_COMMAND:-echo EBPFOS | cat; cat /hello}" > "$fs/busybox-command"
if [ "${S_NATIVE_ONLY:-0}" = 1 ]; then
  : > "$fs/native-only"
else
  rm -f "$fs/native-only"
fi
cat > "$fs/init" <<'INIT'
#!/bin/busybox sh
export PATH=/bin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
busybox --install -s /bin
export S_BUSYBOX_COMMAND="$(cat /busybox-command)"
uname -a
if [ -f /native-only ]; then
  /measure --busybox native
else
  /measure /direct.o /inline.o
fi
echo "S_MEASURE_RC=$?"
# Trace in a separate window; timing samples above run with tracing off.
busybox mount -t tracefs tracefs /sys/kernel/tracing
echo 0 > /sys/kernel/tracing/tracing_on
echo function_graph > /sys/kernel/tracing/current_tracer
echo funcgraph-proc > /sys/kernel/tracing/trace_options
echo funcgraph-tail > /sys/kernel/tracing/trace_options
echo > /sys/kernel/tracing/trace
echo 1 > /sys/kernel/tracing/tracing_on
busybox sh -c "$S_BUSYBOX_COMMAND"
echo 0 > /sys/kernel/tracing/tracing_on
echo 0 > /proc/sys/kernel/printk
echo S_GRAPH_STATS_BEGIN
for stat in /sys/kernel/tracing/per_cpu/cpu*/stats; do
  echo "S_GRAPH_STATS_FILE $stat"
  cat "$stat"
done
echo S_GRAPH_STATS_END
echo S_GRAPH_BEGIN
cat /sys/kernel/tracing/trace | gzip -1 | base64
echo S_GRAPH_END
reboot -f
INIT
chmod +x "$fs/init"
test -e "$fs/dev/console" || mknod "$fs/dev/console" c 5 1
test -e "$fs/dev/null" || mknod "$fs/dev/null" c 1 3
(cd "$fs" && find . -print | cpio -o -H newc 2> "$run/cpio.log" | gzip -1 > "$build/initramfs.cpio.gz")
sha256sum "$image" > "$run/image.sha256"
clang --version > "$run/clang.txt"
llc --version > "$run/llvm.txt"
git -C "$root" rev-parse HEAD > "$run/revision.txt"
cp "$fs/busybox-command" "$run/busybox-command.txt"
cp "$build/calls.tsv" "$build/disassembly.txt" "$build/link.log" "$run/"
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2G \
  -kernel "$image" -initrd "$build/initramfs.cpio.gz" -nographic -no-reboot \
  -append 'console=ttyS0 panic=-1 quiet nokaslr trace_buf_size=32M' \
  > "$run/console.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$run/qemu-exit.txt"
test "$rc" -eq 0
grep -q '^S_CPUS 4' "$run/console.log"
grep -q '^S_GRAPH_END' "$run/console.log"
python3 - "$run" <<'PY'
import base64, gzip, re, sys
from pathlib import Path
out = Path(sys.argv[1])
console = (out/'console.log').read_text()
encoded = re.search(r'S_GRAPH_BEGIN\s+([A-Za-z0-9+/=\s]+?)\s+S_GRAPH_END', console)
(out/'trace.txt').write_bytes(gzip.decompress(base64.b64decode(''.join(encoded[1].split()), validate=True)))
for label in ('overrun', 'commit overrun', 'dropped events'):
    values = re.findall(rf'^{label}: (\d+)$', console, re.M)
    if len(values) != 4 or any(map(int, values)):
        raise SystemExit(f'trace loss {label}: {values}')
PY
grep -q '^S_MEASURE_RC=0' "$run/console.log"
echo "S_KVM_PASS $run"
