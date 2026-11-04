# Fault-recovery type changes hidden FS base despite equal visible selectors

Recorded from `results/px3-fs-selector-fault-recovery-20261010-01/`. GCC 13.3.0/GNU ld 2.42 build against frozen `b809cfaaf37b` headers/source; QEMU 8.2.2 runs four-vCPU native KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC, AMD EPYC 7R12. A CPU-1 worker and pinned hard timer compare ordinary and clear-FS exception-table recovery across zero/narrow/wide/private-page bases and valid/invalid selectors. SGDT establishes the out-of-table selector. No memory access through FS occurs; GS remains unchanged.

An IRQ-disabled assembly window saves actual selector/base, installs the test state and executes MOV FS. Both exception fixups reach the same fault marker and continuation; Linux's native exception handler supplies the distinct recovery effects. Full base, visible selector and flags are read before cleanup, which restores the actual selector before its base. Separate RDMSR observations check restoration; workers and timers join before removal.

The [cases, state and verdicts](px3-fs-selector-fault-recovery-20261010-01.cases.csv) show ordinary recovery retaining nonzero installed bases for invalid selectors while clear-FS recovery zeros them. Final visible selectors agree; zero-base paired inputs can match despite both faulting. Valid zero/kernel-data selectors clear the base. Complete restored-state and incoming-context checks pass. The [grouped audit](px3-fs-selector-fault-recovery-20261010-01.grouped-audit.csv) retains paired fault and context results. This guest reports no null-segment bug; no exception vector/error code was separately traced.

The [initial host audit failure](px3-fs-selector-fault-recovery-20261010-01.audit-attempt.csv) preserves an incorrect fixed exception-record assumption. Inline RDMSR emitted extra records; the corrected audit preserves them and checks relevant MOV-FS recovery types without another guest. See the [inline-MSR lesson](../../lessons/inline-msr-reads-add-exception-records.md).

Current assessment: the [producer report](../../../experiments/proto/archive/native-abi/fs-selector-fault-recovery/README.md) and [recovery-effect lesson](../../lessons/fs-selector-fault-recovery-changes-hidden-base.md) support preserving the original exception contract as well as the instruction. This native bounded fixture establishes no BPF admission, scheduler/user/NMI replacement or pointer authority. Timings include state installation, snapshots, recovery, cleanup, clocks and untraced waits; no isolated instruction cost, native/BPF overhead or WK gain follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
