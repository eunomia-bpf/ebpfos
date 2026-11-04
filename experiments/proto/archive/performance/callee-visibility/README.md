# Callee visibility and inlining

**Prototype; zero image-function admission credit.** Six programs in one-vCPU
KVM, `-cpu host`; canonical `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`,
Linux 7.1.8 from `2d3e88d9f`; Clang/LLVM 18.1.3, BPF v3, `-O2`.
Reuse [live-value arithmetic](../call-live-values/work.bpf.c) with four/sixteen
volatile inputs; callee writes an observable field and returns `i ^ 1`;
all inputs contribute after return.

Compare opaque declaration/real callee linked after caller optimization;
visible body marked `noinline`; visible body with ordinary inlining allowed.
Same frontend pipeline; no optimizer after linking. Remarks confirm calls/
inlining. No manual effect annotations, bytecode changes or verifier changes.
Rotate groups/variants across 101 rounds of 1,024 iterations. Subtract unattached
`getpid` from task hardware cycles (user/kernel included, hypervisor excluded);
pair comparisons within rounds. All 606 sums/final writes match the native
arithmetic oracle; stock verifier admits every program.

| Live inputs | Callee | Cycles/iteration | BPF stack bytes | Spill stores/loads | JIT bytes |
|---|---|---:|---:|---:|---:|
| 4 | Opaque | 14.924 | 16 | 2/2 | 222 |
| 4 | Visible, call retained | 14.795 | 16 | 2/2 | 222 |
| 4 | Inlined | 7.088 | 0 | 0/0 | 141 |
| 16 | Opaque | 40.822 | 120 | 15/15 | 477 |
| 16 | Visible, call retained | 41.053 | 120 | 15/15 | 477 |
| 16 | Inlined | 31.104 | 0 | 0/0 | 290 |

Opaque/visible callers emit identical BPF bytes before relocation despite
stronger inferred visible-body attributes. Paired visibility savings:
+0.034/−0.039 cycles; middle halves straddle zero. Inlining saves 7.777/10.058
cycles (middle halves 7.146–8.268 / 9.409–10.772). Both sixteen-input call
variants use stock private stack; inlining removes spills/private-pointer saves.

Visibility and removing a call boundary are separate optimizations. Retained
calls keep return dependencies, preserved-register allocation and spills here;
inlining changes constraints/scheduling. This volatile effectful fixture proves
neither that visibility never helps retained calls nor a price per spill or
kernel performance. Host controls frequency/scheduling/final code addresses;
retained-call timing differences establish no gain.

**Open:** effects of outlining cold error paths on verifier work/hot-path storage.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Prototype visibility/inlining control | 0 image functions | All 606 sums/final writes match native oracle |

[Raw commands, remarks, IR/stack/BPF/JIT diagnostics, KVM logs and samples](../../../../../results/proto-callee-visibility-20261010)
(about 1.8 MiB). Image/library read in place; canonical IR/BTF unused.
[Full record and command](../../../../../archive/history/2026-10-10-proto-callee-visibility-rounds.md).
[Call-boundary lesson](../../../../../archive/lessons/px2-visible-callee-call-boundary.md).
[Preservation audit](../../../../../results/docs-cleanup-callee-visibility-20261010.tar.gz).
