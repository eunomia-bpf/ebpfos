#!/bin/sh
# Capture one BusyBox write call tree on the same image as the BPF census.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=${1:?matching bzImage required}
run=${2:?raw result directory required}
busybox=${BUSYBOX:-/usr/bin/busybox}
mkdir -p "$run"
run=$(cd "$run" && pwd)
mkdir -p "$run/rootfs/bin" "$run/rootfs/proc" "$run/rootfs/sys" "$run/rootfs/dev"
cp "$busybox" "$run/rootfs/bin/busybox"
ln -sf busybox "$run/rootfs/bin/sh"
printf '%s\n' 'hello from the initramfs' > "$run/rootfs/hello"
cat > "$run/rootfs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t tracefs tracefs /sys/kernel/tracing
echo 0 > /sys/kernel/tracing/tracing_on
echo function_graph > /sys/kernel/tracing/current_tracer
echo ksys_write > /sys/kernel/tracing/set_graph_function
echo > /sys/kernel/tracing/trace
/bin/busybox --install -s /bin
mount -t devtmpfs dev /dev 2>/dev/null
echo BUSYBOX_BOOT_OK
echo 1 > /sys/kernel/tracing/tracing_on
busybox sh -c 'echo EBPFOS | cat; cat /hello'
echo 0 > /sys/kernel/tracing/tracing_on
echo BUSYBOX_TEST_DONE
echo 0 > /proc/sys/kernel/printk
echo TRACE_STATS_BEGIN
for stat in /sys/kernel/tracing/per_cpu/cpu*/stats; do
    echo "TRACE_STATS_FILE $stat"
    cat "$stat"
done
echo TRACE_STATS_END
echo TRACE_DATA_BEGIN
cat /sys/kernel/tracing/trace | gzip -1 | base64
echo TRACE_DATA_END
reboot -f
INIT
chmod +x "$run/rootfs/init"
test -e "$run/rootfs/dev/console" || mknod "$run/rootfs/dev/console" c 5 1
test -e "$run/rootfs/dev/null" || mknod "$run/rootfs/dev/null" c 1 3
(cd "$run/rootfs" && find . -print | cpio -o -H newc 2> "$run/cpio.log" | gzip -1 > "$run/initramfs.cpio.gz")
sha256sum "$image" > "$run/image.sha256"
set +e
python3 "$root/tools/kvm_guest/__init__.py" --timeout 900 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m "${UNIFIED_GUEST_MEMORY:-3G}" \
    -nographic -no-reboot -kernel "$image" -initrd "$run/initramfs.cpio.gz" \
    -append "console=ttyS0 panic=-1 quiet nokaslr trace_buf_size=32M" \
    > "$run/console.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$run/qemu-exit.txt"
grep -q '^EBPFOS' "$run/console.log"
grep -q '^hello from the initramfs' "$run/console.log"
grep -q '^TRACE_DATA_END' "$run/console.log"
python3 - "$run" <<'PY'
import base64
import gzip
from pathlib import Path
import re
import sys

raw = Path(sys.argv[1])
console = (raw / "console.log").read_text(errors="replace")
match = re.search(r"TRACE_DATA_BEGIN\s+([A-Za-z0-9+/=\s]+?)\s+TRACE_DATA_END", console)
if not match:
    raise SystemExit("incomplete graph payload")
trace = gzip.decompress(base64.b64decode("".join(match[1].split()), validate=True))
(raw / "trace.txt").write_bytes(trace)
for name in (b"# tracer: function_graph", b"ksys_write()", b"vfs_write()",
             b"anon_pipe_write()"):
    if name not in trace:
        raise SystemExit(f"missing graph function: {name!r}")
for label in ("overrun", "commit overrun", "dropped events"):
    values = re.findall(rf"^{label}: (\d+)$", console, re.MULTILINE)
    if len(values) != 4 or any(int(value) for value in values):
        raise SystemExit(f"trace loss in {label}: {values}")
PY
echo "BUSYBOX_GRAPH_PASS $run"
