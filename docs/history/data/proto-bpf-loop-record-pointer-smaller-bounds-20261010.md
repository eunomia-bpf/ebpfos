# Record-pointer caller at smaller visit bounds

Recorded from `results/proto-bpf-loop-record-pointer-smaller-bounds-20261010/`. Clang/LLVM 18.1.3 compiles a C fixture at BPF v3 with optimization, debug information and `-fno-strict-overflow`; a C++ libbpf harness runs it in a one-vCPU KVM guest. The saved guest is canonical Linux 7.1.8 #10 SMP PREEMPT, built October 6. Stock verifier, JIT and budgets are unchanged.

The caller uses four-visit countdown groups with remainder last, a guarded masked record index, 64-bit counts and command pointers. It compares a global scalar-index dispatcher (`o32`/`o36`) with a global record-pointer dispatcher carrying stock `arg:nonnull` (`n32`/`n36`). The `o` prefix means index here, not an unannotated pointer control. Both dispatchers read the same record values and call the same recurrences; moving address formation also changes caller instructions.

The [admission extract](proto-bpf-loop-record-pointer-smaller-bounds-20261010.admission.csv) shows that both interfaces admit at bound 32, while only the scalar interface admits at 36. The pointer-36 caller exhausts the unchanged processed-instruction limit during address formation. The [work differences](proto-bpf-loop-record-pointer-smaller-bounds-20261010.proof-delta.csv) compare completed checks at 32; differences at 36 include a capped failed prefix and cannot estimate a completed proof. Lower peak state occupancy does not make that rejection cheaper or identify its cause.

The [execution extract](proto-bpf-loop-record-pointer-smaller-bounds-20261010.execution.csv) records admitted BPF checks and native checks against the single-step oracle over forward, backward, alternating and random command patterns, with hot recurrence distributions and zero/nonzero counts. Outputs and unchanged inputs agree. The rejected pointer-36 program never executes, and the experiment contains no timing comparison. The [original extract](proto-bpf-loop-record-pointer-smaller-bounds-20261010.001.csv) retains source diagnostics and saved code statistics.

Current assessment: this is bounded fixture evidence for interface placement and caller work, with unmeasured intermediate bounds. It establishes neither an exact admission threshold nor automatic Linux lowering, intermediate-write equivalence or WK gain. A smaller dispatcher/frame does not by itself predict less verifier work. The now-published [producer report](../../../experiments/proto/archive/loops/bpf-loop-record-pointer-smaller-bounds/README.md) and [lesson](../../lessons/px2-nonnull-record-loop-admits-eight-groups.md) document the caller-work limit; this record uses the compressed run data directly.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
