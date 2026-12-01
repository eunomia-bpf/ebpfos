# A sleeping inherited reader retains its object, operations and writer lifetime

Changing the implementation used to create future objects does not change an inherited object's layout, wait queue or open-file lifetime. A sleeping operation still needs the original object relationships, and closing one descriptor does not retire an endpoint while aliases retain its open file description.

## What happened

On 2026-10-10 [ead11652](https://github.com/eunomia-bpf/ebpfos/commit/ead11652), [the native KVM prototype](../../experiments/proto/archive/process-versions/sleeping-pipe-views/README.md)
created ring and linear pipe-like objects with distinct private layouts and
object-bound file operations. A child in the opposite creation view inherited
the reader and slept on its wait queue. The parent changed its creation view
while that reader slept; new objects used the other implementation, and old
objects retained theirs in all 12 cases. All 24 payload transfers matched.

Each writer endpoint had fork/dup aliases. After the child closed its inherited
writers and the parent closed one alias, writer-file count stayed one and no
EOF arrived during the 30.118–34.190 ms observation. Only closing the last alias
invoked final writer release, woke the original object's wait queue and returned
EOF, 67.390–252.310 us after close started. All 24 objects were freed and native
module unload succeeded with no wrong-layout access or live object.

The [analysis](../../experiments/proto/archive/process-versions/sleeping-pipe-views/analysis.md) and [12-row CSV](../../experiments/proto/archive/process-versions/sleeping-pipe-views/measurements.csv) identify four-vCPU/512-MB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC/G++ 13.3.0 and QEMU 8.2.2. Raw: `results/px1-sleeping-pipe-views-20261010a/`. Repeated `run_*` columns are module totals, not per-case counts to sum. No eBPF was compiled, admitted or executed.

## Root cause

A task's current creation selector cannot choose an inherited object's layout
or replace the wait queue used by an entered sleeping operation. Preserve that
object's operations, state and synchronization relationships through its actual
lifetime. Closing a descriptor is also not necessarily retiring a writer:
aliases reference the same open file description, and only its final release
updates the writer lifetime and EOF condition. Native anonymous endpoint files
retain their module owner's code reference until those file lifetimes end.

## Options and trade-offs

Selecting operations from the current task's creation label would be cheap but apply the wrong algorithm to the inherited layout in this setup. Object-bound operations preserve existing state/locks/waits while letting new objects select another implementation; source ownership analysis and compatible linking are still required for the compiled product. Migrating existing objects would require quiescence, layout conversion and rebinding every user/wait relationship, none of which this control performs. Counting close calls rather than final file release could expose premature EOF or retirement. Native reference retention costs ordinary file/module bookkeeping here, with no measured compiled dispatch or switch cost. These choices fit [Design P4/P5/P10](../../docs/design.md); native coexistence is diagnostic evidence, not an end-state route or stock admission result.

## Decision and rule location

[Design Per-process kernels and Safety](../../docs/design.md) separates future-object selection from live shared type/object invariants. The prototype's [object-bound implementation](../../experiments/proto/archive/process-versions/sleeping-pipe-views/probe.c) retains native references and operations; it creates no compiled migration or retirement rule. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope.

## Observer-reference recurrence, 2026-10-10

The [pipe-growth restoration report](../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md) retains a timed-out guest with no case rows under `results/px1-pipe-growth-restore-20261010b/`. Source inspection found that BEGIN retained a writer `fget`, while userspace drained until EOF before FINISH could release it. Closing the userspace writer could not end that file lifetime. The corrected `c` attempt joins the worker and releases the observer's writer reference in GROWN, before draining; all 36 cases then finish. The failed console does not trace the blocked instruction, so the ownership-cycle diagnosis remains source-derived.

Keeping the reference protects snapshot access but changes the EOF condition being observed. Releasing it before the worker joins risks invalid access; retaining only the reader after joining keeps snapshot storage live without retaining a write endpoint. This is an observer repair at no measured compiled-call cost, preserving native Linux's ordinary file-release protocol. Audit the observer's own references alongside application aliases, rather than treating instrumentation as lifetime-neutral. [Exact attempts and key data](../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md#two-diagnostic-failures-and-repairs).

## Notice it early

Observe a registered waiter and sleeping task before changing creation selection. Keep old/new layout patterns distinct, inherit the endpoint into the opposite creation view, and hold one writer alias while testing for premature EOF. Join the reader and check final endpoint/object release before cleanup; samples and the imposed observation interval are not universal lifetime or latency bounds.

Task names are a diagnostic selector, not a product kernel-view mechanism.
This test is a bounded native device, not full Linux pipe semantics, a signal
restart test, layout migration or compiled eBPF code replacement. The summary
printk split one console row; extraction joins the observed fragments while
retaining the unchanged compressed console and all timing outliers.

[Analysis and retained raw path](../../experiments/proto/archive/process-versions/sleeping-pipe-views/analysis.md)
and [12-row CSV](../../experiments/proto/archive/process-versions/sleeping-pipe-views/measurements.csv)
provide the evidence. Workstream LS maintains the lesson index.

## Related lessons

[Signal restart and new entries](px1-pipe-signal-restart.md), [futex saved-object pointers](futex-address-and-wait-state.md#px1-futex-key-saved-pointer), [object-operation code references](px1-object-ops-reference.md), [live object ownership](live-object-ownership.md).
