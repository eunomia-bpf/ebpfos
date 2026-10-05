#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?kernel with generated benchmark and route required}")
provider=$(realpath "${2:?real-argument provider object required}")
direct=${3:?timed source-direct object, or - for BusyBox-only measurements, required}
if [ "$direct" != - ]; then direct=$(realpath "$direct"); fi
symbol=${4:?benchmark symbol required}
run=${5:?raw output directory required}
build=$root/.build/tools/s-composed-call
mkdir -p "$build" "$run"
run=$(cd "$run" && pwd)
fs=$build/rootfs
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys" "$fs/tmp"
libbpf=${COMPOSED_LIBBPF_STATIC:-"$root/.build/libbpf-syscall-probe/build/libbpf.a"}
if [ ! -f "$libbpf" ]; then
  sh "$root/tools/componentizer/whole_kernel/build-libbpf-syscall-probe.sh" \
    "$root/.build/libbpf-syscall-probe" > "$run/libbpf-build.log" 2>&1
fi
gcc -O2 -Wall -Wextra -I "$root/kernel/tools/lib" "$root/experiments/s-composed-perf/measure.c" \
  -o "$fs/measure" "$libbpf" -lelf -lz -lzstd > "$run/driver-build.log" 2>&1
gcc -O2 -Wall -Wextra -D__EXPORTED_HEADERS__ -I "$root/kernel/tools/lib" -I "$root/kernel/include/uapi" \
  "$root/experiments/s-composed-perf/publish-run.c" -o "$fs/publish-run" \
  "$libbpf" -lelf -lz -lzstd > "$run/publisher-build.log" 2>&1
gcc -O2 -Wall -Wextra -Werror -pthread -D__EXPORTED_HEADERS__ \
  -I "$root/kernel/include/uapi" "$root/experiments/s-composed-perf/root-drain.c" \
  -o "$fs/root-drain" > "$run/root-drain-build.log" 2>&1
gcc -O2 -Wall -Wextra -Werror -pthread -D__EXPORTED_HEADERS__ \
  -I "$root/kernel/include/uapi" "$root/experiments/s-composed-perf/scope-drain.c" \
  -o "$fs/scope-drain" > "$run/scope-drain-build.log" 2>&1
cp /usr/bin/busybox "$fs/bin/busybox"
ln -sf busybox "$fs/bin/sh"
ldd "$fs/measure" "$fs/publish-run" "$fs/root-drain" "$fs/scope-drain" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\// && $1 !~ /:$/) print $1}' | sort -u |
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
if [ "$direct" != - ]; then cp "$direct" "$fs/source-direct.o"; fi
printf '%s\n' "$symbol" > "$fs/symbol"
printf '%s\n' 'hello from the initramfs' > "$fs/hello"
# Inputs are benchmark configuration, not hand-written target code.
printf '%s\n' "${S_CALL_ARGS:-1 128 64}" > "$fs/call-args"
printf '%s\n' "${S_DIRECT_CALLS:-32}" > "$fs/direct-calls"
printf '%s\n' "${S_KERNEL_CALLS:-1024}" > "$fs/kernel-calls"
printf '%s\n' "${S_PARALLEL_CALLS:-0}" > "$fs/parallel-calls"
printf '%s\n' "${S_STAGE_PROFILE:-0}" > "$fs/stage-profile"
printf '%s\n' "${S_LIVE_REPLACE:-0}" > "$fs/live-replace"
printf '%s\n' "${S_ROOT_DRAIN:-0}" > "$fs/root-drain-test"
printf '%s\n' "${S_SCOPE_DRAIN:-0}" > "$fs/scope-drain-test"
printf '%s\n' "${S_BUSYBOX_ONLY:-0}" > "$fs/busybox-only"
printf '%s\n' "${S_BUSYBOX_COMMAND:-echo EBPFOS | cat; cat /hello}" > "$fs/busybox-command"
if [ -n "${S_BUSYBOX_EXPECTED_FILE:-}" ]; then
    cp "$S_BUSYBOX_EXPECTED_FILE" "$fs/busybox-expected"
else
    printf '%s\n' EBPFOS 'hello from the initramfs' > "$fs/busybox-expected"
fi
cat > "$fs/composed.sh" <<'COMPOSED'
#!/bin/sh
set -e
symbol=$(cat /symbol)
args=$(cat /call-args)
calls=$(cat /kernel-calls)
echo "S_CLOCKSOURCE phase=composed source=$(cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
echo S_ENTRY_PATCHES_BEGIN
cat /sys/kernel/tracing/enabled_functions
echo S_ENTRY_PATCHES_END
if [ "$(cat /busybox-only)" != 1 ]; then
    for name in $(cat /compiled-set); do /publish-run --stats "$name" before_kernel; done
    mode=redirected
    case "$(cat /sys/module/function_route/parameters/own_entry 2>/dev/null)" in
        Y|1) mode=entry_jump ;;
    esac
    /measure --kernel-call "$mode" "$calls" 0 $args
    if [ "$(cat /stage-profile)" = 1 ]; then
        /measure --kernel-call "stages_$mode" "$calls" 0 $args
    fi
    for name in $(cat /compiled-set); do /publish-run --stats "$name" after_kernel; done
fi
for name in $(cat /compiled-set); do /publish-run --stats "$name" before_busybox; done
/measure --busybox composed
for name in $(cat /compiled-set); do /publish-run --stats "$name" after_busybox; done
if [ "$(cat /root-drain-test)" = 1 ]; then
    /root-drain 0x535045524648414e 0x5350455246524f4c "$symbol" $args
fi
if [ "$(cat /scope-drain-test)" = 1 ]; then
    /scope-drain "$symbol" $args
fi
if [ "$(cat /parallel-calls)" = 1 ] && [ "$(cat /busybox-only)" != 1 ]; then
    for name in $(cat /compiled-set); do /publish-run --stats "$name" before_parallel; done
    sync=/tmp/s-bench-start
    mkdir "$sync"
    pids=
    for cpu in 0 1 2 3; do
        S_BENCH_SYNC=$sync S_BENCH_CPU=$cpu /measure --kernel-call redirected_cpu$cpu 1024 0 $args \
            > /tmp/parallel-$cpu.log 2>&1 &
        pids="$pids $!"
    done
    # Release only once every pinned process has opened its call device.
    for cpu in 0 1 2 3; do
        while [ ! -f "$sync/ready-$cpu" ]; do
            for pid in $pids; do kill -0 "$pid" || exit 1; done
            usleep 1000
        done
    done
    touch "$sync/go"
    for pid in $pids; do wait "$pid"; done
    for cpu in 0 1 2 3; do cat /tmp/parallel-$cpu.log; done
    for name in $(cat /compiled-set); do /publish-run --stats "$name" after_parallel; done
fi
COMPOSED
chmod +x "$fs/composed.sh"
cat > "$fs/init" <<'INIT'
#!/bin/busybox sh
export PATH=/bin
export S_BUSYBOX_COMMAND="$(/bin/busybox cat /busybox-command)"
export S_BUSYBOX_EXPECTED_FILE=/busybox-expected
busybox mount -t devtmpfs devtmpfs /dev
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t tracefs tracefs /sys/kernel/tracing
echo "S_DIRECT_FTRACE requested=$(cat /sys/module/function_route/parameters/direct_calls 2>/dev/null)"
echo "S_OWN_ENTRY requested=$(cat /sys/module/function_route/parameters/own_entry 2>/dev/null)"
echo "S_BINDING_REFS requested=$(cat /sys/module/kernel/parameters/s_binding_refs 2>/dev/null)"
echo "S_ROOT_LOOKUP requested=$(cat /sys/module/kernel/parameters/s_root_lookup 2>/dev/null)"
echo "S_ZERO_SCOPE requested=$(cat /sys/module/kernel/parameters/s_zero_scope 2>/dev/null)"
echo "S_GATE_MB requested=$(cat /sys/module/kernel/parameters/s_gate_mb 2>/dev/null)"
echo "S_ROOT_COUNT requested=$(cat /sys/module/kernel/parameters/s_root_count 2>/dev/null)"
echo "S_OUTLINE_SCOPE requested=$(cat /sys/module/kernel/parameters/s_outline_scope 2>/dev/null)"
echo "S_RUNTIME_SELECT requested=$(cat /sys/module/kernel/parameters/s_runtime_select 2>/dev/null)"
echo "S_FRONT_COUNT requested=$(cat /sys/module/kernel/parameters/s_front_count 2>/dev/null)"
echo "S_ALL_SCOPE_FIELDS requested=$(cat /sys/module/kernel/parameters/s_all_scope_fields 2>/dev/null)"
echo "S_BORROWED_LEASE_PROBE requested=$(cat /sys/module/kernel/parameters/s_borrowed_lease_probe 2>/dev/null)"
echo "S_NESTED_ROOT requested=$(cat /sys/module/kernel/parameters/s_nested_root 2>/dev/null)"
echo "S_OUTLINE_IRQ requested=$(cat /sys/module/kernel/parameters/s_outline_irq 2>/dev/null)"
busybox --install -s /bin
uname -a
# Read-only native text observations from the profiling fixture.
dmesg | grep S_PROBE_SITE || true
# Let the kernel's normal TSC calibration finish before comparing groups.
busybox sleep 2
# A fixed delay was insufficient on two observed guests: tsc-early changed
# to tsc between phases. Wait for the explicitly requested source instead.
requested_clock=
for option in $(cat /proc/cmdline); do
    case "$option" in clocksource=*) requested_clock=${option#clocksource=} ;; esac
done
if [ -n "$requested_clock" ]; then
    seconds=0
    while [ "$(cat /sys/devices/system/clocksource/clocksource0/current_clocksource)" != "$requested_clock" ]; do
        if [ "$seconds" -ge 30 ]; then
            echo "S_CLOCKSOURCE_TIMEOUT requested=$requested_clock"
            reboot -f
            exit 1
        fi
        busybox sleep 1
        seconds=$((seconds + 1))
    done
    echo "S_CLOCKSOURCE_READY requested=$requested_clock waited_seconds=$seconds"
fi
args=$(cat /call-args)
calls=$(cat /kernel-calls)
symbol=$(cat /symbol)
echo "S_CALL_TARGET=$symbol args=$args"
echo "S_CLOCKSOURCE phase=native source=$(cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
if [ "$(cat /busybox-only)" != 1 ]; then
    /measure --kernel-call native_kernel "$calls" 0 $args
    echo "S_NATIVE_CALL_RC=$?"
    /measure --source-direct /source-direct.o $(cat /direct-calls) $args
    echo "S_DIRECT_CALL_RC=$?"
fi
echo "S_CLOCKSOURCE phase=after_direct source=$(cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
/measure --busybox native
echo "S_NATIVE_BUSYBOX_RC=$?"
if [ "$(cat /live-replace)" = 1 ]; then
    S_REPLACE_SYNC=/tmp/s-bench-start/go /publish-run /providers --set /bin/sh /composed.sh
else
    /publish-run /providers --set /bin/sh /composed.sh
fi
echo "S_COMPOSED_RC=$?"
cat > /fallback.sh <<'FALLBACK'
#!/bin/sh
set -e
args=$(cat /call-args)
calls=$(cat /kernel-calls)
# Exercise coexistence with the stock function tracer and fallback recursion.
echo function > /sys/kernel/tracing/current_tracer
echo 1 > /sys/kernel/tracing/tracing_on
if [ "$(cat /busybox-only)" != 1 ]; then
    /measure --kernel-call native_fallback "$calls" 0 $args
fi
/measure --busybox native_fallback
echo 0 > /sys/kernel/tracing/tracing_on
echo nop > /sys/kernel/tracing/current_tracer
FALLBACK
chmod +x /fallback.sh
S_FORCE_NATIVE_FALLBACK=1 /publish-run /providers --set /bin/sh /fallback.sh
echo "S_FALLBACK_RC=$?"
if [ "$(cat /busybox-only)" != 1 ]; then
    /measure --kernel-call native_after_drain "$calls" 0 $args
    echo "S_DRAIN_CALL_RC=$?"
fi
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
sha256sum "$libbpf" > "$run/libbpf.sha256"
git -C "$root" rev-parse HEAD > "$run/revision.txt"
cp "$fs/compiled-set" "$run/compiled-set.txt"
cp "$fs/call-args" "$run/call-args.txt"
cp "$fs/kernel-calls" "$run/kernel-calls.txt"
cp "$fs/parallel-calls" "$run/parallel-calls.txt"
cp "$fs/busybox-only" "$run/busybox-only.txt"
cp "$fs/busybox-command" "$run/busybox-command.txt"
cp "$fs/busybox-expected" "$run/busybox-expected.txt"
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
run = Path(sys.argv[1])
console = (run/'console.log').read_text()
clocks = set(re.findall(r'^S_CLOCKSOURCE phase=\w+ source=(\S+)', console, re.M))
if len(clocks) != 1:
    raise SystemExit(f'clocksource changed during measurement: {clocks}')
busybox_only = (run/'busybox-only.txt').read_text().strip() == '1'
kinds = ['NATIVE_BUSYBOX', 'COMPOSED', 'FALLBACK', 'DRAIN_BUSYBOX']
if not busybox_only: kinds += ['NATIVE_CALL', 'DIRECT_CALL', 'DRAIN_CALL']
for kind in kinds:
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
if not busybox_only and len(checksums) != 1:
    raise SystemExit(f'native/direct/redirected scalar divergence: {checksums}')
stats = {}
for phase, compiled, fallback in re.findall(r'^S_ROUTE_STATS phase=(\w+) .* compiled=(\d+) fallback=(\d+)', console, re.M):
    old = stats.get(phase, (0, 0))
    stats[phase] = (old[0] + int(compiled), old[1] + int(fallback))
windows = [('before_busybox','after_busybox')]
if not busybox_only: windows.insert(0, ('before_kernel','after_kernel'))
for begin, end in windows:
    if stats[end][0] <= stats[begin][0]:
        raise SystemExit(f'no successful substitutions during {begin}..{end}: {stats}')
    if stats[end][1] != stats[begin][1]:
        print(f'S_ROUTE_FALLBACKS window={begin}..{end} count={stats[end][1]-stats[begin][1]}')
print('S_COMPOSED_KVM_PASS', sys.argv[1], 'checksum=',
      'unmeasured' if busybox_only else next(iter(checksums)), 'route=', stats)
PY
python3 "$root/experiments/s-composed-perf/summarize-composed.py" \
  "$run" --report "$run/perf.md"
