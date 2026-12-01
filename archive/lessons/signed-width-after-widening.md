# Widening an unsigned value lost the intended 32-bit sign

Converting a 32-bit value to an unsigned representation before widening to a signed 64-bit type does not preserve the original 32-bit sign. Arithmetic shifts and signed comparisons can therefore change even while all bits survive the conversion.

## What happened

The [October 12 proc-name prototype/CSVs](../experiments/proto/archive/loops/proc-name-int-verified-steps/analysis.md)
exercises both distinctions in real compiled Linux. Its saved cells are 64-bit,
but the name length narrows back to i32 before signed tests and the wrapping
decrement. Raw `0x80000000` bypasses the leading-zero check and decrements to
positive `0x7fffffff`, retaining 4,096 byte visits and 4,095 resumptions in
separate native/JIT KVM. The unsigned source result instead zero-extends:
invalid is `0x00000000ffffffff`. All 6,052 comparisons pass, with no width,
encoding or verifier-budget change. Raw `results/proto-proc-name-int-20261012-01/`
and `-02/` retain execution and exact-object named loads; live input facts remain open.

On 2026-09-23 [24ebda2c](https://github.com/eunomia-bpf/ebpfos/commit/24ebda2c) corrected the retired successor executor’s signed 32-bit operations. Arithmetic shift changed from `(s64)(u32)value` to `(s64)(s32)(u32)value`; signed comparisons changed from positive widened values to actual `s32` operands. The same commit changes [its historical tests](https://github.com/eunomia-bpf/ebpfos/blob/24ebda2c/tests/target-source-closure/test_target_successor_executor.py).

The repair itself is an inspected source/test correction, not an admission or guest-success result. The [successor retrospective](../history/successor-retrospective.md) records the route’s abandonment; this workstream did not run the deleted executor. Later attributed guest observations are distinguished below.

The complete [24ebda2c patch](https://github.com/eunomia-bpf/ebpfos/commit/24ebda2c14376f35d596dd4f4697a4f71c5f9790) adds two executable host-harness assertions: a signed 32-bit `-1 <= 2` branch must return one instead of taking the path returning 99; arithmetic right shift of the low 32-bit value -2 by one must return `0xffffffff`, zero-extended into the 64-bit result. The source changes more signed comparison forms and both immediate/register shift forms, while these two added controls cover only the chosen register comparison and immediate shift. The patch's one-line body records no passing invocation, timing or verifier verdict. Preserving the signed operation and preserving the ALU32 result's zero-extension are separate requirements.

At 04:20 UTC, [24a2fd4f](https://github.com/eunomia-bpf/ebpfos/commit/24a2fd4fbc68ab205164d643be2c1eadb198a904) attributes a four-vCPU KVM frontier change to this generated executor: before the repair launch returned -ESRCH, whereas after it launch stayed active in the successor runtime with two -ERANGE traces. The retained [status](https://github.com/eunomia-bpf/ebpfos/blob/24a2fd4fbc68ab205164d643be2c1eadb198a904/results/selfhost-successor-signed32-24ebda2/status.txt) says `phase=publication-stall`, `launch_state=1`, `launch_result=0`, QEMU exit zero, monitor exit one and `business_oracle=NOT_EXECUTED`. An in-flight zero result was not a completed successful launch. Its [identity](https://github.com/eunomia-bpf/ebpfos/blob/24a2fd4fbc68ab205164d643be2c1eadb198a904/results/selfhost-successor-signed32-24ebda2/identity.txt) records generated executor/runtime/kernel hashes; the complete [halt analysis](https://github.com/eunomia-bpf/ebpfos/blob/7043746d9748836333c90a010a3a2d7cc1cbb79b/docs/tmp/20260923-busybox-launch-halt-analysis.md) supplies the later mapping/error chain. This audit read these small records, not the full raw monitor stream. The [arena-mapping lesson](../history/lessons/arena-aliases-missing-page-tables.md) owns that subsequent failure.

The [600-second repeat status](https://github.com/eunomia-bpf/ebpfos/blob/d5160ad6e6677ecdeb4011590d3ec497cf33f3f8/results/selfhost-successor-signed32-24ebda2-longtimeout/status.txt) attributes identical PCs, fault address, fuel and portal count to a permanent halt. Its [identity](https://github.com/eunomia-bpf/ebpfos/blob/d5160ad6e6677ecdeb4011590d3ec497cf33f3f8/results/selfhost-successor-signed32-24ebda2-longtimeout/identity.txt) names the later 55181b28 checkout while retaining the same runtime/kernel hashes as the first record. Both files named [command.txt](https://github.com/eunomia-bpf/ebpfos/blob/24a2fd4fbc68ab205164d643be2c1eadb198a904/results/selfhost-successor-signed32-24ebda2/command.txt) and [repeat command.txt](https://github.com/eunomia-bpf/ebpfos/blob/d5160ad6e6677ecdeb4011590d3ec497cf33f3f8/results/selfhost-successor-signed32-24ebda2-longtimeout/command.txt) contain repeated runtime-probe tokens rather than a shell invocation. They therefore do not independently reconstruct how either gate was launched. These archived evidence limits do not turn the host arithmetic repair into stock admission or a BusyBox result.

## Root cause

The intermediate unsigned cast discarded the intended signed interpretation before widening. High-bit-set 32-bit values became positive 64-bit values.

## Options and trade-offs

Unsigned widening is convenient but changes signed behavior. Representing source width/sign explicitly in LLVM IR costs compiler care and permits ordinary optimization without changing semantics. Hand-written opcode interpretation adds a second semantics implementation and is forbidden in the product; the old fix is evidence of that duplication risk. P2/P4 require C++ LLVM lowering and the stock JIT, with sign-boundary differentials. No performance or stock acceptance was demonstrated by this diff.

For the operation itself, signed interpretation must be established at the source width before any widening, and the result must then follow the operation's specified width. Using a 64-bit signed comparison after zero-extension is cheaper to write but changes the sign-bit cases; sign-extending every ALU32 result would introduce a different mismatch. This is inferred from the [two boundary controls](https://github.com/eunomia-bpf/ebpfos/commit/24ebda2c14376f35d596dd4f4697a4f71c5f9790). Correct LLVM integer operations preserve those distinctions with compiler/test effort and unchanged stock budgets. The reported deeper launch supplies no isolated runtime cost or proof that all repaired opcode forms were exercised.

## Decision and rule location

[Design P2/P4](../../docs/design.md) owns width/sign fidelity; [CONTRIBUTING.md](../../CONTRIBUTING.md) prohibits a project-specific interpreter/JIT. The deleted executor remains historical evidence only.

## Notice it early

Test zero, the sign bit, all-ones and mixed upper/lower bits for every signed comparison and arithmetic shift after widening.

## Related lessons

[machine flags and atomicity](machine-flags-and-atomicity.md), [bpf call abi](bpf-call-abi.md), [product generators](product-generators.md).
