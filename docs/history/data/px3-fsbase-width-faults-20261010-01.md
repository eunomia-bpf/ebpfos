# FS-base operand widths and failed writes retain distinct machine effects

Recorded from `results/px3-fsbase-width-faults-20261010-01/`. GCC 13.3.0 and GNU ld 2.42 build against frozen `b809cfaaf37b` headers; QEMU 8.2.2 runs four-vCPU KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC, AMD EPYC 7R12. A CPU-1-bound native worker and pinned hard timer execute actual 32/64-bit WRFSBASE and paired RDFSBASE. There is no BPF/verifier/JIT result.

Selected values include zero, narrow/wide integer patterns, a private mapped page, its inspected unmapped guard and an address noncanonical at either supported address width. An IRQ-disabled window saves the original base, installs a known baseline, attempts the selected write through exception-table recovery, reads both widths into sentinel registers and restores the base before C resumes. Separate RDMSR observations verify original/restored values; GS is untouched. Workers/timers join before removal; no memory access through FS occurs.

The [calls, values, contexts and verdicts](px3-fsbase-width-faults-20261010-01.cases.csv) show 32-bit writes selecting only low input bits, 64-bit canonical writes preserving complete inputs even for the unmapped guard, and noncanonical wide writes recovering with the baseline unchanged. Narrow reads clear destination upper halves. Restoration, selector, flags and context checks pass; the watchdog notice remains retained. The recovery matches the documented noncanonical contract but does not directly trace the exception vector.

Current assessment: width, canonicality, mapping and pointer authority are separate obligations. The [producer report](../../../experiments/proto/archive/native-abi/fsbase-width-faults/README.md) and [FS-base lesson](../../lessons/fsbase-width-and-canonicality-do-not-grant-pointer-authority.md) retain this bounded AMD/KVM evidence. Successful installation grants no dereference bounds or lifetime. Timings include save/install/read/restore/recovery/clocks and untraced outliers, with no isolated cycle cost, user/NMI/GS protocol, compiled replacement or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
