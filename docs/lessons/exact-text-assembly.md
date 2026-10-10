# Assembly spelling is not an instruction semantics

Lowering inline assembly by matching exact strings makes equivalent spellings separate cases and misses semantic differences in widths, operands, flags and metadata.

## What happened

The original [lessons snapshot](../history/2026-10-10-lessons-review.md) records gains of 0–3 functions per exact-text rule. The [P planner archive](../history/2026-10-10-p-planner-rounds.md) documents 2026-10-03–06 MC opcode/operand families and removal of old bit-count and exact OR32/PAUSE fallback branches. [02a00b9](https://github.com/eunomia-bpf/ebpfos/commit/02a00b9) had shown x86 IR reaching the BPF backend was insufficient; [the abandoned-path record](../history/2026-10-01-abandoned-paths.md) preserves that failure. LLVM MC lifting, rather than spelling tables, is specified in [design P1](../design.md).

## Root cause

Inference: matching syntax treated the source spelling as the contract. The machine instruction and its constraints, memory effects, condition codes and kernel section conventions are the contract.

## Options and trade-offs

Exact rules are cheap for one fixture but expensive across Linux and brittle under compiler or source changes. Passing x86 assembly unchanged to LLVM BPF fails at register constraints and instruction selection. MC decoding and generic IR lowering require register/flag modeling and section interpretation; they preserve native semantics and feed ordinary BPF forms or single-instruction KOperations. Admission and speed still need measurement by family and full-image impact.

## Decision and rule location

[Design Compilation](../design.md) chooses LLVM MC and interpretation of kernel section conventions; KOperations cover instructions without an eBPF meaning. Product rules are generic, with no per-function cases.

## Notice it early

Before adding a spelling rule, enumerate the opcode family, operand widths, flags, addresses and relocations. Compare native and lifted execution, then check the affected WK rows.

## Related lessons

[assembly backend residue](assembly-backend-residue.md), [explicit relocations](explicit-relocations.md), [machine flags and atomicity](machine-flags-and-atomicity.md).
