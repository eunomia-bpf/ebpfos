# TSC_AUX instructions return a programmed label rather than an inherent CPU index

Recorded from `results/px3-tsc-aux-cpu-labels-20261010-01/`. GCC 13.3.0/GNU ld 2.42 builds against frozen `b809cfaaf37b`; QEMU 8.2.2 runs four-vCPU native KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC, AMD EPYC 7R12. Sequential joined workers bound to each CPU run task and pinned hard-timer calls.

An IRQ-disabled assembly window saves full TSC_AUX, programs zero/small/arbitrary/maximal unsigned labels, executes RDPID/RDTSCP and captures full parent registers/flags before restoring actual state. Independent MSR/label observations check restoration; Linux's GS-based CPU observations stay separate. The [calls, register state and verdicts](px3-tsc-aux-cpu-labels-20261010-01.cases.csv) show both instructions returning the programmed label with cleared upper destination halves, including labels outside the CPU-array range. Actual CPU and context checks remain unchanged; one hard entry also includes softirq state, without traced cause.

Current assessment: the [producer report](../../../experiments/proto/archive/native-abi/tsc-aux-cpu-labels/README.md) and [initialization-contract lesson](../../lessons/tsc-aux-label-needs-cpu-initialization-contract.md) distinguish the OS label/decoding contract from scalar instruction output. An original node-zero label matching a CPU number grants no pointer authority or universal array bound. There is no BPF admission, migration, hotplug/user/NMI protocol or timestamp-ordering proof. Timing windows include MSR writes, studied reads, snapshots, restoration and clocks; no isolated instruction or native/BPF cost, product rule or WK gain follows.

Storage, date and raw status are in the [index](INDEX.md). Young raw remains retained. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
