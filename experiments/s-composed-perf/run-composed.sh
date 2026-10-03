#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?kernel with generated benchmark and route required}")
provider=$(realpath "${2:?real-argument provider object required}")
direct=$(realpath "${3:?timed source-direct object required}")
symbol=${4:?benchmark symbol required}
run=${5:?raw output directory required}
build=$root/.build/tools/s-composed-call
mkdir -p "$build" "$run"
run=$(cd "$run" && pwd)
fs=$build/rootfs
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys" "$fs/tmp"
gcc -O2 -Wall -Wextra -I "$root/kernel/tools/lib" "$root/experiments/s-composed-perf/measure.c" \
  -o "$fs/measure" -l:libbpf.so.1 -lelf -lz > "$run/driver-build.log" 2>&1
gcc -O2 -Wall -Wextra -D__EXPORTED_HEADERS__ -I "$root/kernel/tools/lib" -I "$root/kernel/include/uapi" \
  "$root/experiments/s-composed-perf/publish-run.c" -o "$fs/publish-run" \
  -l:libbpf.so.1 -lelf -lz > "$run/publisher-build.log" 2>&1
cp /usr/bin/busybox "$fs/bin/busybox"
ln -sf busybox "$fs/bin/sh"
ldd "$fs/measure" "$fs/publish-run" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\// && $1 !~ /:$/) print $1}' | sort -u |
while read -r lib; do
  mkdir -p "$fs$(dirname "$lib")"
  cp -L "$lib" "$fs$lib"
done
mkdir -p "$fs/providers"
rm -f "$fs/providers/"*.o
if [ -d "$provider" ]; then
  cp "$provider/"*.o "$fs/providers/"
else
  cp "$provider" "$fs/providers/$symbol.o"
fi
for object in "$fs/providers/"*.o; do basename "$object" .o; done > "$fs/compiled-set"
cp "$direct" "$fs/source-direct.o"
printf '%s\n' "$symbol" > "$fs/symbol"
printf '%s\n' 'hello from the initramfs' > "$fs/hello"
# Inputs are benchmark configuration, not hand-written target code.
printf '%s\n' "${S_CALL_ARGS:-1 128 64}" > "$fs/call-args"
printf '%s\n' "${S_DIRECT_CALLS:-32}" > "$fs/direct-calls"
cat > "$fs/composed.sh" <<'COMPOSED'
#!/bin/sh
set -e
symbol=$(cat /symbol)
args=$(cat /call-args)
echo "S_CLOCKSOURCE phase=composed source=$(cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
for name in $(cat /compiled-set); do /publish-run --stats "$name" before_kernel; done
/measure --kernel-call redirected 1024 0 $args
for name in $(cat /compiled-set); do /publish-run --stats "$name" after_kernel; done
for name in $(cat /compiled-set); do /publish-run --stats "$name" before_busybox; done
/measure --busybox composed
for name in $(cat /compiled-set); do /publish-run --stats "$name" after_busybox; done
COMPOSED
chmod +x "$fs/composed.sh"
cat > "$fs/init" <<'INIT'
#!/bin/busybox sh
export PATH=/bin
busybox mount -t devtmpfs devtmpfs /dev
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t tracefs tracefs /sys/kernel/tracing
echo "S_DIRECT_FTRACE requested=$(cat /sys/module/function_route/parameters/direct_calls 2>/dev/null)"
busybox --install -s /bin
uname -a
# Let the kernel's normal TSC calibration finish before comparing groups.
busybox sleep 2
args=$(cat /call-args)
symbol=$(cat /symbol)
echo "S_CALL_TARGET=$symbol args=$args"
echo "S_CLOCKSOURCE phase=native source=$(cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
/measure --kernel-call native_kernel 1024 0 $args
echo "S_NATIVE_CALL_RC=$?"
/measure --source-direct /source-direct.o $(cat /direct-calls) $args
echo "S_DIRECT_CALL_RC=$?"
echo "S_CLOCKSOURCE phase=after_direct source=$(cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
/measure --busybox native
echo "S_NATIVE_BUSYBOX_RC=$?"
/publish-run /providers --set /bin/sh /composed.sh
echo "S_COMPOSED_RC=$?"
cat > /fallback.sh <<'FALLBACK'
#!/bin/sh
set -e
args=$(cat /call-args)
# Exercise coexistence with the stock function tracer and fallback recursion.
echo function > /sys/kernel/tracing/current_tracer
echo 1 > /sys/kernel/tracing/tracing_on
/measure --kernel-call native_fallback 1024 0 $args
/measure --busybox native_fallback
echo 0 > /sys/kernel/tracing/tracing_on
echo nop > /sys/kernel/tracing/current_tracer
FALLBACK
chmod +x /fallback.sh
S_FORCE_NATIVE_FALLBACK=1 /publish-run /providers --set /bin/sh /fallback.sh
echo "S_FALLBACK_RC=$?"
/measure --kernel-call native_after_drain 1024 0 $args
echo "S_DRAIN_CALL_RC=$?"
/measure --busybox native_after_drain
echo "S_DRAIN_BUSYBOX_RC=$?"
echo "S_CLOCKSOURCE phase=drained source=$(cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
echo S_CLOCK_DIAGNOSTIC_BEGIN
dmesg | grep -iE 'clocksource|tsc.*(unstable|calibrat|reliable)|refined-jiffies'
echo S_CLOCK_DIAGNOSTIC_END
echo S_COMPOSED_DONE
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
cp "$fs/compiled-set" "$run/compiled-set.txt"
cp "$fs/call-args" "$run/call-args.txt"
printf '%s\n' "${S_KERNEL_APPEND:-}" > "$run/kernel-append.txt"
set +e
timeout 240 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 3G \
  -kernel "$image" -initrd "$build/initramfs.cpio.gz" -nographic -no-reboot \
  -append "console=ttyS0 panic=-1 quiet nokaslr ${S_KERNEL_APPEND:-}" > "$run/console.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$run/qemu-exit.txt"
test "$rc" -eq 0
python3 - "$run" <<'PY'
from pathlib import Path
import re, sys
console = (Path(sys.argv[1])/'console.log').read_text()
for kind in ('NATIVE_CALL', 'DIRECT_CALL', 'NATIVE_BUSYBOX', 'COMPOSED', 'FALLBACK', 'DRAIN_CALL', 'DRAIN_BUSYBOX'):
    if not re.search(rf'^S_{kind}_RC=0$', console, re.M):
        raise SystemExit(f'{kind} failed')
checksums = set()
full_results = re.findall(r'^S_KERNEL_SAMPLE .* calls=(\d+) .* checksum=(\d+) result=(\d+)', console, re.M)
if full_results:
    for calls, checksum, result in full_results:
        calls, checksum, result = int(calls), int(checksum), int(result)
        if (result * calls) & ((1 << 64) - 1) != checksum:
            raise SystemExit(f'nonconstant full-width result: {result}/{checksum}/{calls}')
        checksums.add(result)
else:
    for calls, checksum in re.findall(r'^S_KERNEL_SAMPLE .* calls=(\d+) .* checksum=(\d+)', console, re.M):
        calls, checksum = int(calls), int(checksum)
        if checksum % calls:
            raise SystemExit(f'nonconstant scalar return: {checksum}/{calls}')
        checksums.add(checksum // calls)
if len(checksums) != 1:
    raise SystemExit(f'native/direct/redirected scalar divergence: {checksums}')
stats = {}
for phase, compiled, fallback in re.findall(r'^S_ROUTE_STATS phase=(\w+) .* compiled=(\d+) fallback=(\d+)', console, re.M):
    old = stats.get(phase, (0, 0))
    stats[phase] = (old[0] + int(compiled), old[1] + int(fallback))
for begin, end in [('before_kernel','after_kernel'), ('before_busybox','after_busybox')]:
    if stats[end][0] <= stats[begin][0]:
        raise SystemExit(f'no successful substitutions during {begin}..{end}: {stats}')
    if stats[end][1] != stats[begin][1]:
        print(f'S_ROUTE_FALLBACKS window={begin}..{end} count={stats[end][1]-stats[begin][1]}')
print('S_COMPOSED_KVM_PASS', sys.argv[1], 'checksum=', next(iter(checksums)), 'route=', stats)
PY
