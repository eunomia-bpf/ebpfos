# BZHI and a shifted mask have different count and flag semantics

The [native BZHI record](../history/data/px3-bzhi-index-domain-20261010-01.md) executes BZHI beside SHLX/NOT/AND in task and hard-IRQ KVM contexts. Its linked case CSV preserves source patterns, operand-width boundaries, high index bits and byte wraparound. Each sequence matches its own defined-state oracle, yet saved cases differ in result or defined flags.

BZHI selects its count from the low byte. Counts outside operand width retain the source and set carry; SHLX instead masks its shift count to the operand width. A mask assembled from the shifted value therefore differs outside that domain. The final AND clears carry, including cases where the final value agrees. Undefined parity and auxiliary flags are excluded from BZHI comparisons.

Faithful LLVM lowering must preserve the actual count and defined flag behavior. An unconditional replacement loses both. Restricting a replacement requires source preconditions that establish its count domain and relevant flag uses; this fixture supplies no such Linux-wide preconditions. The current compiler architecture remains in [design](../design.md), and execution evidence rules remain in [AGENTS.md](../../AGENTS.md).

Inspect register count width and the complete defined flag state when reviewing bit-manipulation folds. Keep matching outputs with different flags as discriminating evidence. These native measurements supply no BPF admission, performance ranking or whole-kernel execution result. LS owns the lesson index.
