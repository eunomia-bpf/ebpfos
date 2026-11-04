# Live values across a BPF call

**Prototype; zero source-function admission credit.** One-vCPU KVM, `-cpu host`;
canonical `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`, Linux 7.1.8
from `2d3e88d9f`; Clang/LLVM 18.1.3, BPF v3, `-O2`. Ten programs compare inline
and called unsigned arithmetic. Read N volatile 64-bit inputs, obtain `i ^ 1`
with an observable field write, then mix inputs into the result. Caller sees
an opaque effectful declaration; link the real callee before codegen without
another optimization pass.

Rotate pairs/alternate order for 101 rounds of 1,024 iterations. All 1,010
timed sums and final callee writes match the native unsigned oracle; all ten
entries load under unchanged verifier limits. Hardware cycles include task
user/kernel execution, exclude hypervisor; subtract unattached `getpid`.
Paired differences cancel that baseline; virtual TSC ticks remain separate.

| Live inputs | Inline cycles | Called cycles | Paired extra | Called BPF stack bytes | Spill stores/loads per iteration |
|---|---:|---:|---:|---:|---:|
| 0 | 4.640 | 8.642 | 4.073 | 0 | 0/0 |
| 2 | 6.469 | 11.612 | 4.992 | 0 | 0/0 |
| 4 | 7.525 | 14.493 | 6.999 | 16 | 2/2 |
| 8 | 12.326 | 18.601 | 6.195 | 48 | 6/6 |
| 16 | 30.527 | 40.520 | 9.989 | 120 | 15/15 |

Inline versions use no BPF stack. At four inputs, loop index/sum occupy two
preserved registers, leaving two inputs spilled. At sixteen, LLVM retains the
input address and spills fourteen inputs plus the sum. JIT uses task-stack
storage at 16/48 bytes, private storage at 120 bytes; `%r9` carries the private
stack pointer with `push %r9; call; pop %r9` each iteration.

Input count alone does not determine spilling; loop state/addresses consume
registers. Stack size alone does not specify JIT stack mode/machine traffic.
Extra cycles are nonmonotonic with spills: scheduling, dependencies, layout
and stack mode differ. These are fixture call-boundary costs, not isolated
spill prices or kernel performance; host controls frequency/scheduling.

**Open:** gains from making the actual callee/effects visible before optimization.
Initial setup incorrectly assumed global order; emitted ELF differed. The
final fixture/harness share [one structure](shared.h).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Prototype live-value call control | 0 source functions | All 1,010 batches/final writes match native oracle |

[Passing raw compiler/stack/JIT diagnostics, KVM logs and timing samples](../../../../../results/proto-call-live-values-shared-20261010)
(about 1.8 MiB); [initial setup failure](../../../../../results/proto-call-live-values-20261010).
Canonical inputs read in place.
[Full record and command](../../../../../archive/history/2026-10-10-proto-call-live-values-rounds.md).
[Spill lesson](../../../../../archive/lessons/px2-call-live-value-spills.md);
[global-layout lesson](../../../../../archive/lessons/px2-global-map-layout.md).
[Preservation audit](../../../../../results/docs-cleanup-call-live-values-20261010.tar.gz).
