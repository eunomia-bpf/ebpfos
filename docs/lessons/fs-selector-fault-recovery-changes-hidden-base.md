# Selector-load recovery type changes the full FS base

The [native selector-fault prototype](../../experiments/proto/fs-selector-fault-recovery/README.md)
executed 512 calls in a four-vCPU KVM guest, including 256 hard timers.
Its analysis cites `results/px3-fs-selector-fault-recovery-20261010-01/`; the
adjacent [517-row CSV](../../experiments/proto/fs-selector-fault-recovery/measurements.csv)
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
instruction/section semantics requirement in [design.md](../design.md) owns
this obligation. No verifier rule or product repair was added.
