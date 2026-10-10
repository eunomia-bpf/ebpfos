# Unlifted x86 constraints reached LLVM BPF

Leaving source assembly on the BPF path produces target-selection and register-allocation failures that cannot be repaired with verifier annotations.

## What happened

[02a00b9](https://github.com/eunomia-bpf/ebpfos/commit/02a00b9), recorded in [abandoned paths](../history/2026-10-01-abandoned-paths.md), showed direct x86 Kbuild IR codegen was insufficient. The [P planner archive](../history/2026-10-10-p-planner-rounds.md) and [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) retain `invalid register/token name` and unallocatable `{@cc..}`, `{ax}`, `{cx}` constraints across October runs. These are compiler-stage failures, before stock load.

On 2026-10-10, six WK core failures exposed another distinction: the canonical
BTF did not supply `local_add64` or `local_cmpxchg64`, although their MC rules
already existed. Four bodies compiled with matching L1 `c8da94d59`; paired
objects before/after diagnostic repair were identical. Two pointer-valued
exchanges still required source alignment and typed pointer storage. The
diagnostic now queries the lowering's actual constraint/MC checks without
emitting IR. Evidence: `results/p-core-rmw-20261010.tar.gz`; ten host controls
and 48 report tests pass. Stock KVM admitted none of the four: two pointer
rejections, one unresolved IRQ binding, and one entry complexity failure
without an independent body verdict. This is prerequisite diagnosis, not an
admission gain or a new instruction-family implementation.

The same run's report searched all assembly failures for an exception first,
even when a GS site preceded it. Read-only replay of the retained compiler
logs changes 349 labels and 238 owners; `copy_from_kernel_nofault` correctly
starts at U's typed CPU binding. `compiler_cause` now preserves the first
emitted site, retaining later obligations in the raw log. No code-generation
batch was rerun to obtain these report counts.

## Root cause

The original constraints refer to x86 registers and flags unavailable to BPF register allocation. Inference: treating inline assembly as opaque C let source-target obligations survive until the wrong backend.

## Options and trade-offs

Dropping constraints or treating the operation as a no-op is easy and changes Linux behavior. Rewriting the BPF object afterward hides the compiler failure and is prohibited. MC lifting and source constraint binding require more semantic work but produce ordinary IR or a single-instruction KOperation. They fit P1/P4; acceptance and code quality still depend on the lowered program.

## Decision and rule location

[Design Compilation](../design.md) assigns assembly to LLVM MC. [AGENTS.md](../../AGENTS.md) forbids bytecode structure hiding or verifier weakening.

## Notice it early

Classify failures by stage and preserve the original assembly. Require a matched instruction/operand contract before the BPF backend. Distinguish an absent image binding from absent lowering and typed pointer authority. Rank the first emitted failure rather than choosing a later, more recognizable opcode.

## Related lessons

[exact text assembly](exact-text-assembly.md), [machine flags and atomicity](machine-flags-and-atomicity.md), [explicit relocations](explicit-relocations.md).
