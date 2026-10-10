# The frozen allocator initialized only CPU zero

Valid CPU-zero metadata does not establish that a per-CPU source operation can run on the other CPUs. A CPU offset can select uninitialized memory even when the shared allocator descriptor looks correct.

## What happened

The September 8 [per-CPU cache record](https://github.com/eunomia-bpf/ebpfos/blob/47356c43/results/cache-percpu-state-20260908-v83/README.md) found 117 CPU1–3 sheaves addresses across 39 caches landing in the free-page arena with NULL main pointers. Source alloc_from_pcs uses this_cpu_off before accessing them. The repair reserved nonoverlapping metadata bands at the actual CPU deltas, with private sheaves/main metadata and disjoint object quarters; the shared cache descriptor and total 8,480 objects remained. Raw old-state.json and actual-instances.json under results/cache-percpu-state-20260908-v83/ retain the decoded bytes. All 156 instances then had valid private main pointers, but the known scalar-cache KVM rejection remained. This is generated-state validation, not four-CPU allocator execution.

## Root cause

The frozen state generator instantiated only CPU zero although the source allocator used per-CPU addressing. The record directly identifies the missing metadata and NULL roots.

## Options and trade-offs

Cloning one template is cheap but must preserve each CPU’s actual delta and private/shared ownership. Explicit source-derived per-CPU initialization adds layout effort and avoids overlapping object ownership. Pinning all work to CPU zero changes Linux scheduling and cannot repair other CPUs. Compiling the actual initialization path avoids maintaining a second allocator model but requires complete stock-admitted closure. No concurrent allocator performance or lifetime proof follows from valid static instances.

## Decision and rule location

The retired frozen generator supplied all four recorded CPUs. [Design P1/P4/P7 and Bootstrap](../design.md) owns actual compiled initialization and execution contexts; [AGENTS.md Product architecture](../../AGENTS.md) excludes persistent native substitutes. Full compiled allocator execution remains open.

## Notice it early

Apply every configured CPU delta to the actual metadata roots. Decode each CPU’s private pointers and account for each object exactly once before claiming multi-CPU readiness.
