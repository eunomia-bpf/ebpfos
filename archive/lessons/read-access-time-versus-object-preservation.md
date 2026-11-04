# Read probes changed access time in a preservation oracle

Requiring every timestamp to remain unchanged after reading files or enumerating directories can mistake normal Linux access-time updates for mutation by the mechanism under test.

## What happened

The July 29 [ConfigMap plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-kubernetes-configmap-publication-rq1-plan-review.md) removed atime from the unchanged pre-existing-object oracle. Ordinary reads can update it; AtomicWriter’s own generation creation/deletion was separately checked against its source lifecycle. The [formal result](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-kubernetes-configmap-publication-rq1-result.md) compared type, mode, ownership, device/inode, size, mtime, ctime and bytes for twelve lower objects per boot. This was an oracle repair before preflight, not evidence of an observed incorrect access-time update.

## Root cause

The proposed unchanged-state predicate included state the probe itself was permitted to change and also conflated source-created generations with preserved lower objects.

## Options and trade-offs

Exclude probe-permitted changes from this bounded preservation claim while recording the actual source lifecycle, at modest observation effort. A noatime mount may simplify a diagnostic but changes the tested configuration and does not establish general Linux atime behavior. Dropping all timestamps would conceal real unexpected writes. Today’s full native/compiled differential comparison must preserve the real timestamp rules; this historical exclusion is not permission to omit atime implementation. Stock admission and speed remain separate.

## Decision and rule location

The historical oracle excluded atime and scoped preservation to pre-existing lower trees. [Design P4 and Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own source effects and explicit bounds.

## Notice it early

Enumerate each probe’s permitted side effects before comparing snapshots. Run the native source with the same mount options and read sequence.
