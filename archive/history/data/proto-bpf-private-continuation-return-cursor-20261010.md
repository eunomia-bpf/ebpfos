# Returned cursor reduces small-step work but loses larger-step admission

Recorded from `results/proto-bpf-private-continuation-return-cursor-20261010/`. Clang/LLVM 18.1.3 compiles C source at BPF v3 with `-O2 -g -fno-jump-tables -fno-strict-overflow`. A C++ libbpf harness runs one-vCPU/4-GiB KVM on canonical Linux 7.1.8 #10 SMP PREEMPT, with unchanged stock verifier/JIT/budgets. Both forms initialize the same private scalar stack continuation, retain one call for zero count, stop after completion and preserve continuation/result stores. Static record-pointer dispatch calls the same global recurrences.

The [admission/work extract](proto-bpf-private-continuation-return-cursor-20261010.admission.csv) pairs returning Boolean completion with returning cursor to a caller holding the captured end. Cursor reduces processed work at one/four visits but rejects at sixteen visits where the flag admits. Both forty-visit forms exhaust the unchanged work limit. Cursor steps shrink in the [producer's code comparison](../../../experiments/proto/archive/loops/bpf-private-continuation-return-cursor/README.md); generated value flow changes too, so no isolated comparison-opcode cost follows. Capped failures cannot estimate eventual work, and lower peak state occupancy does not imply admission.

The [final checks](proto-bpf-private-continuation-return-cursor-20261010.checks.csv) preserve native and admitted BPF agreement with the single-visit oracle over masked counts, recurrence distributions and command walks. Rejected BPF forms never execute. The [run scope](proto-bpf-private-continuation-return-cursor-20261010.run-scope.csv) retains guest/harness completion. No timings, intermediate observations or step-call instrumentation are collected.

Current assessment: progress representation affects caller-context stock checking despite matching physical argument/result types. It establishes no general threshold, independent pointer authority, Linux lowering, BPF cycle claim or WK gain. Final-state agreement cannot establish volatile read/write histories, faults, concurrency or lock/IRQ/RCU continuation safety. The [cursor-return lesson](../../lessons/px2-returned-cursor-shrinks-code-but-loses-sixteen-visit-admission.md) records that scope.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
