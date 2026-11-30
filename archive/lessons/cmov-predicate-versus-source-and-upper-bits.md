# A false memory CMOV can fault and change the destination's upper half

CMOV's predicate does not guard every instruction effect. Its memory source
is accessed regardless of the predicate; a successful false 32-bit CMOV in
64-bit mode clears the upper half of the destination register.

## What happened

On 2026-10-10 [cd956d33](https://github.com/eunomia-bpf/ebpfos/commit/cd956d33a0508a3e0cc2f53e49766a32e6abe1d3), the [native CMOV control](../../experiments/proto/archive/native-abi/cmov-predicate-effects/analysis.md)
compared literal memory CMOVNZ and an explicit branch around MOV, with two
widths, two source mappings and both predicates in task and actual hard-timer
contexts. Its four-vCPU KVM run completed 1,024 cases / 512 hard interrupts,
with zero expected-result/context/guard failures and guest exit zero.

All 128 false-predicate CMOV cases with an unmapped source faulted, while
all 128 corresponding branch controls skipped the load without a matching
fault. True-predicate unmapped cases faulted in both forms. All 384 faults
were supervisor non-present reads at the selected source, with exactly one
tracepoint observation each. Recovery retained the full initial destination.

All 64 mapped false 32-bit CMOV cases cleared its nonzero upper 32 bits;
false branch controls and false 64-bit CMOV preserved the full destination.
Half of the 128 taken, mapped 64-bit cases used a source equal to the original
destination and completed without a value change. These observations keep
fault status, selected value and destination-width effects distinct.

Raw `results/px3-cmov-predicate-effects-20261010-01/` retains the native module,
disassembly and complete logs, with an intact original archive. Its README
and adjacent [1,028-row CSV](../../experiments/proto/archive/native-abi/cmov-predicate-effects/measurements.csv)
analyze every case. No compiler lowering, BPF admission or JIT ran.

## Root cause

The [Intel CMOV reference, page 287](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=287)
places the unconditional source access before destination selection and
specifies upper-half clearing for the successful false 32-bit path in
64-bit mode. Faults on that source occur before the destination result
commits; the tested default exception-table continuation writes only status.
The native branch control uses JE to skip MOV, which has a different fault
and upper-half effect when the predicate is false. Instruction disassembly
confirms these separate paths, rather than inferring them from a C condition.

## Options and trade-offs

A branch around the load is simple but loses CMOV's false-path fault and,
for 32-bit destinations, upper-half clearing. Preserving the load before
selection and the width-specific destination result matches the measured
native obligation; a stock memory proof must authorize that unconditional
access. This prototype implements no compiler solution or verifier rule.
Its timings include clocks and the fault observer, with an 86.450 µs outlier;
no isolated instruction cost, compiled speedup or speculative behavior follows.

Explicit width and fault sequencing costs lifter analysis and control coverage while preserving Linux's machine effects under [Design P2/P3/P4](../../docs/design.md). Proving only the taken-path address is insufficient for stock admission of the unconditional source access. Additional source loads cannot be introduced casually either: the control supplies no MMIO equivalence or lifetime rule. No implemented lowering or performance comparison follows from these options.

## Decision and rule location

[Design P4 and Verification](../../docs/design.md) own faithful source effects and
memory authorization. The result is a native differential target, not a WK
fix, permission to skip faults or a new machine-operation admission contract.

## Notice it early

Exercise a false condition with a genuinely unmapped memory source. Preserve
explicit assembly in the branch control so compiler if-conversion cannot
collapse the comparison. Record the full 64-bit destination even for a
32-bit instruction, and give it nonzero upper bits. Track actual fault status
separately from unchanged values; a successful selected source may equal the
old destination. Context checks do not turn IRQ disable into page-fault
disable. No MMIO, user access, NMI, concurrent writer or reclamation was tested.

## Compiler recurrence, 2026-10-11

The [MC lowering repair and CSV](../../experiments/p-asm-files/BATCH.md)
found the same obligation lost during LLVM optimization: a non-sideeffect
memory CMOV became an ordinary load followed by a select. When its predicate
folded false, O2 deleted the load. The frozen baseline's optimized control
contains only the old destination return; it even gains `memory(none)`.
Its invalid scalar-source BPF control admits because the emitted program
contains no source read. This is a compiler defect, not a verifier defect.

The shared MC emitter preserves memory CMOV16/32/64 reads with volatile LLVM
loads before selecting the destination. Three candidate host methods pass;
the baseline fails five subcontrols. The existing family, now also tested
without `asm volatile`, matches 1,024/1,024 separate native/BPF KVM cases,
all sixteen predicates and full destination widths. The load-only scalar
control rejects at the preserved read; it is never executed. Four existing
register-width controls still pass. Raw
`results/p-cmov-access-20261011.tar.gz` retains the two frozen compilers,
optimized IR, BPF disassembly and actual guest/verifier logs; its adjacent
[13-row CSV](../../experiments/p-asm-files/cmov-access-20261011.csv) keeps
those results separate from unmeasured original-body and WK gains.

Keeping the instruction's required read constrains dead-load elimination;
it does not introduce a second read, guard the read with the predicate,
authorize an unsafe address, or implement fault recovery. A volatile source
test alone masked this compiler trap: include a non-sideeffect source and
inspect optimized IR as well as destination values. The native fault
prototype above supplies the separately measured false-path obligation.
No new fault execution, MMIO equivalence or context contract follows.

## Related lessons

[Fault status before a later store](fault-status-store-effects.md),
[memory bit-index address](bit-index-address-versus-base-operand.md),
[instruction machine effects](machine-flags-and-atomicity.md).
