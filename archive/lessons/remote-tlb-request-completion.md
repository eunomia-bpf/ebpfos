# A remote invalidation request and its queue lock do not establish completion

The [remote TLB prototype](../../experiments/proto/archive/native-abi/remote-tlb-completion/analysis.md)
separates a page-table store, asynchronous remote dispatch and acknowledgment
of the actual `INVLPG`. An access that already follows the new PTE can also
precede the remote operation; freshness does not identify completion.

## What happened

On 2026-10-10 [b219f2c8](https://github.com/eunomia-bpf/ebpfos/commit/b219f2c8) published the two controls below.

Two four-vCPU KVM runs use the existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image, GCC 13.3/GNU ld 2.42,
PREEMPT_DYNAMIC/PREEMPT_RCU, and Clang 18.1.3 for the C++ controller.
A native fixture keeps both physical pages alive. CPU 0 changes an owned
mapping from A/RW to B/RW while a pinned remote thread holds IRQs disabled.

The first run delivers 384 trials and 768 load/store pairs. All post-request
accesses already follow B, although the callback has not acknowledged.
The tightened setup removes clock calls from the IRQ-disabled wait and adds
a pre-request probe. Of 384 pre-request pairs, 383 still read/write A after
the B PTE is published. All 384 pairs after request return follow B while
acknowledgment is still pending, as do all 384 pairs after acknowledgment.
One pre-request pair already follows B; the source of that eviction or fresh
translation is unestablished. Both runs have zero reported errors/timeouts;
all 768 callbacks actually execute with IRQs disabled in hard interrupt
context and preserve their measured context counters. This is native-only.

At callback entry, all 768 observations show the CSD queue lock cleared and
acknowledgment still pending, before the invalidation instruction executes.
The compiler/controller must not interpret that cleared lock as completion
of the callback's memory effect or as the end of its data lifetime.

## Root cause

[Linux SMP dispatch](../../kernel/kernel/smp.c) handles `CSD_TYPE_ASYNC` by
copying the function and argument, calling `csd_unlock`, then invoking the
callback through `csd_do_func`. The queue lock describes its queue handling;
it does not order the callback's later instruction before another CPU's load
of that flag. The documented API still requires caller serialization of CSD
use. The fixture publishes its own acknowledgment after `INVLPG` and `MFENCE`,
then joins the worker and uses synchronous dispatch before reusing state.

The target's IRQ-disabled probes cannot service the callback themselves.
After request dispatch, they nevertheless observe B. The run captures no
hardware/KVM trace establishing why the old translation disappeared. Inferring
that IPI request submission itself invalidates native translations would exceed
this evidence. The first and second carriers differ in two ways, so their
comparison does not isolate the effect of removing clock calls either.

## Options and trade-offs

Treating a cleared dispatch lock as completion avoids extra coordination and is contradicted by all 768 callback-entry observations. An acknowledgment published after the actual source operation can order completion, but requires memory-order, lifetime and progress reasoning; the fixture uses `INVLPG` followed by `MFENCE` before publication. Synchronous dispatch can supply a join with more waiting; using it for an intentionally asynchronous source operation would change scheduling. Keeping old pages allocated avoids a reclamation hazard here and leaves real reclamation untested. Hardware/KVM tracing could explain early freshness at added measurement effort; it was not run. Faithful local/remote effects fit [Design P4/P8](../../docs/design.md), leave the stock verifier unchanged, and have no measured compiled performance or admission result.

## Decision and rule location

[Design P4/P8](../../docs/design.md) requires faithful page-table and machine-operation
ordering. Publishing a new PTE, completing local invalidation and obtaining
remote completion are distinct source effects. A completed store through the
old mapping can remain in the old physical page before remote dispatch; that
page cannot be treated as untouched merely because the current PTE names B.
Neither a cleared queue flag nor one fresh access substitutes for the source's
completion protocol. No additional product gate or verifier rule follows from
this native control. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the safety/evidence rules.

Both pages remain allocated throughout; no reuse or reclamation race is run.
This bounded result is not a reclamation proof, a measurement of hardware
stores still buffered at invalidation, or an implementation of a compiled
shootdown. No instruction cost is measured. A useful next control is the
minimum ordering needed before completion publication after old-page stores.

## Notice it early

Measure callback entry, actual invalidation and completion publication separately. Hold target IRQs disabled, distinguish old/new physical-page patterns, and sample the queue lock before the instruction. A fresh target access cannot identify the cause or certify the outstanding callback's lifetime. The two cited controls retain old-page effects and an explicit acknowledgment without reusing either page.

Raw: `results/px3-remote-tlb-completion-20261010-01/` and
`results/px3-remote-tlb-completion-20261010-02/`; both are analyzed by the
prototype README with its neighboring [16-record CSV](../../experiments/proto/archive/native-abi/remote-tlb-completion/measurements.csv).
## Related lessons

[PTE fences versus invalidation](pte-fence-versus-tlb-invalidation.md), [SMP callbacks in task context](smp-callback-task-context.md), [mapping transitions](nofault-mapping-transitions.md), [fault-store effects](fault-status-store-effects.md).
