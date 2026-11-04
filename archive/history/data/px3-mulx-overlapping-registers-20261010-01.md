# MULX with overlapping input and output registers

Recorded from `results/px3-mulx-overlapping-registers-20261010-01/`. A GCC 13.3.0 native module runs on BMI2-capable AMD EPYC 7R12 hardware through a four-vCPU KVM guest, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63. The saved console identifies GNU ld 2.42 and KVM. The probe executes actual 32-bit and 64-bit MULX with implicit RDX, explicit R10 and R8/R9 output controls; this is a native instruction experiment, not a compiler repair or stock BPF load.

The [case extract](px3-mulx-overlapping-registers-20261010-01.cases.csv) preserves operand boundary pairs, distinct outputs, outputs overlapping either input, and coincident outputs. MULX reads both original inputs before committing destinations. In AT&T syntax the low destination precedes the high destination; coincident destinations retain the high product half. Written 32-bit registers clear their upper halves, while unwritten registers retain their full value. Arithmetic flags remain unchanged for both flag seeds, unlike MUL/IMUL flag behavior.

Each task context is pinned and preemption-disabled; the hard-timer counterpart records actual hard-IRQ context and the returned context. Native unsigned-wide multiplication and the independent Python integer audit agree with the full output register snapshots. The [terminal verdict](px3-mulx-overlapping-registers-20261010-01.verdict.csv) retains failures, interrupts and discriminating alias cases. The [original extract](px3-mulx-overlapping-registers-20261010-01.001.csv) records the saved build, guest and audit observations.

Current assessment: the measured overlaps require input snapshots and high-destination priority in a lowering. The owner [report](../../../experiments/proto/archive/native-abi/mulx-overlapping-registers/README.md) and [lesson](../../lessons/mulx-input-snapshot-and-high-destination.md) record that compiler requirement. Elapsed values include clocks, dispatch, flag preparation and result storage; timer wait outliers remain in the extract and are not instruction-cycle measurements. This native fixture supplies no BPF admission, Linux-wide equivalence or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
