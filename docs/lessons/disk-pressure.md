# Shared disk filled with duplicate inputs and raw runs

Many lanes storing their own images, IR and expanded logs can fill the shared volume and stop unrelated compiler sessions.

## What happened

The [coordination runbook](../history/before-end-state/coordination.md) records 2026-10-02 disk use reaching 100% and assistant starts failing with `No space left on device`. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) records gzip members bundled into ZIP to reduce filesystem-block overhead, compact history retention and two full raw runs. The current [implementation](../implementation.md) specifies a shared 125 GB disk and no canonical IR/BTF/image copies.

## Root cause

Inference: redundant canonical artifacts, expanded raw output and large numbers of compressed tiny files all contributed; no per-lane disk attribution is inferred without an inventory.

## Options and trade-offs

Keeping everything expanded eases inspection but consumes capacity. Per-run canonical copies improve local convenience while multiplying the largest assets. Reusing durable originals and compressing completed output costs archive/read effort, preserves raw evidence and avoids verifier/runtime changes. Keeping compact historical tables while limiting full raw runs trades deep old diagnostics for reliable ongoing work; cited unavailable artifacts must remain honestly identified.

## Decision and rule location

[Implementation disk policy](../implementation.md) owns no-copy/compression; [WK retention](../history/2026-10-10-wk-whole-kernel-rounds.md) retains two complete raw runs and compact history.

## Notice it early

Check free space and largest owned outputs before expensive work. Compress or prune only completed owned artifacts; do not delete another lane’s active files.

## Related lessons

[canonical inputs tmp](canonical-inputs-tmp.md), [duplicate image batches](duplicate-image-batches.md), [stale output files](stale-output-files.md).
