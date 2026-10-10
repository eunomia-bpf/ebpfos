# Generated dependency files retained the old workspace path

A relocatable source checkout can reuse nonrelocatable generated dependency files. The resulting build failure may precede the experiment being measured.

## What happened

The 2026-08-18 [historical split-reader-repair-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) reports a rejected dirty-preflight output directory, then stale bpftool dependency files naming `/workspaces/ebpfos` after host migration. Cleaning only bpftool’s reproducible products allowed the clean `36ce510c` run. Neither rejected attempt ran a VM. Raw successful rerun: `/home/will/workspace/ebpfos/results/split-reader-repair-committed-20260818a`.

## Root cause

The build cache contained absolute paths tied to another container root. The first refusal was a separate historical source/output guard, not the dependency-file failure.

## Options and trade-offs

Full clean rebuilds work but cost time and disk. Invalidating the affected generated dependencies preserves large canonical inputs with modest diagnostic effort. Rewriting arbitrary paths can retain incompatible products. This infrastructure repair does not change Linux behavior, verifier semantics or runtime performance; today’s shared disk rule makes narrow invalidation preferable.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) owns shared checkout and execution evidence; the operator’s no-copy constraint is retained in [user instructions](../user-instruction.md). The old-path failure was repaired.

## Notice it early

On workspace migration, inspect generated `.d` paths and the first failed command. Keep pre-QEMU failures out of workload verdicts.
