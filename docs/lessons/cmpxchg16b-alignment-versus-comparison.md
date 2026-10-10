# CMPXCHG16B faults differ from failed comparisons

The [native alignment control](../../experiments/proto/cmpxchg16b-alignment-faults/README.md)
uses two-word operands wholly inside a live, writable 64-byte allocation.
Offset 16 is 16-byte aligned; offset 24 is naturally aligned for `u64` but
8 modulo 16. Expected words either match memory or differ by XOR 1.

Final raw `results/px3-cmpxchg16b-alignment-faults-20261010-02/` contains
512 cases, 256 actual hard timers, 256 exception-table recoveries, 128
exchanges and 128 ordinary mismatches. Every misaligned operation faults,
independent of the expected words. All guards and context checks pass.
The adjacent [CSV](../../experiments/proto/cmpxchg16b-alignment-faults/measurements.csv)
also retains the earlier run's 448 surviving cases and explicit log-loss
record; its missing 64 cases are not reconstructed.

An ordinary mismatch returns the old memory words in RDX:RAX. A recovered
fault leaves those registers at their initialized input values with this
fixture's default exception-table entry. Thus a mismatch at the aligned
address and a fault with mismatching input at the misaligned address leave
identical memory contents but different expected-register outputs.
Successful exchanges update both memory words. Unchanged contents do not
establish that no write occurred: the ordinary comparison instruction can
write the old value back.

The [Intel instruction manual](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=285)
specifies the 16-byte alignment requirement, a general-protection exception
for its violation, and expected-register replacement on ordinary mismatch.
The actual control records the fixup branch rather than tracing the vector.
The image-revision [general-protection handler](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/kernel/traps.c)
tries exception-table recovery; its [default fixup handler](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c)
redirects IP and clears AX/DX only when the entry requests those flags.
`_ASM_EXTABLE` here requests neither. The fixture's stub supplies explicit
fault status and forces software success to zero. That value is not a
measurement of ZF after a fault.

Recovery also works in these actual non-sleepable, IRQ-disabled hard-timer
callbacks. `pagefault_disabled()` remains zero; CPU, interrupt state and
preemption count remain unchanged across every operation. This is a mapped
instruction-alignment fault, so it demonstrates no sleeping page-fault
resolution or general permission to recover arbitrary interrupt faults.

Compiler consequence: access width, object bounds and lifetime need the
instruction's stronger alignment precondition as well. A KOperation's
exceptional result must preserve the source's fixup and register behavior;
collapsing it into ordinary compare failure changes the observed outputs.
A two-word operand also retains its write authority on a mismatching path.
This control adds no admission rule and runs no compiler lowering, BPF
verifier or JIT. No competing writer, cross-architecture test, unmapped
address or NMI ran. The observations are a small native diagnostic, not an
atomicity or exception-safety proof.

Aligned median observations are 40 ns in each context; misaligned task
medians are 3,800/3,780 ns and hardirq medians 4,630/5,725 ns. They include
clock reads, result code and guest exception handling. They support the
cost distinction in this guest, not physical cycle costs or end-state
performance. Original raw, warnings and transport limitations are analyzed
in the prototype README and remain compressed.
