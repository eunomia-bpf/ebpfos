# Repeated stock loads retain private-step agreement; final timing assessment pending

Recorded from `results/proto-bpf-private-continuation-repeated-loads-20261010/`. LLVM 18.1.3/BPF v3 compiles unchanged pointer-first/last private steps at four/sixteen visits and an empty control from one small ELF. A C++ libbpf harness loads each entry independently with its own data map and keeps the load groups resident. Native code/data stay fixed. One-vCPU/4-GiB KVM runs canonical Linux 7.1.8 #10 with unchanged stock verifier/JIT/budgets.

The [loads and work](proto-bpf-private-continuation-repeated-loads-20261010.admission.csv) admit all groups with paired counters. The [single-invocation checks](proto-bpf-private-continuation-repeated-loads-20261010.checks.csv) retain oracle agreement. The complete [timing samples, first part](proto-bpf-private-continuation-repeated-loads-20261010.samples-1.csv) and [second part](proto-bpf-private-continuation-repeated-loads-20261010.samples-2.csv), with [controls](proto-bpf-private-continuation-repeated-loads-20261010.baselines.csv), retain forward/reverse schedules, rotating load-group order and final snapshot agreement. Intermediate repetitions remain unobserved. Hardware cycles and TSC ticks stay separate; enabled/running equality shows no multiplexing.

Only the cheap forward hot-target workload is measured. Native empty-function and BPF empty-attached-getpid controls remain different entry paths. Loads change JIT placement and data maps together; temporal order, warming, predecessor windows and host scheduling remain confounders. Native windows labelled by load still use unchanged native code/data. Raw observations establish completion, not a general argument-order choice or isolated placement effect.

Current assessment: measured snapshots and load outcomes are recorded, while the [producer report](../../../experiments/proto/bpf-private-continuation-repeated-loads/README.md) is completing derived contrasts/extraction. Raw remains held for that final assessment. There is no product change, Linux effect-history proof, fault/concurrency/lock/IRQ/RCU guarantee or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Young raw remains retained. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
