# Selected XRSTOR footprint run retains failed expectations

Recorded from `results/px3-xrstor-selected-footprint-20261010-01/`. Frozen-header GCC native module and QEMU KVM use existing Linux 7.1.8-b809cfaaf37b-dirty #63, four virtual CPUs and 512 MiB. [Commands](px3-xrstor-selected-footprint-20261010-01.commands.csv) preserve build/setup. The task owns FPU state and attempts XRSTOR64 from aligned mapped data, a short mapped extent before a guard, or an unmapped guard, with selected state and copied header variants. Original state is restored before ordinary C.

[Cases](px3-xrstor-selected-footprint-20261010-01.cases.csv) retain both emitted initialization sequences separately by invocation, request/layout/header, registers, trap recovery, four observed state words, MXCSR, restored/returned state, context, memory checks and clock windows. The guest exits 1 and orchestration reports failure. [Failed expectations](px3-xrstor-selected-footprint-20261010-01.failed-expectations.csv) select actual nonzero value errors: mapped-short layout with AVX/full-mask requests faults with vector 14, including a zero prepared state bitmap. Registers/state observations remain data; no guessed expected success or transactional failure behavior replaces them.

Current assessment: this is a completed guest diagnostic with semantic check failures, not a passing footprint matrix. The original executed-source snapshot is retained separately from the evolving probe. Final fault-access interpretation and the reason for repeated initialization remain for the producer's diagnosis; raw stays on a documented hold. No BPF admission, ownership transfer, general rollback or compiled boot conclusion follows.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
