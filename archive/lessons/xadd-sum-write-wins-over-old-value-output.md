# XADD's sum write wins over its old-value output in an aliased field

A multi-output instruction expansion can compute the right sum and flags yet commit its register outputs in the wrong order. When XADD's fields alias, restoring the old destination after writing the sum changes the final source-machine state.

## What happened

On 2026-10-10 [6145592d8](https://github.com/eunomia-bpf/ebpfos/commit/6145592d8aeb2456ab28a471ae4d1aabc2208344) published the native alias comparison using GCC 13.3.0, QEMU 8.2.2 and Linux `b809cfaaf37b` #63.

The [native register XADD control](../../experiments/proto/archive/native-abi/xadd-register-write-order/analysis.md)
compares XADD with an executed three-instruction expansion: save the old
destination in a temporary, ADD source to destination, then copy the saved
value to source. Four-vCPU KVM completes 400 comparisons, including 200 hard
timer interrupts. Separate registers agree in all 160 comparisons, as do
all 80 low/high-byte pairs within one register. Same-field operands differ
in 128 of 160 comparisons at 8/16/32/64 bits.

The native same-field operation retains the doubled input, while the
expansion restores the original value after adding. Both leave the flags
from the same sum: all 800 observed six-flag results agree with independent
addition, despite the 128 output-value differences. The sign-bit input
makes the discrepancy particularly clear: native XADD returns zero and
sets ZF, while the expansion restores a nonzero sign bit without changing
those flags. Sixteen comparisons show that combination.

## Root cause

The compiler needs original operands and both outputs, then must give the
sum write priority when output fields alias. Reversing the write order
preserves arithmetic flags but loses the sum. When the operands are BL/BH,
their fields are distinct even though their physical register is the same;
combining field updates must preserve both outputs and the bits above them.
The observed ordering agrees with the [Intel XADD reference](https://cdrdv2-public.intel.com/789589/334569-sdm-vol-2d.pdf#page=25).

Evidence: `results/px3-xadd-register-write-order-20261010-01/`, analyzed by
the prototype README with an [adjacent CSV](../../experiments/proto/archive/native-abi/xadd-register-write-order/measurements.csv).
Independent analysis matches all 1,600 full-register observations and 800
six-flag results. All expected-value, flag, CPU, interrupt, page-fault,
before/after context and timeout checks pass. The passing verdict checks
both predicted behaviors; it does not declare the sequences equivalent.
Original build, module/disassembly, archive and audit remain compressed.

This is a native register control on AMD EPYC 7R12, not BPF admission or a
compiled replacement. Memory operands, LOCK forms and other processors
were not executed. Timings include flag instrumentation, and an unexplained
23,280 ns timer-XADD outlier remains in the CSV. No product code or canonical
image changed.

## Options and trade-offs

The measured save/ADD/MOV expansion is compact but overwrites the sum on same-field inputs. Snapshotting both inputs and combining field writes with destination priority preserves the measured result; disjoint BL/BH fields still need both writes and untouched upper bits. This costs alias-aware MC lowering and possibly temporary values, with BPF code size and speed unmeasured here. Rejecting an unsupported form preserves honesty but leaves source coverage open. A native atomic helper would violate [Design P1/P2/P4](../../docs/design.md); a future eBPF or single-instruction KOperation representation must preserve the actual outputs and live flags, then pass stock admission and differential checks. Register results do not establish memory LOCK semantics.

## Decision and rule location

[Design Compilation and P4](../../docs/design.md) owns faithful instruction effects. [The prototype](../../experiments/proto/archive/native-abi/xadd-register-write-order/analysis.md) supplies this native write-priority evidence; it changes no product lowerer, verifier rule or budget. The passing control verifies predicted disagreement as well as agreement, rather than declaring the expansion equivalent.

## Notice it early

Test same-field aliases, disjoint fields in one physical register and separate registers. Capture complete outputs and flags after the full expansion. Nonzero/sign-bit inputs distinguish write priority; matching addition flags or a zero-input result can conceal the error.

## Related lessons

[CMPXCHG conditional register writes](cmpxchg-register-failure-retains-destination-upper-bits.md), [MULX input snapshots](mulx-input-snapshot-and-high-destination.md), [arithmetic flags](machine-flags-and-atomicity.md), [partial flag saves](lahf-sahf-saves-five-flags-and-clobbers-ah.md).
