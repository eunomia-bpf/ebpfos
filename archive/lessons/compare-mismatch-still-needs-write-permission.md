# A compare/exchange mismatch still needs write permission

Unchanged bytes after a compare/exchange mismatch do not make the operation a read-only access. The native instruction can fault on write protection and preserve different expected-register values, so a load or a writable-alias substitution changes Linux behavior even when the compiler predicts the comparison result correctly.

## What happened

On 2026-10-10, [ee865e2c](https://github.com/eunomia-bpf/ebpfos/commit/ee865e2c1fbd2b87c675b2d8a0a26c53cb0b1c67) published this native KVM control and its 517-row CSV. Eleven compressed files remain under the cited raw run. The fixed guest reports Linux 7.1.8 #63, GCC 13.3 and ld 2.42 under QEMU 8.2.2; no BPF compiler, admission or JIT ran. [Environment and measured scope](../../experiments/proto/archive/native-abi/cmpxchg-readonly-mismatch/analysis.md).

The [native compare/exchange control](../../experiments/proto/archive/native-abi/cmpxchg-readonly-mismatch/analysis.md)
uses writable and read-only kernel mappings of one physical page, with
CR0.WP enabled. All operands are 16-byte aligned and wholly inside a mapped
64-byte window. Expected values match or deliberately differ from memory;
both `LOCK CMPXCHGQ` and `LOCK CMPXCHG16B` run in task and actual hard-timer
context. Ordinary loads succeed through each selected address first.

Raw `results/px3-cmpxchg-readonly-mismatch-20261010-01/` contains **512
cases, 256 actual hard interrupts, 256 recovered faults, 128 exchanges and
128 ordinary mismatches**. Every read-only operation faults, including all
128 read-only mismatches. Every such fault has one stock page-fault trace
record at the operand with hardware error code 3: a supervisor write access
blocked by page protection. All 1,024 preceding word reads match. All memory,
alias, guard and context checks pass. The prototype's neighboring
[CSV](../../experiments/proto/archive/native-abi/cmpxchg-readonly-mismatch/measurements.csv)
retains all cases, mapping facts, results and the clock-watchdog notice.

A writable mismatch returns the old value in the instruction's expected
registers; the recovered read-only mismatch leaves their initialized input
values intact. Both leave memory contents old. For the 8-byte instruction,
only the low expected word is an instruction result; the high CSV output
is unchanged C bookkeeping and its adjacent memory word stays old.
For the 16-byte instruction both expected words follow the measured rule.
The fault stub explicitly supplies `success=0`; this is not ZF after a fault.

## Root cause

Final byte equality hides access authority and exceptional register effects. The measured protection faults establish that the mismatching operation still requires writable selected storage in this control.

The [Intel instruction manual](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=283)
describes a destination write cycle on either comparison outcome, with the
old value written back on mismatch. That explains why unchanged contents
are compatible with a write-permission requirement. The control measures
hardware fault classification and final bytes, rather than bus cycles.
The image-revision [error bits](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/include/asm/trap_pf.h),
[page-fault handling](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/fault.c)
and [default exception fixup](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c)
explain the traced write-protection fault and retained expected registers.
The default entry requests no AX/DX clearing flags.

## Options and trade-offs

A writable-destination contract preserves the measured Linux permission and register behavior at the effort of proving authority for the actual selected pointer. A faithful single-instruction KOperation would still need complete access and exception contracts under [Design P1/P2/P4](../../docs/design.md) and stock checking; this experiment adopted none. Runtime costs of these compiler choices remain unmeasured, and the fault-wrapper clocks do not rank them.

Compiler consequence: compare/exchange needs writable storage on the
mismatch path too. Proving a loaded value differs does not permit replacing
the instruction with a read-only load: the native read-only address faults
and leaves different register results. Redirecting to a writable alias
would also change its source status. Bounds, alignment and shared physical
page identity do not supply write authority through the selected pointer.
No compiler rule, BPF admission condition or verifier extension was added.

## Decision and rule location

The permission obligation remains in [Design memory safety](../../docs/design.md) and the [memory-model idiom](../history/idioms/memory-model.md). This native result does not adopt a lowering, verifier extension or typed-store rollout. The prototype README owns the bounded evidence; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution scope and publication before retirement.

These mapped permission faults recover with IRQs disabled in the hard
callbacks and `pagefault_disabled()` zero. CPU, preemption/hardirq counts
and IRQ state remain unchanged at every operation boundary. The result
establishes neither sleeping-fault permission nor arbitrary IRQ/NMI recovery.
No competing writer, permission transition or unmapped page ran. Faulting
median observations include the trace observer and guest exception path;
large timing outliers and the earlier watchdog notice remain explicit in
the README. Raw remains compressed, with its analysis and small CSV committed.

## Notice it early

Test both comparison outcomes through the actual selected mappings. Record input/output registers, traced access classification, fault status and final bytes separately. Check ordinary reads first, and identify exception-fixup software results explicitly. A final-memory-only oracle would miss the observed mismatch distinction.

## Related lessons

[CMPXCHG16B alignment](cmpxchg16b-alignment-versus-comparison.md), [store events versus final values](store-event-versus-final-value.md), [read-only alias stores](read-only-alias-nofault-stores.md), [typed-memory obligations](typed-memory-model.md).
