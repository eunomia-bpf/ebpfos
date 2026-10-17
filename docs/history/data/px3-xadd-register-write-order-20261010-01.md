# XADD register aliases require sum-write priority

Recorded from `results/px3-xadd-register-write-order-20261010-01/`. A GCC 13.3.0 native module runs actual register XADD and an executed save/ADD/MOV expansion in a four-vCPU KVM guest, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, GNU ld 2.42 and QEMU 8.2.2. CPU-1 task and hard-timer cases cover boundary operands at 8/16/32/64 bits, independent registers, identical registers and both high/low byte directions.

The [case extract](px3-xadd-register-write-order-20261010-01.cases.csv) joins matching CASE/STATE/TAIL coordinates and preserves full register snapshots, original operands, expected results, arithmetic flags, context and timings. A direct saved-input audit reproduces both executed forms. XADD reads original operands, writes the old destination to its source, then lets the destination sum win when both outputs alias. The tested expansion reverses those writes: identical-register cases can retain the old value despite equal addition flags. Independent registers and disjoint high/low byte fields agree. Narrow writes preserve unwritten bits except that 32-bit destinations clear their upper halves; an untouched independent register retains its full value.

The [setup and verdict extract](px3-xadd-register-write-order-20261010-01.verdict.csv) reports passing designed comparisons, including expected disagreement with the reversed-write control. Equal flags do not establish equal register results. Timings include clocks, dispatch, flag preparation and recording; outliers remain observations rather than instruction-cycle rankings.

Current assessment: an expansion needs original input snapshots and destination-sum priority for aliased outputs. This native control does not execute a compiler replacement, memory XADD, LOCK atomicity, stock BPF admission or a whole-image run. Its saved audit is diagnostic evidence for these operands and guest, not a general equivalence proof.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

The producer has published its [full report](../../../experiments/proto/archive/native-abi/xadd-register-write-order/README.md) and [alias-write lesson](../../lessons/xadd-sum-write-wins-over-old-value-output.md), with the same native execution boundaries.
