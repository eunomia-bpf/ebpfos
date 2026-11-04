# Unlifted x86 constraints reached LLVM BPF

Leaving source assembly on the BPF path produces target-selection and register-allocation failures that cannot be repaired with verifier annotations.

## What happened

[02a00b9](https://github.com/eunomia-bpf/ebpfos/commit/02a00b9), recorded in [abandoned paths](../history/2026-10-01-abandoned-paths.md), showed direct x86 Kbuild IR codegen was insufficient. The [P planner archive](../history/2026-10-10-p-planner-rounds.md) and [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) retain `invalid register/token name` and unallocatable `{@cc..}`, `{ax}`, `{cx}` constraints across October runs. These are compiler-stage failures, before stock load.

The 2026-10-10 [895fe045](https://github.com/eunomia-bpf/ebpfos/commit/895fe045)
control exposed separate traps now recorded in their own files:
[implemented MC rules without image bindings](mc-rule-without-image-binding.md)
and [later diagnostics displacing the first blocker](first-emitted-failure-attribution.md).
Their raw evidence remains in `results/p-core-rmw-20261010.tar.gz`;
neither diagnostic correction added admission credit.

The [deadline candidate prototype/CSV](../../experiments/proto/archive/loops/deadline-next-verified-steps/analysis.md)
repeats the backend refusal with unused module assembly rather than an operation
inside the selected function. Its canonical leaf contains no assembly or
external callee, but extraction retains native return thunks from other
translation units. LLVM BPF reports `invalid register/token name` and fails to
write a native NOP sequence before any guest. Clearing that unrelated module
text repairs the diagnostic; all source function instructions remain, including
its volatile reads. Separate native/eBPF KVM then matches 600 candidate searches
and 34,268 ordered reads. Raw preparation is retained under
`results/proto-deadline-next-20261013-01/`, execution under `-02/`.
This supplies neither an assembly lowering nor permission to remove assembly
used by a selected source body.

## Root cause

The original constraints refer to x86 registers and flags unavailable to BPF register allocation. Inference: treating inline assembly as opaque C let source-target obligations survive until the wrong backend.

## Options and trade-offs

Dropping constraints or treating the operation as a no-op is easy and changes Linux behavior. Rewriting the BPF object afterward hides the compiler failure and is prohibited. MC lifting and source constraint binding require more semantic work but produce ordinary IR or a single-instruction KOperation. They fit P1/P4; acceptance and code quality still depend on the lowered program.

## Decision and rule location

[Design Compilation](../../docs/design.md) assigns assembly to LLVM MC. [AGENTS.md](../../AGENTS.md) forbids bytecode structure hiding or verifier weakening.

## Notice it early

Classify failures by stage and preserve the original assembly. Require a matched instruction/operand contract before the BPF backend. Distinguish an absent image binding from absent lowering and typed pointer authority. Rank the first emitted failure rather than choosing a later, more recognizable opcode.

## Related lessons

[exact text assembly](exact-text-assembly.md), [machine flags and atomicity](machine-flags-and-atomicity.md), [explicit relocations](explicit-relocations.md).
