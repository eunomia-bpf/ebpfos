#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Negative diagnostics, separate from the good composed-set oracle.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?kernel image required}")
providers=$(realpath "${2:?matching good provider set required}")
result=$(realpath -m "${3:?raw output required}")
work=$root/.build/tools/s-scope-flags
mkdir -p "$work/providers" "$result"
cp "$providers/"*.o "$work/providers/"
# Select two interface classes, not function bodies: a full-width result and
# a complete-word writeback contract. Other matching-image symbols can be
# supplied to exercise the same generic fixtures.
full=${S_SCOPE_FULL_SYMBOL:-__x64_sys_rseq}
words=${S_SCOPE_WRITEBACK_SYMBOL:-set_normalized_timespec64}
test -f "$work/providers/$full.o"
test -f "$work/providers/$words.o"
clang -target bpf -O2 -g -DOUTPUT_PRESENT=0 \
    -c "$root/experiments/s-composed-perf/scope-incomplete.bpf.c" \
    -o "$work/providers/$full.o" > "$result/full-build.log" 2>&1
clang -target bpf -O2 -g -DOUTPUT_PRESENT=1 \
    -c "$root/experiments/s-composed-perf/scope-incomplete.bpf.c" \
    -o "$work/providers/$words.o" > "$result/words-build.log" 2>&1
S_BUSYBOX_ONLY=1 S_KERNEL_APPEND='clocksource=acpi_pm function_route.own_entry=1' \
S_BUSYBOX_COMMAND="/bin/busybox sh -c 'echo EBPFOS | /bin/busybox cat; /bin/busybox cat /hello'" \
    sh "$root/experiments/s-composed-perf/run-composed.sh" "$image" \
    "$work/providers" - __accumulate_pelt_segments "$result/guest" \
    > "$result/driver.log" 2>&1
python3 - "$result/guest/console.log" "$full" "$words" <<'PY'
from pathlib import Path
import re, sys
console = Path(sys.argv[1]).read_text()
stats = {}
for phase, symbol, compiled, fallback in re.findall(
        r'S_ROUTE_STATS phase=(before_busybox|after_busybox) symbol=(\S+) compiled=(\d+) fallback=(\d+)', console):
    stats.setdefault(phase, {})[symbol] = (int(compiled), int(fallback))
for symbol in sys.argv[2:]:
    before, after = stats['before_busybox'][symbol], stats['after_busybox'][symbol]
    compiled, fallback = after[0]-before[0], after[1]-before[1]
    if compiled or fallback <= 0:
        raise SystemExit(f'S_SCOPE_FLAGS_FAIL {symbol}: compiled={compiled} fallback={fallback}')
    print(f'S_SCOPE_FLAGS_PASS symbol={symbol} compiled=0 fallback={fallback} output_identical=1')
PY
