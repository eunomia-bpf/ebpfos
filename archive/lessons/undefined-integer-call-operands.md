# An undefined LLVM integer argument still needed a BPF scalar

LLVM may eliminate the useful value of an unused integer formal while retaining the call’s physical argument position. The BPF backend must still supply a defined scalar register for the independently checked prototype; sending an unrelated pointer register does not implement that ABI.

## What happened

On 2026-10-09 [a03e02b1](https://github.com/eunomia-bpf/ebpfos/commit/a03e02b1) initialized literal undefined/poison integer call operands up to 64 bits after optimization, only on the BPF path. [Focused controls](../../tools/componentizer/tests/test_undefined_scalar_calls.py) preserve defined integers, pointer arguments, wider integers, intrinsics and host-target operands. [The V record](../history/2026-10-10-v-verifier-rounds.md#status) reports `free_area_init_core` restored in WK `181325`: three zone calls emitted `r3 = 0`, while a real separate callee still rejected at a memory store. The output control’s old ABI pass rejected `R3 is not a scalar`; the repaired separate-KVM control accepted with matching results.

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

The existing BPF ABI finalization pass owns literal integer refinement; [design Compilation/P4](../../docs/design.md) preserves source values, and [AGENTS.md](../../AGENTS.md) excludes disguising real bytecode structure or verifier rejection.

## Notice it early

Inspect each final call register and literal operand after optimization, including unused formals. Test defined, pointer, intrinsic and wide operands as exclusions.

## Related lessons

[bpf call abi](bpf-call-abi.md), [optimizer attributes effects](optimizer-attributes-effects.md), [probe defined return register](probe-defined-return-register.md).

The October18 [unused native suffix class/CSVs](../../experiments/p-asm-files/unused-tail-20261018/analysis.md) finds executable poison branches already present in the retained simple_write_begin IR. SSA cleanup of undefined inputs cannot prove a native argument is unobserved. The suffix rule refuses executable undef/poison operands (including constant aggregates),while allowing obsolete debug-only poison;the source input and initial host audit are retained. No successful activation of this poisoned body is claimed. Raw: `results/p-unused-tail-20261018/`.

The October18 [complete poison-control class/CSVs](../../experiments/p-asm-files/source-poison-20261018/analysis.md) exposes why the late audit is insufficient: retained d_lru_add/d_lru_del have literal poison branches,then O2 converts them into assumptions/traps. The real named BusyBox guest hits UD2 in compiled d_lru_add+0x7f/0x81;withdraw all17 old load admissions and11 prepared entries from this scoped attempt. The first cached source-control pass now uses the existing undefinedOperand diagnostic before transformations,invalidating unguarded lowering prefixes. All30 retained inputs refuse;all30 configured C inputs pass,18 clean objects/authorities/KVM verdicts remain identical. Five complete clean loads retain closure refusals;no link credit. Raw:`results/p-source-poison-20261018/initial-before/runtime/compiled-serial.log.gz`;8 LLVM controls and83 cache tests are diagnostic checks.


The October19 [boundary-input recurrence](../../experiments/p-asm-files/binding-followup-20261019/analysis.md) starts from freshly retained C,not already-poisoned control. IPO puts poison in an unused native pointer argument;checked_null_uses then makes that pointer a branch condition. Its later optimization can hide undefined control from the verifier. The guard producer now refuses literal undef/poison before comparison or branch insertion. All30 saved roots run together:6 compiler refusals replace undefined guards;withdraw5 unsafe diagnostic loads,valid losses0. All13 remaining executable/authority pairs and12 earlier clean inputs are identical;6 family refusals and37 other guard controls pass. Two native/replacement KVM pairs keep0 active and12 equal BusyBox windows;no function-execution claim. opt creates an empty output before its nonzero failure;file existence is not success. Positive native caller contracts and unused-pointer ABI projection remain separate obligations.

The October 24 [private-packet cleanup replay](../../experiments/p-asm-files/private-packet-20261024/analysis.md) folds exact empty tied-register pointer identities only on compiler-owned packet storage. Inlining checked readers exposes dead poison PHIs; ordinary LLVM control-flow cleanup removes them, but the unused-suffix proof first retains definedness of the original body and every inlined reader. Original executable undef/poison still refuses, including poison on an originally dead branch; debug-only unknown values remain permitted.
