# Passing private sum as argument five preserves small-step admission

Recorded from `results/proto-bpf-private-continuation-caller-sum-20261010/`. Clang/LLVM 18.1.3 compiles C at BPF v3 with optimization/debug information and `-fno-jump-tables -fno-strict-overflow`. A C++ libbpf harness runs one-vCPU/4-GiB KVM on canonical Linux 7.1.8 #10 SMP PREEMPT; stock verifier/JIT/budgets stay unchanged. Paired private steps pass state, captured end, cursor and caller-read index; the new form additionally passes eight-byte sum as argument five instead of reading it in the step.

Both preserve index-before-sum volatile reads once per call, including zero count, state/result stores, final publication, cursor-only return, early stop, static dispatcher and global recurrences. The [load verdicts/work](proto-bpf-private-continuation-caller-sum-20261010.admission.csv) show admission for both one/four/sixteen-visit forms and work-limit rejection for both forty-visit forms. Caller sum preserves one-visit work and slightly increases larger successful checks, without reducing total/peak states. Failed prefixes estimate no eventual completed work.

The [final comparisons](proto-bpf-private-continuation-caller-sum-20261010.checks.csv) match the single-visit oracle for native and admitted BPF across retained count, recurrence and command cohorts; rejected BPF never executes. The [scope](proto-bpf-private-continuation-caller-sum-20261010.run-scope.csv) retains guest/harness completion. The [producer report](../../../experiments/proto/archive/loops/bpf-private-continuation-caller-sum/README.md) preserves four/five physical arguments and unchanged individual frames despite changed register and code placement.

Current assessment: removing the remaining step read preserves this private fixture's admissions without reducing frames or checker work. Existing [caller-index obligations](../../lessons/px2-caller-index-preserves-cursor-return-admission.md) apply; no isolated mechanism or read/call cost follows. There are no timings or intermediate histories, general Linux lowering, fault/concurrency/lock/IRQ/RCU guarantee, public pointer authority, product rule or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
