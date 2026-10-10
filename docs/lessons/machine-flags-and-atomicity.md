# Instruction values alone did not preserve machine effects

An instruction can return the expected integer while changing carry, overflow, direction flag or atomicity incorrectly. These effects drive later Linux control flow and memory access.

## What happened

On 2026-10-10, `RDRAND64r` blocked three image bodies, including
`extract_entropy` (175 reached closures). The shared MC emitter lacked the
instruction and its inline dispatch rejected it before translation. The
`RDSEED` native wrapper also used `SETCCm`, beyond the old flag-first recipe.
The generic rules now bind the random value and CF, clear OF/SF/ZF/PF, and
preserve flags through register or one-byte memory `SETcc` outputs. `RDRAND`
has its own descriptor; it does not use the `RDSEED` recipe.

The [Intel SDM, RDRAND/RDSEED](https://cdrdv2-public.intel.com/782151/253667-sdm-vol-2b.pdf#page=545)
defines availability through CF and zero data on failure. Independent native
and eBPF invocations have different hardware random observations, so the
family comparison checks defined flags and value relationships in each
invocation and retains availability counts separately. Evidence:
`results/p-rng-20261010.tar.gz`; 1,024 separate native/eBPF KVM pairs passed
those checks. Both guests observed zero failures: the failure-return path
was not exercised, and the test establishes no random-distribution property.
Four original bodies newly compiled; only the `RDSEED` wrapper was admitted.
The other three stopped at unresolved callees before stock verification.
The memory-output control was rejected for a one-byte store at offset 40
of a 40-byte map value; the new `SETCCm` rule retains stock bounds checking.

The 2026-10-10 XArray failures have separate records:
[unlocked old-bit results](unlocked-bit-carry-contract.md) and
[the stale catalog-count assertion](catalog-header-count-assumption.md).

The [P planner archive](../history/2026-10-10-p-planner-rounds.md) records defined bit scans, CMPXCHG, XADD old-value outputs and bit-string addressing in 2026-10-03–06. The [inline-assembly archive](../history/2026-10-10-p-inline-asm-rounds.md) records later signed SUB/CMP predicates, caller DF preservation across C memory intrinsics, and unlocked XADD/CMPXCHG at their actual addresses. It distinguishes 1,024-case KVM family differentials from unchanged or pending full-image gains.

The 2026-10-10 findings have separate files: [initialized array atomic spans](initialized-array-atomic-span.md) and [padding-control target layout](padding-control-target-layout.md).

On 2026-10-03, [c8bd1c71](https://github.com/eunomia-bpf/ebpfos/commit/c8bd1c71) records a 64-bit `*ri8` lifting bug surviving a differential corpus restricted to 32-bit registers and immediates. Extending the host corpus to all 39 claimed forms covered 64-bit SUB/OR/XOR, negative immediates and `bsfq`; 100,000 inputs per form then matched the native oracle. This is a repaired instruction-width defect and a coverage lesson, not 39 stock admissions or a KVM execution claim. Test accepted operand forms and immediate sign extension, rather than one representative mnemonic alone.

## Root cause

Inference: modeling only the destination register missed architectural state that subsequent source instructions observe. LOCK and unlocked forms also have different concurrency guarantees.

## Options and trade-offs

Value-only rules are cheap but not Linux-equivalent. Over-strengthening every memory RMW to an atomic can add cost and obscure context guarantees. Complete register/flags/address semantics plus exact supported KOperations takes more effort and fits P1/P4. Stock acceptance is necessary but does not prove SMP ordering; family differentials need flags and neighboring bytes, with separate concurrency controls.

## Decision and rule location

[Design P1/P4](../design.md) requires per-instruction semantics and original ordering. [Per-CPU idiom](../idioms/per-cpu-pointers.md) preserves width, volatility and atomicity.

## Notice it early

List all read/written registers, flags and bytes, plus atomic/context requirements. Test failure paths, overflow and packed or unaligned operands.

## Related lessons

[llvm fence](llvm-fence.md), [execution context](execution-context.md), [assembly stack and vectors](assembly-stack-and-vectors.md).
