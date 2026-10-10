# Competing whole-image batches caused memory pressure

Owner lanes running their own image-wide batches multiply the memory and disk cost of the same canonical input and compete with the authoritative measurement.

## What happened

The starting lessons name V/P [574e3516](https://github.com/eunomia-bpf/ebpfos/commit/574e3516) and U [92b72088](https://github.com/eunomia-bpf/ebpfos/commit/92b72088) as competing full-run evidence associated with OOM kills. [Implementation lane rules](../implementation.md) now reserve full runs to WK. The [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) describes bounded LLVM readers, four-vCPU/4-GiB guests and sequential watcher benchmarks. The OOM attribution is inherited from the original index; this lane has not reproduced the kill.

## Root cause

Inference: each lane optimized its local confidence while paying the global parse/load cost again. Shared host resources made these runs interfere, even when the files were separate.

## Options and trade-offs

Independent full batches simplify local experiments but increase peak RAM, guest count and disk writes. Targeted checks over WK’s affected functions give fast feedback but cannot establish a whole-image delta. One full watcher plus targeted owner checks preserves comparable stock results and leaves resources for differential tests; content-addressed experimental reuse reduces repeated work without changing verifier semantics.

## Decision and rule location

[Implementation Current phase](../implementation.md) says WK is the only full run. Focused checks cover only touched functions; [AGENTS.md](../../AGENTS.md) still requires genuine execution evidence for execution claims.

## Notice it early

Inspect running image readers and guest launchers before starting a diagnostic. Derive a bounded target set from WK rows and leave the final full-image count to WK.

## Related lessons

[workspace group oom](workspace-group-oom.md), [disk pressure](disk-pressure.md), [zero gain probes](zero-gain-probes.md).
