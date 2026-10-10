# A failed bulk store retains its completed writes

On 2026-10-10 the [nofault store prototype](../../experiments/proto/nofault-store-prefix/README.md)
executed 9,600 native store calls and 9,600 deliberately unsuitable compiled
user-helper calls in a real four-vCPU KVM guest, including 4,800 hard timer
callbacks. Native bulk controls compiled Linux's C store body locally with
stock exception-table macros; the private core copy function was not called.
The module disassembly retained 8/4/2/1-byte store instructions.

Of 3,456 native EFAULT calls, 1,472 retained completed prefixes totaling
16,768 bytes. A 15-byte copy with 12 writable bytes retained 12; a 24-byte
copy with 12 writable retained eight. All per-call prefix, outside-range and
execution-state checks passed. All 600 final case snapshots showed zero
additional mapped changes from the failing store itself, including crossing
single MOV stores. Those snapshots are the last of 16 calls per case, not
instrumentation after every partial store and not a universal atomicity proof.

## Cause and trade-offs

The exception continuation exits the copy without undoing stores that already
completed. Its error code does not mean that destination memory is unchanged.
This differs from the [read-helper prefix erasure](kernel-nofault-copy-prefix.md):
the source operation here writes directly into the faulting destination.
Preserving source behavior requires the actual widths, store order and fault
continuation. Bulk substitution is convenient only where its memory effects
match what the source can observe; rollback would introduce different writes.
Instruction-level treatment costs compiler and entry work and still needs
stock write authority. No product lowering or verifier change was made.

The admitted `bpf_probe_write_user` control wrote no kernel bytes. Its 4,800
task calls returned EFAULT on kernel addresses, while 4,800 interrupt calls
returned EPERM because Linux checks `in_interrupt()` first. Direct stores
through a `bpf_rdonly_cast` pointer separately rejected with `only read is
supported`. Neither successful program admission nor read typing establishes
kernel write authority. IRQ, preemption, RCU and inherited page-fault counts
0/2 were preserved at the measured boundaries.

## Evidence and rule location

Raw KVM evidence: `results/px3-nofault-store-prefix-20261010-02/`. The prototype
README analyzes it, and its neighboring [CSV](../../experiments/proto/nofault-store-prefix/measurements.csv)
records counts, verdicts, destination snapshots and context checks. The
earlier `results/px3-nofault-store-prefix-20261010-01/` was only a host link
failure, analyzed separately there. [Design P4](../design.md) owns preservation
of source memory effects; [AGENTS.md](../../AGENTS.md) owns execution scope.
[Linux maccess](../../kernel/mm/maccess.c) and
[the user helper](../../kernel/kernel/trace/bpf_trace.c) explain the behavior.

To expose the distinction, place a guard after differently sized writable
prefixes, use a distinct byte pattern and compare the full mapped destination
plus status. Completed writes and the failing instruction's own effects are
separate quantities. This fixed-image result leaves NMI, MMIO, concurrent
observers, permission faults and other architectures open.
