# The persistent vmlinux no longer matched the saved image

A path named canonical can be overwritten. Using its changed vmlinux for symbol inventory or BTF IDs would join different source and runtime artifacts.

## What happened

The [M2 2026-10-10 archive](../history/2026-10-10-m2-busybox-set-rounds.md) repeatedly records a persistent ELF/hash discrepancy and refuses to recount its denominator. Its file-assembly review extracts the original ELF from the pinned image and uses saved linker-map extents. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) explicitly avoids the changed vmlinux while retaining saved IR/BTF/image `20261006-2d3e88d9f`. The source reports the discrepancy; this lane has not established who overwrote it.

## Root cause

Inference: a stable path was confused with immutable bytes. The cause of the overwrite is unknown; do not assign it to a lane.

## Options and trade-offs

Recounting the changed ELF is easy but invalidates historical joins and apparent compiler deltas. Copying canonical assets per run wastes disk. Reading saved originals, or streaming extraction from the matching image, preserves comparability with orchestration effort and no extra canonical copy. If originals cannot be recovered, a new explicit baseline is honest. These choices support P4/P9; hashes here catch an observed bug, not a new admission gate.

## Decision and rule location

[WK input protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) and [design Measurement](../design.md) keep matching canonical inputs and require full reruns on changes.

## Notice it early

Compare actual saved identity before reading a shared path. Keep a discrepancy visible and distinguish original denominator from new-source inventory.

## Related lessons

[canonical inputs tmp](canonical-inputs-tmp.md), [descriptor id drift](descriptor-id-drift.md), [measurement identity drift](measurement-identity-drift.md).
