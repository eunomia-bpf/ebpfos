# Selecting a generation root pinned old directory descriptors

Replacing a logical root with an entire generation directory changes what later openat calls through an old directory descriptor see. It cannot reproduce a publisher that keeps the volume root stable and switches its payload below that root.

## What happened

The [July 29 ConfigMap review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-kubernetes-configmap-publication-rq1-plan-review.md) found a semantic gap missed by the initial plan review: whole-root V0/V1 selection pinned an old root descriptor to V0, unlike Kubernetes AtomicWriter. No KVM preflight had run when this defect was found. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-kubernetes-configmap-publication-rq1-implementation.md) kept stable logical root and intermediate directories, selected/hid files at leaf components, and added old-root descriptor checks in both arms. Subsequent preflight 02 and three formal boots passed the narrow payload-view oracle; [the result](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-kubernetes-configmap-publication-rq1-result.md) records the evidence.

## Root cause

Whole-directory selection preserved one lookup’s contents but changed the directory object retained by earlier descriptors and therefore future relative lookup semantics.

## Options and trade-offs

Leaf selection with a stable root preserves the tested openat behavior at more map/target and lifecycle effort. Whole-root selection is simpler and may reduce lookup work but has a different contract. Reopening descriptors after every update would weaken the workload rather than repair it. Stock safety admission does not establish descriptor semantics. Today’s compiled Linux must preserve actual open objects and pathname resolution; the retired custom hook is no product implementation. No performance comparison was measured here.

## Decision and rule location

The historical policy moved to stable directories and leaf payload decisions. [Design Execution, Components and Measurement](../../docs/design.md) owns retained state and source behavior; [AGENTS.md Execution evidence](../../AGENTS.md) owns the narrow result.

## Notice it early

Open the root once before an update and perform later relative lookups through that descriptor. Compare those with new absolute lookups and an ordinary file descriptor retained before the update.
