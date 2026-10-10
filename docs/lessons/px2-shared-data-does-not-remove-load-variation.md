# Shared data did not remove load-dependent argument costs

Different data maps were not necessary for argument-order timing variation.
The shared-map run kept all repeated recurrence bodies byte-identical, while
loaded entry/dispatch code and measured argument rankings still varied.

## What happened

On 2026-10-10 [e339a15c](https://github.com/eunomia-bpf/ebpfos/commit/e339a15c09d8db059b1ca5ed5bff19e2bbfbab42)
published the following control using LLVM 18.1.3/BPF v3, unchanged native C
flags and one-vCPU/4-GiB canonical Linux 7.1.8 #10 KVM on AMD EPYC 7R12.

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

## Root cause

The varying map addresses of separate loads were not necessary for varying
argument costs. The [code/map observations](../../experiments/proto/bpf-private-continuation-shared-map-loads/README.md)
remove that difference while retaining placed entry/dispatch differences.
Assigning the remaining cost to one CPU mechanism would be an inference
unsupported by these controls.

Hardware perf cycles include user/kernel, exclude hypervisor and show no
multiplexing. TSC ticks remain separate and the empty clocksource read supplies
no identity. Same-kind controls cancel in argument contrasts; residual entry,
map, state and measurement costs remain. Code placement, predecessors, warming,
load timing and host scheduling do not isolate one CPU mechanism. The preceding
[separate-map guest](px2-resident-jit-timing-spread.md#px2-repeated-loads-change-argument-cost) also changed
actual placement and harness code; its timing differences cannot be attributed
solely to map sharing.

All 8,192 native and 8,192 BPF single-invocation final checks match, as do 3,968
timed final snapshots after 253,952 invocations. Intermediate repetitions are
not individually checked. Twenty-four adjacent CSVs (475,110 bytes) retain
all windows/outliers and key map/code data; compressed raw remains at
`results/proto-bpf-private-continuation-shared-map-loads-20261010/`.

## Options and trade-offs

These measurement choices are inferred from the [producer](../../experiments/proto/bpf-private-continuation-shared-map-loads/README.md).
Separate maps reproduce the previous loading recipe but vary code and data
placement together. Reusing one actual map adds libbpf/map-ID observations and
controls that difference without editing recurrence code. Retaining multiple
loads costs guest memory and keeps placement confounders; two phases without
reload test temporal repetition separately. Picking a compiler argument order
from one load is cheaper and unsupported by the opposite rankings here.
None changes Linux source, field authority or stock budgets; this fixture's
performance observations establish neither an isolated call price nor a
whole-kernel ratio. [Design Performance, P4 and Measurement](../design.md)
requires those scopes and later actual source/whole-image evidence.

## Decision and rule location

Neither equal ELF/counters/sizes nor a shared map selects a general argument
layout. Two timing phases with the same loaded code/map would separately test
repetition stability. Final snapshots establish no Linux volatile history,
faults, concurrency, lock/IRQ/RCU safety, independent pointer authority, compiler
rule or WK gain; [Design Performance and Verification](../design.md) retain
those obligations.

The [C++ harness](../../experiments/proto/bpf-private-continuation-shared-map-loads/bench.cpp)
owns map reuse, actual resource observations and timing schedules; its report
and adjacent CSVs own this experiment. [Design Measurement](../design.md) owns
runtime comparisons. No product argument-order rule or admission gain is taken.

## Notice it early

Inspect actual map IDs and each program's referenced maps, rather than the ELF
map names alone. Compare placed JIT bytes and addresses along with verifier
work and sizes. Pair arguments within trials, rotate groups and reverse window
order; retain native fixed-code timing slots and all outliers. Separate sampled
quartiles from confidence intervals and final snapshots from full histories.

## Related lessons

[Retained-load timing phases](px2-retained-load-ranking-across-phases.md),
[window reversal](px2-resident-jit-timing-spread.md#px2-window-reversal-does-not-select-argument-order),
[performance attribution](performance-attribution.md).
