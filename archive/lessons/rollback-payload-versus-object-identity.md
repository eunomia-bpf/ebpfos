# Rolling back payload bytes did not restore the original inode

Two mechanisms can restore identical payload bytes, modes and membership while allocating different objects. Requiring rollback to restore the original inode can reject faithful source behavior.

## What happened

The [July 29 ConfigMap review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-kubernetes-configmap-publication-rq1-plan-review.md) rejected the initial common V0-inode-return rule. AtomicWriter creates new timestamp directories and files when publishing V0 after V1; the historical namei policy reselected pre-existing V0 objects. The repaired plan compared common payload semantics while checking each mechanism’s allocation lifecycle separately, including a still-open original V0 file descriptor. This was a plan error found before a real preflight; [the later result](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-kubernetes-configmap-publication-rq1-result.md) remains scoped to payload-view equivalence.

The August 8 [quantitative protocol repair](https://github.com/eunomia-bpf/ebpfos/blob/d85a1b9e/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-protocol-repair.md) further notes that removed source files may legally reuse inode numbers. Newly materialized generation identity therefore comes from the actual source audit, while a persistently open original app.conf separately identifies the retained object. Equality or difference of an unretained inode number alone is insufficient. The [formal result](https://github.com/eunomia-bpf/ebpfos/blob/94f21a66/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-formal01-result-review.md) validates the scoped persistent-descriptor/no-op/rollback observations across 800 lifecycles at results/experiments/kubernetes-configmap-quantitative/20260808T142207Z-w4-quantitative-formal01/.

## Root cause

The oracle promoted one implementation’s object reuse into a shared requirement not supplied by the official publisher.

## Options and trade-offs

Compare the actual common contract and separately observe mechanism-specific object identity, with small instrumentation effort. Demanding equal inodes across a virtual/materialized view changes the question. Ignoring all identity would miss stale descriptors or wrong selected objects. Today’s compiled Linux needs the original object lifecycle in full, not merely equal bytes; stock admission alone proves neither lifecycle nor rollback equivalence. This historical subset supplied no performance or general replacement result.

## Decision and rule location

The plan separated payload rollback from allocation and retained-descriptor behavior. [Design P4/P5 and Measurement](../../docs/design.md) owns full state fidelity and bounded common oracles; [CONTRIBUTING.md](../../CONTRIBUTING.md) prevents subset evidence from becoming a proof.

## Notice it early

Keep an original file open across update and rollback. Record its identity separately from the newly opened current path, and determine which identities the source promises to reuse.
