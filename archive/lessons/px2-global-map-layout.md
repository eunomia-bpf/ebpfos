# Separate globals did not form the assumed userspace structure

A set of separately declared globals does not promise a userspace aggregate layout. Matching the total data-map size can leave every field access wrong.

## What happened

On 2026-10-10 [ed0c0215](https://github.com/eunomia-bpf/ebpfos/commit/ed0c0215) retained the live-value control’s first stock KVM setup: ten entries loaded, then the first result check failed. The harness assumed values/touched/result order; emitted ELF placed touched at 0, values at 8 and result at 136 in the same 144-byte map. Raw failure: `results/proto-call-live-values-20261010/`. A [shared C structure](../../experiments/proto/archive/performance/call-live-values/shared.h) corrected fixture/harness layout; all 1,010 final sums passed in `results/proto-call-live-values-shared-20261010/`. See [the report](../../experiments/proto/archive/performance/call-live-values/analysis.md). This was no compiler/verifier rejection or completed initial timing run.

## Root cause

The harness substituted declaration order for the emitted section layout. Equal size established extent, not offsets.

## Options and trade-offs

Reading actual ELF/BTF symbol offsets preserves independent source globals with metadata effort. A shared declared structure is simpler for this synthetic fixture and makes its ABI explicit, but regrouping arbitrary kernel globals would need a semantics argument. Guessing offsets is wrong. Both faithful choices leave stock verification unchanged and support P4; setup success adds no performance credit.

## Decision and rule location

The prototype uses a shared header. [Design Compilation](../../docs/design.md) owns actual source layouts and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failed setup.

## Notice it early

Inspect symbol offsets as well as map size; test one known value in each field before collecting timing.

## Related lessons

[btf storage extent](btf-storage-extent.md), [workload oracle boundaries](workload-oracle-boundaries.md), [configured btf layout cohort](configured-btf-layout-cohort.md).


## A WK fixture allocation had no BTF DATASEC, 2026-10-11

The [atomic-OR prototype](../experiments/proto/atomic-or-retry-collapse/analysis.md)
reencounters the distinction between the emitted allocation and assumed
metadata. The saved WK driver emits one internal `__wk_arg_0` byte array,
with no global debug metadata; libbpf creates its .bss map, while lookup of
a .bss BTF DATASEC fails. Both first helpers exit 6 after load and before
invocation. This is a fixture discovery failure, not absent function BTF
or a verifier rejection.

For this sole-allocation diagnostic, its actual map size supplies the full
32/256-byte buffer and its atomic field is at offset eight, as the source
GEP and emitted accesses establish. Subsequent L1 comparisons verify every
updated word and unchanged neighboring byte. This choice is confined to
the known single allocation; it does not justify guessing offsets for
multiple independent globals or arbitrary kernel objects. Source/ELF/BTF
layout and actual map allocation are distinct pieces of evidence. Raw
`results/proto-atomic-or-retry-collapse-20261011/` and the adjacent
[attempt extract](../experiments/proto/atomic-or-retry-collapse/attempts.csv)
retain the initial failure and later configured-API failures separately.

## RT's separately linked component globals, 2026-10-12

The [RT direct-call publication](../archive/experiments/rt-component-runtime/direct-analysis.md)
combines a provider's 32-byte observation and a caller's 32-byte observation
in one 64-byte `.bss` map. The caller variable is at BTF DATASEC offset 32;
a map-size-only overlay would read the provider's state instead. The observer
reads the actual variable offset and extent before copying the caller's
complete state. Separate original-Linux and compiled KVM guests match all
16,384 returns, call counts and six sample fields. No source global is
regrouped or arbitrary map offset inferred from declaration order.

## Unused seek branches retained unrelated map data, 2026-10-14

The [SEEK_DATA latch prototype](../experiments/proto/archive/loops/devkmsg-latch-verified-steps/analysis.md)
folds a known whence=3 call site in both native and BPF, leaving the offset
variable. In `results/proto-devkmsg-latch-20261014-02/`, all 330 native calls
pass and the step independently verifies, but the controller cannot find its
46,144-byte fixture: unused `prb` still retains ringbuffer data and the old
latch global, making `.bss` 177,240 bytes. It exits 4 before any BPF case.
This is a map discovery failure, not an admission failure.

The closed fixture internalizes unreferenced globals after constant folding
and applies GlobalDCE to the scoped and generated modules. It removes only
data unreachable in that call context, then matches 330 originals/660 compiled
comparisons and every pending/final byte in
`results/proto-devkmsg-latch-20261014-03/`, zero errors. Native cases and complete
traces equal the earlier pair. Live globals used by other kernel code cannot
be deleted on this basis; a component containing multiple live allocations
needs their actual ELF/BTF offsets and extents. A controller's assumed C
structure must describe the emitted allocation, not the original source's
unrelated data. No verifier or budget change is involved.
