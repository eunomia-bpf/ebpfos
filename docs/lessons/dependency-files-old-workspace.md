# Generated dependency files retained the old workspace path

A relocatable source checkout can reuse nonrelocatable generated dependency files. The resulting build failure may precede the experiment being measured.

## What happened

The 2026-08-18 [historical split-reader-repair-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) reports a rejected dirty-preflight output directory, then stale bpftool dependency files naming `/workspaces/ebpfos` after host migration. Cleaning only bpftool’s reproducible products allowed the clean `36ce510c` run. Neither rejected attempt ran a VM. Raw successful rerun: `/home/will/workspace/ebpfos/results/split-reader-repair-committed-20260818a`.

The [whole result report](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) separates three earlier attempts from the successful committed rerun. An earlier preflight was rejected for disposable in-tree generated headers; the later dirty preflight completed. The first committed invocation then reused the dirty-preflight kernel output directory and was refused before compilation. A fresh kernel output directory exposed stale **bpftool** dependencies, a separate generated-products cache outside that fresh kernel output. Neither committed failure ran QEMU. This ordering matters: choosing a fresh kernel output did not invalidate every build dependency.

The successful command selected `EBPFOS_ADMISSION_PROFILE=fault-test`, `KERNEL_OUT=.build/kernel-x86_64-fault-split-repair-committed-20260818a`, and the retained run ID above. Its clean revisions were [parent 36ce510c](https://github.com/eunomia-bpf/ebpfos/commit/36ce510cd0f27df666b1177b1182c8088bd897f2) and [kernel 99e60ab3](https://github.com/eunomia-bpf/ebpfos-linux/commit/99e60ab335382aa9f2b314222189cae6fcf57a3d), release `7.1.8-g99e60ab33538`. The report records exit zero and split-dispatch, split-repair and overall test markers. Those markers concern the historical native/eBPF provider runtime on modified Linux; they are not present-day closure-complete stock admission. At the time of inspection no hosted check runs or commit statuses supplied additional execution evidence. This paragraph attributes the retained report, rather than claiming a fresh run.

## Root cause

The build cache contained absolute paths tied to another container root. The first refusal was a separate historical source/output guard, not the dependency-file failure.

## Options and trade-offs

Full clean rebuilds work but cost time and disk. Invalidating the affected generated dependencies preserves large canonical inputs with modest diagnostic effort. Rewriting arbitrary paths can retain incompatible products. This infrastructure repair does not change Linux behavior, verifier semantics or runtime performance; today’s shared disk rule makes narrow invalidation preferable.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) owns shared checkout and execution evidence; the operator’s no-copy constraint is retained in [user instructions](../user-instruction.md). The old-path failure was repaired. The historical source/output refusal is described as an observed old workflow, not a requirement to restore that guard. Current [design](../design.md) requires compiling the runtime and preserving stock verifier behavior; neither cache cleanup nor a clean source label establishes those properties.

## Notice it early

On workspace migration, inspect generated `.d` paths and the first failed command. Keep pre-QEMU failures out of workload verdicts. Diagnose the particular failed generated target before discarding an entire kernel output. The [recorded two-step failure](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) is a concrete reason to inspect bpftool dependencies separately after choosing a fresh kernel output; no additional cache-validity gate is proposed.
