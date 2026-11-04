# Publisher-private files were included in the common payload oracle

A filesystem publisher’s private generation directories and control symlinks need not appear in another mechanism’s user-visible payload view. Comparing complete directory inventories can impose an unintended implementation-topology requirement.

## What happened

The [July 29 ConfigMap review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-kubernetes-configmap-publication-rq1-plan-review.md) found AtomicWriter’s timestamp directories and ..data symlink in the proposed complete-membership comparison. The repair retained the full raw source inventory but filtered reserved ..* entries for the common payload-name oracle, following the upstream test helper. It explicitly excluded symlink topology, lstat, readlink and inotify, and later limited positive namei readdir evidence to membership rather than placeholder dirent inode/type. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-kubernetes-configmap-publication-rq1-implementation.md) records these boundaries.

## Root cause

The experiment compared an implementation’s private layout against another mechanism instead of defining which application-visible observations were meant to agree.

## Options and trade-offs

A common payload oracle enables a precise narrow comparison with modest filtering work, while retaining the unfiltered inventory makes omissions reviewable. Reproducing all private topology requires extra objects and semantics and is necessary only for a full source-behavior claim. Discarding private observations altogether obscures the scope. Today’s compiler preserves unmodified Linux in full; an experiment’s filtered comparison does not authorize dropping topology or metadata in product code. Stock admission and performance remain separate.

## Decision and rule location

The historical claim became payload bytes, modes and visible-name membership, with exclusions explicit. [Design P4 and Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own honest comparison scope.

## Notice it early

List every source entry and classify whether the tested consumer can observe it. Keep raw inventory and state every omitted operation before declaring equivalence.
