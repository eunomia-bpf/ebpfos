# A package mismatch inherited an unrelated system-call error

A loader can report an unrelated failure when it reads `errno` after a successful system call and then rejects the returned metadata. The September package loader combined a failed file query with wrong file type or length in one branch. That made a deterministic artifact mismatch depend on a previous operation's error. This is a source-level diagnosis of the [September 22 repair](https://github.com/eunomia-bpf/ebpfos/commit/430dcbcf3f393fa0ab595d9fbb0ff369446b4fa2), rather than a recovered guest failure.

## What happened

On 2026-09-22 at 16:58 UTC, [430dcbcf](https://github.com/eunomia-bpf/ebpfos/commit/430dcbcf3f393fa0ab595d9fbb0ff369446b4fa2) changed `load_package_artifacts` in the [historical staging command](https://github.com/eunomia-bpf/ebpfos/blob/430dcbcf3f393fa0ab595d9fbb0ff369446b4fa2/cmd/ebpfos-selfhost-stage.c). Previously one condition covered `fstat` failure, a nonregular file, nonpositive size, a size beyond `SIZE_MAX`, and a size different from the manifest's expected length. It saved `errno` for all of them, supplying `EKEYREJECTED` only if that value happened to be zero. The repair preserved the actual `fstat` error across `close`, then used a separate metadata-mismatch branch that assigned `EKEYREJECTED` after closing. The complete one-file patch contains no fixture, results path or executed verdict; its body supplies only the repair title.

## Root cause

Inference from the [old and new branches](https://github.com/eunomia-bpf/ebpfos/commit/430dcbcf3f393fa0ab595d9fbb0ff369446b4fa2): metadata rejection is a loader decision, while `errno` describes a failed library/system operation. A successful `fstat` did not establish an error for the later logical condition; a nonzero value from an earlier operation could therefore win over the intended mismatch classification. Saving errors before cleanup was useful for a real failed query, but did not give that value meaning on the successful-query path. This differs from [setup failures masquerading as operation results](probe-setup-error-masqueraded-as-operation-errno.md) and [lost admission-stage identity](rollback-lost-admission-stage.md).

## Options and trade-offs

Separating the operation's return value from the metadata predicate takes a small amount of loader work and retains both a real file-query failure and a stable mismatch result. Using one generic error loses useful failure attribution; clearing `errno` before the query is a weaker way to make the old combined branch predictable and still obscures which condition failed. These options follow from the [repair](https://github.com/eunomia-bpf/ebpfos/commit/430dcbcf3f393fa0ab595d9fbb0ff369446b4fa2); no timing comparison was recorded. They do not change Linux source behavior or stock verifier acceptance. Under today's [compiled runtime and loading design](../../docs/design.md), the general distinction applies to real runtime/loader operations; restoring this native staging command would not implement that design.

## Decision and rule location

The [historical command](https://github.com/eunomia-bpf/ebpfos/blob/430dcbcf3f393fa0ab595d9fbb0ff369446b4fa2/cmd/ebpfos-selfhost-stage.c) adopted separate branches and preserved the system error only on the failing query. That local defect is repaired in the archive. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest failure reporting; [design Loading/linking](../../docs/design.md) owns today's compiled image. No stock admission or completed replacement is inferred from the diagnostic change.

## Notice it early

As a proposed diagnostic control, seed a nonzero `errno`, successfully inspect an artifact with the wrong length, and require the mismatch classification. Separately fail the file query and require its original error to survive cleanup. This targets the concrete branch confusion in [430dcbcf](https://github.com/eunomia-bpf/ebpfos/commit/430dcbcf3f393fa0ab595d9fbb0ff369446b4fa2); these controls were not executed in this history audit.
