# Argument order changes physical code without changing measured checking work

Recorded from `results/proto-bpf-private-continuation-argument-order-20261010/`. Clang/LLVM 18.1.3 compiles C at BPF v3 with `-O2 -g -fno-jump-tables -fno-strict-overflow`. A C++ libbpf harness runs one-vCPU/4-GiB KVM on canonical Linux 7.1.8 #10 SMP PREEMPT. Stock verifier/JIT/budgets remain unchanged. Paired static private steps use `(state,end,cursor,index,sum)` or `(sum,end,cursor,index,state)` at one/four/sixteen/forty visits.

Both callers read private volatile index before sum once per call, including zero count, initialize the same private continuation, capture byte-range end and carry cursor-only returns. Early stop, state/result stores, final publication, dispatcher and global recurrences remain. The [verdicts and work](proto-bpf-private-continuation-argument-order-20261010.admission.csv) show identical counters within each pair, with smaller steps admitted and both forty-visit forms rejected at the unchanged work limit. Failed prefixes provide no eventual completed-work comparison; successful loader returns remain success despite incidental saved errno.

The [final comparisons](proto-bpf-private-continuation-argument-order-20261010.checks.csv) retain native and admitted-BPF agreement with the single-visit oracle across count, command and recurrence cohorts. Rejected BPF never executes. The [scope](proto-bpf-private-continuation-argument-order-20261010.run-scope.csv) preserves guest/harness completion. The [producer report](../../../experiments/proto/archive/loops/bpf-private-continuation-argument-order/README.md) and adjacent code/BTF extracts retain the changed argument registers, instruction bytes and larger-step pointer spill source, while frame sizes and dispatcher bytes remain paired controls.

Current assessment: parameter position alone supplies no measured checking benefit in this fixture. Equal counters do not prove identical verifier paths or execution cost. Existing [caller-index obligations](../../lessons/px2-caller-index-preserves-cursor-return-admission.md) remain applicable. There are no timings or intermediate histories, general Linux lowering, fault/concurrency/lock/IRQ/RCU guarantee, independent pointer authority, product rule or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
