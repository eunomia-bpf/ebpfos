# A register-only opcode did not describe its exception handler's storage effects

An MSR instruction has register operands, but its configured exception handler can perform logging and stack reporting. Excluding callback-storage effects from the opcode alone would erase those operations; treating safe register-output recovery identically to unchecked recovery instead loses useful source-effect precision.

## What happened

On 2026-10-10 [3b74b97b](https://github.com/eunomia-bpf/ebpfos/commit/3b74b97b) decoded safe MSR exception metadata in the C++ MC effect analysis. The [report](../archive/experiments/sc-static-calls/safe-msr-effects.md) and [27-row CSV](../archive/experiments/sc-static-calls/safe-msr-effects-20261010.csv) compare 27 sites in seven canonical functions under LLVM 18.1.3. Safe read/write sites in `__rdmsr_safe_on_cpu` and `__wrmsr_safe_on_cpu` lose two source write-effect summaries; 25 sites and all 27 source calls remain unchanged. Existing MC controls and product build passed. Raw: `results/sc-safe-msr-effects-20261010.tar.gz`. No KVM differential or WK gain was measured, and APIC/clock target sets remained open.

## Root cause

The configured [x86 exception handlers](../../kernel/arch/x86/mm/extable.c) distinguish unchecked types 8/9, which call logging/reporting code, from safe types 10/11, which update saved registers and continuation. The [committed classifier](https://github.com/eunomia-bpf/ebpfos/commit/3b74b97b) checks packed type/register data, opcode and continuation boundaries before narrowing storage effects. Register-only normal execution does not establish register-only fault execution.

## Options and trade-offs

Keeping unknown effects is conservative and may block target closure. Classifying all MSR opcodes as storage-free is simpler and loses real handler effects. Decoding actual configured exception metadata costs compiler analysis and negative controls while retaining both normal and fault behavior. Unchecked/logging/MCE handlers, malformed records, wrong opcodes, invalid destinations and real writes retain their effects. This changes no source calls or stock-verifier semantics; runtime speed and admission coverage are unmeasured. Exact instruction plus section interpretation fits [Design P1/P2/P4](../../docs/design.md), unlike a per-function exemption or a newly trusted recovery service.

## Decision and rule location

[MC source-effect analysis](../../tools/componentizer/indirect_calls/asm_control_effects.h) owns classification; [Design Compilation](../../docs/design.md) owns configured section semantics and closed target sets. The rule describes effects and implements neither MSR execution nor exception recovery. [CONTRIBUTING.md](../../CONTRIBUTING.md) keeps the stock safety/evidence boundary.

## Notice it early

Inspect the precise fault handler alongside the opcode. Pair safe and unchecked forms, logging handlers, malformed/register destination records and adjacent memory writes. Preserve source calls and attribute each changed summary before predicting a closure gain; the cited scoped comparison predicts none by itself.

## Related lessons

[Exception-table recovery types](exception-table-types.md), [scalar port storage effects](scalar-port-callback-effects.md), [assembly write census](assembly-write-destination-census.md), [fault-dependent stores](fault-status-store-effects.md).
