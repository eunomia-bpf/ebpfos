# Equal stock counters do not predict argument-order execution cost

Recorded from `results/proto-bpf-private-continuation-argument-cycles-20261010/`. LLVM 18.1.3/BPF v3 builds pointer-first and pointer-last private steps at one/four/sixteen visits. A C++ libbpf harness runs one-vCPU/4-GiB KVM on canonical Linux 7.1.8 #10 SMP PREEMPT, AMD EPYC 7R12. Captured end, cursor-only return, caller index-before-sum reads, private stack continuation, static dispatch and global recurrences remain paired. There is no forty-visit attempt or stock budget change.

The [admission and work](proto-bpf-private-continuation-window-order-20261010.admission.csv) show all forms and the empty control admitted with equal work within each real pair. The [single-invocation checks](proto-bpf-private-continuation-window-order-20261010.checks.csv) match the oracle across counts, command patterns, distributions and recurrence cohorts. The [run scope](proto-bpf-private-continuation-argument-cycles-20261010.run-scope.csv) records harness completion separately.

The [complete timing samples](proto-bpf-private-continuation-argument-cycles-20261010.samples.csv) and [controls](proto-bpf-private-continuation-argument-cycles-20261010.baselines.csv) retain every measured window and outlier. Hardware perf cycles include user/kernel and exclude hypervisor; enabled/running equality shows no multiplexing. TSC ticks stay separate. Rotating rounds, warmups and repeated invocations use native empty-function and BPF empty-attached-getpid controls respectively. Final timed snapshots agree; intermediate repetitions are unobserved. Clocksource output is empty and its identity remains unknown.

The [timing distributions](proto-bpf-private-continuation-argument-cycles-20261010.timings.csv), [paired argument-order differences](proto-bpf-private-continuation-argument-cycles-20261010.paired-cycles.csv) and [native gaps](proto-bpf-private-continuation-argument-cycles-20261010.native-gap.csv) show workload- and step-dependent signs. Cheap BPF/native gaps stay positive in their middle halves; heavy workloads include both signs and overlaps with zero. Same-kind controls cancel within paired differences; separate-kind controls and uncontrolled code placement/host activity prevent isolating a register, spill, predictor or call cost.

Current assessment: the [producer report](../../../experiments/proto/archive/loops/bpf-private-continuation-argument-cycles/README.md) and [timing lesson](../../lessons/px2-resident-jit-timing-spread.md#px2-argument-order-cycles-vary-with-work) support measuring execution as well as admission. There is no universal order or native/BPF ratio, Linux volatile-history proof, fault/concurrency/lock/IRQ/RCU guarantee, product rule or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
