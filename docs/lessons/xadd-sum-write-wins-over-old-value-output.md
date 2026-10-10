# XADD's sum write wins over its old-value output in an aliased field

The [native register XADD control](../../experiments/proto/xadd-register-write-order/README.md)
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

The compiler needs original operands and both outputs, then must give the
sum write priority when output fields alias. Reversing the write order
preserves arithmetic flags but loses the sum. When the operands are BL/BH,
their fields are distinct even though their physical register is the same;
combining field updates must preserve both outputs and the bits above them.
The observed ordering agrees with the [Intel XADD reference](https://cdrdv2-public.intel.com/789589/334569-sdm-vol-2d.pdf#page=25).

Evidence: `results/px3-xadd-register-write-order-20261010-01/`, analyzed by
the prototype README with an [adjacent CSV](../../experiments/proto/xadd-register-write-order/measurements.csv).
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
