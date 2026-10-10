# Retained BPF loads can preserve rankings across timing phases

Repeating a timing phase without reloading code separates one source of
variation from load-dependent effects, but persistent sampled rankings still
do not select a universal compiler argument order or isolate a CPU cause.

## What happened

On 2026-10-10 [013e57ad](https://github.com/eunomia-bpf/ebpfos/commit/013e57ada4835e999c3cd8cb682587059e5633d7)
published the following LLVM 18.1.3/BPF v3 control on one-vCPU/4-GiB canonical
Linux 7.1.8 #10 KVM, AMD EPYC 7R12, with unchanged stock limits and JIT.

The [two-phase prototype](../../experiments/proto/bpf-private-continuation-timing-phases/README.md)
kept forty stock-loaded programs and one data map alive through two sweeps of
31 trials, using pointer-first/last private continuation steps at sizes 4/16.
Each sweep rotated eight groups and both window orders. Hardware task cycles
included user/kernel, with empty controls and separate TSC ticks.

All 32 BPF group/order/size median last-minus-first signs persisted between
phases, while groups continued to disagree about argument order. Three of
64 phase/group/order/size middle halves contained zero. Phase changes in the
argument contrast contained zero in 31/32 middle halves; the exception was
group 7 reversed size 4, +20.7 [6.8, 40.5] cycles per 255-record invocation,
without a sign flip. All 64 per-form BPF phase-change middle halves contained
zero. These quartiles describe these samples; they are not confidence
intervals or evidence of universal stability.

## Root cause

Fixed native code/data did not show the same median-sign stability: seven of
32 argument comparisons flipped between phases; three contrast-change and
two per-form phase-change middle halves excluded zero. Native group labels
refer to different timing slots, not different code or data. A retained-load
control can expose temporal effects without another BPF load, even when the
BPF rankings mostly persist. Fixed phase precedence does not separate elapsed
time, warming, predecessors or host scheduling.

[Phase contrasts](../../experiments/proto/bpf-private-continuation-timing-phases/paired-phase-change.csv),
[per-form phase changes](../../experiments/proto/bpf-private-continuation-timing-phases/phase-cycles.csv),
[all argument contrasts](../../experiments/proto/bpf-private-continuation-timing-phases/paired-cycles.csv)
and [all windows](../../experiments/proto/bpf-private-continuation-timing-phases/samples.csv)
retain the measurements and outliers. Forty loads admitted, 8,192 native and
8,192 BPF initial checks matched, and all 7,936 timed final snapshots matched.
Stock verifier counters and code sizes stayed paired equal; different copies
still had different entry/step/dispatch placement and some different JIT bytes.
No compiler-wide argument winner or WK admission improvement follows. The
measurement includes entry, map, private-state and timer costs, and establishes
no Linux volatile-history, fault, concurrency or field-authority proof.

Raw: `results/proto-bpf-private-continuation-timing-phases-20261010/`, covered by
the linked analysis and 26 adjacent CSVs totaling 857,987 bytes. One real KVM
run; no whole-image batch, product change or canonical artifact copy.

The [saved preparation assessment](../history/data/proto-bpf-private-continuation-timing-phases-20261010.md)
predates the completed producer interpretation. Its pending-ranking statement
remains an earlier snapshot, not a contrary executed result or another run.

## Options and trade-offs

These choices are inferred from the [two-phase recipe](../../experiments/proto/bpf-private-continuation-timing-phases/README.md).
Reloading between phases changes code/map placement along with elapsed time.
Keeping descriptors and one map alive costs resident memory and excludes that
reload difference. Fixed phase precedence is simple and still mixes warming,
predecessors and scheduling; further order controls cost additional runs and
remain future work at this source boundary. Choosing one argument layout from
stable signs in one guest ignores that its retained groups disagree. Source
fixtures and stock rules remain unchanged, fitting [Design P3/P4/P6 and Measurement](../design.md).
Measured windows include entry/filter, map/state and timer work, not isolated
calls. More repetitions supply observations, not a general stability proof.

## Decision and rule location

The [C++ harness](../../experiments/proto/bpf-private-continuation-timing-phases/bench.cpp)
owns descriptor lifetime, shared data and schedules; the report/CSVs own these
bounded cycle results. [Design Performance and Measurement](../design.md) owns
actual Linux/native comparisons. No compiler-wide argument choice, independent
pointer contract or whole-image admission gain follows.

## Notice it early

Keep code/map descriptors alive across phases and record that no reload occurred.
Compare argument contrasts and per-form costs separately, including fixed native
timing slots. Retain sign changes and every quartile/outlier. Check final-state
agreement without treating unobserved intermediate replays as tested histories.

## Related lessons

[Shared-map loads](px2-resident-jit-timing-spread.md#px2-shared-data-does-not-remove-load-variation),
[repeated loads](px2-resident-jit-timing-spread.md#px2-repeated-loads-change-argument-cost),
[performance attribution](performance-attribution.md).
