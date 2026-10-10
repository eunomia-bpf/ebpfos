# Shared data did not remove load-dependent argument costs

Different data maps were not necessary for argument-order timing variation.
The shared-map run kept all repeated recurrence bodies byte-identical, while
loaded entry/dispatch code and measured argument rankings still varied.

The [shared-map prototype](../../experiments/proto/bpf-private-continuation-shared-map-loads/README.md)
repeats eight groups of pointer-first/last size-4/16 steps and empty from one
small ELF. The first object creates data; the next 39 use libbpf's normal
`bpf_map__reuse_fd`. Actual kernel map IDs show all objects use ID 3 (array,
4-byte key, 6,448-byte value, one entry). All 32 real programs reference only
that map; empties reference none. Native code/data stay fixed. Thirty-one
trials rotate groups and use forward/reversed window schedules, four warmups
and 64 timed repetitions. Only the cheap 255-record hot-0 forward walk is timed.

BPF size-4 last-minus-first medians span −276.9 to +394.7 cycles per invocation.
All sixteen middle halves exclude zero: six positive and ten negative. Size-16
medians span −694.4 to +490.2, with six positive, eight negative and two
zero-containing middle halves. Reversing windows preserves median signs for
both sizes in every group. Relative to group 0 within trial, 18/28 BPF changes
in argument contrast exclude zero (medians −932.3 to +550.3), versus one of
28 native comparisons. Per-form load costs exclude zero in 49/56 BPF and 1/56
native middle halves. These are descriptive quartiles, not confidence intervals.

All forty loads admit with unchanged stock counters: size 4/16 processed work
62,540/112,798, total states 3,202/4,675 and peak states 264/374. Each real load
has 712 slots and JIT bytes 4,119/4,120. Among non-reference copies, all 224
recurrence functions, seven empties and one step are byte-identical to load 0;
83 other real functions differ. Entry/step/record addresses differ across
groups. The recurrence code equality removes one observed code difference,
not the caller/dispatch placement or its physical execution context.

Hardware perf cycles include user/kernel, exclude hypervisor and show no
multiplexing. TSC ticks remain separate and the empty clocksource read supplies
no identity. Same-kind controls cancel in argument contrasts; residual entry,
map, state and measurement costs remain. Code placement, predecessors, warming,
load timing and host scheduling do not isolate one CPU mechanism. The preceding
[separate-map guest](px2-repeated-loads-change-argument-cost.md) also changed
actual placement and harness code; its timing differences cannot be attributed
solely to map sharing.

All 8,192 native and 8,192 BPF single-invocation final checks match, as do 3,968
timed final snapshots after 253,952 invocations. Intermediate repetitions are
not individually checked. Twenty-four adjacent CSVs (475,110 bytes) retain
all windows/outliers and key map/code data; compressed raw remains at
`results/proto-bpf-private-continuation-shared-map-loads-20261010/`.

Neither equal ELF/counters/sizes nor a shared map selects a general argument
layout. Two timing phases with the same loaded code/map would separately test
repetition stability. Final snapshots establish no Linux volatile history,
faults, concurrency, lock/IRQ/RCU safety, independent pointer authority, compiler
rule or WK gain; [Design Performance and Verification](../design.md) retain
those obligations.

Related: [window reversal](px2-window-reversal-does-not-select-argument-order.md),
[performance attribution](performance-attribution.md).
