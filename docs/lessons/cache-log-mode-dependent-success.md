# The cache-hit parser assumed a log form disabled by its run mode

A valid cached compile can use a different success record when statistics are disabled. A literal log token is not the full contract of the operation being observed.

## What happened

The 2026-06-16 [compile-through-FUSE report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w4-bulk-fuse-compile-baseline-implementation.md) records smoke v1 failing because the parser counted only Result: direct_cache_hit. The declared read-only/no-stats ccache mode instead printed Succeeded getting cached result. Counting both supported forms repaired smoke v2: twenty compiled sources had matching objects and cached-result records, with actual FUSE cache-path operations. Raw `results/phase1/20260616T-w4-ccache-bulk-fuse-compile-smoke-v2/`; the failure is preserved in the report. This is cached-result evidence in that mode, not a claim that every success phrase in any ccache mode proves a direct hit.

## Root cause

The collector assumed statistics-enabled formatting while the benchmark intentionally disabled statistics and cache writes. The report identifies that mismatch.

## Options and trade-offs

Accepting the documented mode-specific result forms preserves this observation at small parser effort. Counting all successful compiler exits conflates cache hits with recompilation. Re-enabling writes solely to get the old log format changes the read-only baseline; output equality alone also cannot establish cache engagement. Retain matching objects, actual cache operations and the selected mode together. Stock admission is separate; current P4/P6 comparisons require the actual operation rather than a convenient text token.

## Decision and rule location

The historical parser accepted both retained forms and kept the output/engagement checks. [Design Measurement](../design.md) and [AGENTS.md honest failures](../../AGENTS.md) own scope. This repair did not turn the negative W4 comparison into a product performance result.

## Notice it early

Inspect raw logs from every selected mode before defining the collector. Include a successful uncached compile and a supported no-stats cached compile as distinct observations.
