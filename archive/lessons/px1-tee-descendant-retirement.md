# Copies of copied pipe buffers outlive first-generation cleanup

An effect can produce another object that independently retains old methods.
Closing every known original and first duplicate therefore need not remove
future old-code calls from a surviving second-generation duplicate.

## What happened

On 2026-10-10 [9c61e8a08](https://github.com/eunomia-bpf/ebpfos/commit/9c61e8a089aad039f6ba8a6842985a07a62c052f)
published the three-queue native control. Its
[analysis and CSV](../../experiments/proto/archive/process-versions/tee-descendant-retirement/analysis.md)
record native Linux build #63, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2,
four vCPUs/512 MiB, with no BPF admission or product change.

The [native KVM prototype](../../experiments/proto/archive/process-versions/tee-descendant-retirement/README.md)
used real `tee` calls from an original queue to a child, then from that child
to a grandchild. Rebinding the original and child, draining their full
contents and closing every predecessor descriptor still left the grandchild
carrying old methods in all 24 cases. After native `synchronize_rcu` and a
3 ms hold, reads entered 40 old confirm and 24 old release wrappers. Old
release entry occurred 3.10538–4.89013 ms after grace completion. No old call
was running when that grace period began.

The grandchild had one page reference after its two predecessors closed.
Both predecessor drain orders gave the same outcome. Explicitly rebinding
all three buffers, or creating the grandchild after its parent was rebound,
selected new methods in all 48 controls. All 216 pipe histories matched and
returned 295,488 bytes. The resident tables delegate to unchanged native
methods; anonymous confirm wrappers return zero for the absent native hook.

## Root cause

This extends [the first-duplicate observation](px1-tee-operations-rebind.md):
complete cleanup of a known original and first-generation effect does not
account for another copy that effect produced. Effect ownership and method
rebinding must follow copies of copies. A descendant inherits the target
present at creation, and later predecessor rebinding or removal does not
change the stored target in that descendant. A grace period cannot discover
and remove those future calls by itself.

[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/tee-descendant-retirement/analysis.md)
cover `results/px1-tee-descendant-retirement-20261010a/`, with 72 cases,
888 control calls and retained compressed raw. This sequential fixture did
not edit tables concurrently with pipe operations, and all code remained
resident. It demonstrates neither a race-closing publication protocol nor
safe unloading or compiled eBPF replacement. The safety obligations remain
in [the design](../../docs/design.md).

## Options and trade-offs

These alternatives are inferred from the sequential copy controls. Recording
only registrations or first-generation holders is cheap but misses transitive
future targets. Tracking each copied holder through further copies preserves
Linux's independent stored method values, with creation/retirement analysis
and publication synchronization effort. Rebinding all extant holders works
here; creating descendants from a rebound parent works here too, but neither
closes a concurrent-copy race. Retaining old code while descendants survive
preserves future calls at memory and retirement-delay costs. Draining or
forbidding tee would alter Linux-visible histories rather than fix switching.
Stock admission checks the actual functions/types, not whether the runtime's
holder census is complete. [Design P4/P5 and Safety](../../docs/design.md) require
effect rebinding/reversal and quiescence together. Instrumented timings and
untraced outliers establish no complete switching pause or optimal strategy.

## Decision and rule location

The obligation remains in [the design's effect ledger and safe retirement](../../docs/design.md):
copies of copies must be accounted for before old code is retired. The
[prototype](../../experiments/proto/archive/process-versions/tee-descendant-retirement/probe.c) observes
resident wrappers under sequential queue edits; compiled replacement,
concurrent publication, rollback and reclamation remain open.

## Notice it early

Duplicate an already duplicated object, then close both predecessors before
grace. Observe descendant descriptor presence, its page reference, stored
version and actual confirm/release entries afterward. Separate completed
predecessor calls from future descendant calls; retain both drain orders and
before-copy/all-holder controls. [Complete source histories and counts](../../experiments/proto/archive/process-versions/tee-descendant-retirement/analysis.md).

## Related lessons

[Independent duplicate rebinding](px1-tee-operations-rebind.md),
[duplicated-buffer lifetime](px1-tee-pipe-buffer-lifetime.md),
[page references beyond queue owners](pipe-page-reference-count-includes-non-pipe-holders.md).
