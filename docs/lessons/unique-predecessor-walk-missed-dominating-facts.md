# A predecessor-chain search missed alignment facts across joins

Following only a chain of unique predecessors cannot find every source access that dominates an atomic operation. A join or loop can preserve a valid alignment fact that this restricted search misses.

## What happened

The September 8 [atomic dominance record](https://github.com/eunomia-bpf/ebpfos/blob/d1af998e/results/llvm-source-atomic-dominance-20260908-v82/README.md) replaced the unique-predecessor walk with actual CFG dominance over an executed aligned access on the same SSA object, including constant displacement. Old-helper replay lowered zero further operations; the repair lowered 153 across 113 functions, later confirmed in the complete image. Fifteen production tests covered both diamond branches and one-arm, latch-only, unreachable and overflow exclusions. A real four-vCPU fixture ran both selectors with 550 JIT bytes and correct atomic words/markers. Raw results/llvm-source-atomic-dominance-20260908-v82/. The full compiler still rejected scalar cache+64 after 402 instructions.

## Root cause

The search followed one predecessor chain instead of the source control-flow dominance relation. The record directly reports the limitation and changed coverage.

## Options and trade-offs

Keeping a narrow search costs little and conservatively leaves valid operations unsupported. CFG dominance adds compiler analysis effort and supports joins without assuming one-arm or loop-latch facts execute first. Inventing alignment from a neighboring access on another path is unsound. A dominating access proves alignment only, not object identity, extent, lifetime or writable authority. This fits generic C++ source lowering under unchanged stock rules; the added operations are emission coverage, not throughput or whole-workload admission.

## Decision and rule location

The historical analysis used actual dominance. [Design P2/P4 and Verification](../design.md) owns real source facts; [AGENTS.md Safety invariant](../../AGENTS.md) excludes invented authority. Whole allocator-pointer admission remained open.

## Notice it early

Use diamond and loop fixtures where the access does and does not dominate the operation. Inspect source CFG/SSA identity rather than the number of predecessors.
