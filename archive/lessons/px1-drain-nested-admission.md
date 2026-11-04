# Draining an admitted call can depend on a closed entry

An admission gate can prevent old calls from reaching quiescence when it blocks
the descendants they need before returning. Delegated work can carry that
dependency across tasks, beyond a same-task nesting check.

## What happened

On 2026-10-10,
[cf0f569c](https://github.com/eunomia-bpf/ebpfos/commit/cf0f569c980da86b1f950f2b2cef784d94c5f83e)
published the native gate control.

The [native KVM prototype](../../experiments/proto/archive/runtime/drain-nested-admission/README.md)
closed an entry gate while an admitted parent needed a descendant before
returning. A manager waited for active=0 before publication and ordinary
reopening. Closing every entry stalled both direct and delegated paths in all
16 cases. Same-task permission cleared eight direct cases but still stalled
eight delegated cases. Explicit fixture-supplied descendant permission cleared
both paths in 16 cases while unrelated callers remained blocked.

## Root cause

The 24 stalled snapshots had an active parent, an actual nested entry on the
closed wait queue and no publication after the 3 or 20 ms observation window.
Each completed after a diagnostic override admitted only the descendant with
the old generation. The finite observations are not an unbounded-hang proof;
the unchanged policy's cycle follows from the code's dependencies: manager
waits for parent, parent waits for descendant, descendant waits for reopening
after publication.

## Options and trade-offs

Closing every entry is simple and excludes new callers but stalls all sixteen
direct/delegated cases. Same-task allowance requires depth/owner tracking and
helps eight direct cases; it misses eight delegated dependencies. Explicit
old-generation permission allows both fixture paths and still excludes fresh
callers, but needs a real propagation and lifetime contract for general use.
Allowing arbitrary entries could prevent draining or mix versions. These are
switching design choices under [design](../../docs/design.md), not changes to Linux wait
queues. No ordinary-call overhead, BPF implementation or stock acceptance is
measured; imposed observation sleeps do not determine production latency.

## Decision and rule location

Excluding fresh arrivals and excluding continuations of admitted work are
different operations. A switch must account for the work an old call needs to
finish, including dependencies on other tasks. Same-task depth alone did not
describe delegation. The explicit permission is a narrow control with a
parent-held lifetime; arbitrary propagation, detached work, multi-component
cycles and safe code retirement remain outside this experiment.

[Analysis and raw path](../../experiments/proto/archive/runtime/drain-nested-admission/analysis.md)
and the adjacent [50-record CSV](../../experiments/proto/archive/runtime/drain-nested-admission/measurements.csv)
retain queue/count states, tags and intervals for all 48 cases. Raw remains
under `results/px1-drain-nested-admission-20261010a/`. The stronger compiled
switching protocol remains an obligation in [design](../../docs/design.md).

## Notice it early

Keep an admitted parent active, close the gate, then make it request a direct
and delegated descendant. Observe actual queues and active counts before any
diagnostic rescue. Verify unrelated callers remain closed and generations agree;
successful cleanup after an override does not prove unaided progress.

## Related lessons

[Entry-gate prototype](../../experiments/proto/archive/runtime/quiescent-entry-gate/README.md),
[release-work descendants](px1-release-work-descendant.md) and
[producer removal order](px1-effect-removal-order.md).
