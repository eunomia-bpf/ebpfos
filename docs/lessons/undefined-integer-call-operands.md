# An undefined LLVM integer argument still needed a BPF scalar

LLVM may eliminate the useful value of an unused integer formal while retaining the call’s physical argument position. The BPF backend must still supply a defined scalar register for the independently checked prototype; sending an unrelated pointer register does not implement that ABI.

## What happened

On 2026-10-09 [a03e02b1](https://github.com/eunomia-bpf/ebpfos/commit/a03e02b1) initialized literal undefined/poison integer call operands up to 64 bits after optimization, only on the BPF path. [Focused controls](../../tools/componentizer/test_undefined_scalar_calls.py) preserve defined integers, pointer arguments, wider integers, intrinsics and host-target operands. [The V record](../history/2026-10-10-v-verifier-rounds.md#status) reports `free_area_init_core` restored in WK `181325`: three zone calls emitted `r3 = 0`, while a real separate callee still rejected at a memory store. The output control’s old ABI pass rejected `R3 is not a scalar`; the repaired separate-KVM control accepted with matching results.

The mixed full-run +75 is not this rule’s isolated gain. This lane inspected the records and ran no compiler or KVM experiment.

On 2026-10-11 the [five-register constant control](../../experiments/v-verifier/FIVE-REGISTER-CONSTANTS-20261011.md) repeats the
physical-slot trap: its first stock KVM load rejects `R1 is not a scalar`
after `memory_configure`, because LLVM omits the unused `memory_step` input
move while BTF retains that scalar argument. No BPF case executes. Making
both exported inputs observable in this generic control preserves the
required moves; this is a control correction, not a new unused-scalar rule.
The failed object, source and log remain in
`results/v-five-register-constants-20261011/failed-differential/` and its
adjacent artifact directory. The earlier literal-undef repair alone does not
establish that every optimized unused formal receives a physical argument.

## Root cause

A literal undefined integer operand survived to a call boundary where stock verification required scalar argument state. Its lack of a source-defined value did not remove the ABI slot.

## Options and trade-offs

Retaining an arbitrary leftover register is cheap but can pass the wrong verifier class. Choosing zero is a valid refinement of a literal undefined integer and small ABI work; it does not license replacing unknown but defined inputs or pointer capabilities. Removing physical arguments needs consistent caller/callee/type changes and more effort. P2/P3/P4 require preserving all defined source behavior and the stock prototype check; the control establishes no product speedup.

## Decision and rule location

The existing BPF ABI finalization pass owns literal integer refinement; [design Compilation/P4](../design.md) preserves source values, and [AGENTS.md](../../AGENTS.md) excludes disguising real bytecode structure or verifier rejection.

## Notice it early

Inspect each final call register and literal operand after optimization, including unused formals. Test defined, pointer, intrinsic and wide operands as exclusions.

## Related lessons

[bpf call abi](bpf-call-abi.md), [optimizer attributes effects](optimizer-attributes-effects.md), [probe defined return register](probe-defined-return-register.md).

The October18 [unused native suffix class/CSVs](../../experiments/p-asm-files/unused-tail-20261018/analysis.md) finds executable poison branches already present in the retained simple_write_begin IR. SSA cleanup of undefined inputs cannot prove a native argument is unobserved. The suffix rule refuses executable undef/poison operands (including constant aggregates),while allowing obsolete debug-only poison;the source input and initial host candidate are retained. No successful activation of this poisoned body is claimed. Raw: `results/p-unused-tail-20261018/`.
