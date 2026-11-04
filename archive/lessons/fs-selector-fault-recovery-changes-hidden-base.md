# Selector-load recovery type changes the full FS base

Identical faulting instructions and continuations can have different source
effects when their exception-table types select different recovery handlers.
Equal final selectors do not establish equal hidden segment state.

## What happened

On 2026-10-10 [c07eab406](https://github.com/eunomia-bpf/ebpfos/commit/c07eab406bcc0d686f6da027a260443399b0e418)
published these controls. The [producer README and CSV](../../experiments/proto/archive/native-abi/fs-selector-fault-recovery/README.md)
retain GCC 13.3.0/GNU ld 2.42, frozen `b809cfaaf37b` headers/source,
native Linux build #63 and QEMU 8.2.2/AMD EPYC 7R12.

The [native selector-fault prototype](../../experiments/proto/archive/native-abi/fs-selector-fault-recovery/README.md)
executed 512 calls in a four-vCPU KVM guest, including 256 hard timers.
Its analysis cites `results/px3-fs-selector-fault-recovery-20261010-01/`; the
adjacent [517-row CSV](../../experiments/proto/archive/native-abi/fs-selector-fault-recovery/measurements.csv)
retains all complete state comparisons, timings and the initial host-audit
failure. All guest checks pass.

With the same MOV-to-FS instruction and local continuation, ordinary
exception-table recovery retained the complete installed base in all 128
faulting cases. Linux's `EX_TYPE_CLEAR_FS` recovery returned zero in all
128. The final visible selector was zero in both cases. Ninety-six paired
nonzero inputs therefore had different hidden state despite identical
visible selectors and successful continuation. The 32 zero-input pairs
looked equal, so testing only zero bases would have missed the difference.

The actual module contains both type 1 and type 5 records. Frozen source
`b809cfaaf37b:arch/x86/mm/extable.c`, retained with the raw outputs, implements
the clear-FS handler by loading zero, with an additional user-data selector
load when required by the null-segment CPU flag. Frozen `segment.h` attaches
that handler to `__loadsegment_fs()`. The [upstream handler](https://github.com/torvalds/linux/blob/master/arch/x86/mm/extable.c)
corroborates this recovery effect; it is not the failed MOV's own write.

The guest reports `X86_BUG_NULL_SEG=0`. Invalid selectors are the kernel-data
selector with RPL 3 and an index beyond the measured GDT limit. The local
fault marker records actual recovery; the vector/error code was not traced.
Full original/restored bases, selectors, flags and contexts pass. No memory
access through FS, user entry, NMI or BPF execution was tested.

For lifting, interpret the instruction and its exception-table contract
together. A failure path can have extra machine-state effects; retaining
the pre-fault operand state is not always the source behavior. The existing
instruction/section semantics requirement in [design.md](../../docs/design.md) owns
this obligation. No verifier rule or product repair was added.

## Root cause

The clear-FS exception type adds a native selector clear before returning
to the same continuation. A failed MOV's own write semantics therefore
do not describe the whole Linux source operation. The source-backed handler
and nonzero paired bases establish this observed distinction; the recovery
marker supplies no separately traced vector/error code. The initial host
audit also assumed exactly two exception records, overlooking two type-9
records from inline RDMSR. Its repair reuses the same completed guest and
does not rerun execution. [Complete audit and retained failures](../../experiments/proto/archive/native-abi/fs-selector-fault-recovery/README.md).

## Options and trade-offs

These choices are inferred from the paired exception records and frozen
handler source. Modeling the opcode alone is cheap but misses recovery
effects. Treating every fixup as preserving operands fails the clear-FS
cases; treating every fixup as clearing state fails ordinary recovery.
Interpreting the source's exception type and data together with its opcode
preserves Linux behavior, with section decoding, CPU-condition modeling and
per-handler differential effort. Zero-only test bases reduce test work but
cannot discriminate these effects. Stock admission must still check the
resulting proof/typed accesses, and base scalars supply no pointer permission.
This follows [Design P1/P3/P4/P7/P8](../../docs/design.md) without a budget change.
Instrumented fault windows select no isolated recovery cost or efficient
compiled implementation.

## Decision and rule location

[Design Compilation and KOperations](../../docs/design.md) owns instruction/section
semantics. The [probe](../../experiments/proto/archive/native-abi/fs-selector-fault-recovery/probe.c)
uses both native exception types; the
[exception-table lesson](exception-table-types.md) retains the compiler
obligation. No executed BPF lowering, scheduler switch or general recovery
proof is established by this native control.

## Notice it early

Pair identical invalid-selector inputs across exception types with nonzero
bases. Inspect all emitted exception records rather than assuming the visible
test instructions are the only producers. Keep initial host-audit failure,
actual guest pass, later corrected audit and absent vector trace separate.
[Measured complete fields](../../experiments/proto/archive/native-abi/fs-selector-fault-recovery/measurements.csv).

## Related lessons

[Hidden base and visible selectors](fs-selector-equality-does-not-preserve-hidden-base.md),
[exception-table types](exception-table-types.md),
[inline MSR exception records](inline-msr-reads-add-exception-records.md).
