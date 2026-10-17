# Record-pointer caller across remainder bounds

Recorded from `results/proto-bpf-loop-record-pointer-remainder-boundary-20261010/`. Clang/LLVM 18.1.3 targets BPF v3 for the same four-visit, remainder-last dispatcher fixture as the [smaller-bound record](proto-bpf-loop-record-pointer-smaller-bounds-20261010.md). The KVM guest is canonical Linux 7.1.8 #10, built October 6; verifier rules, JIT and budgets stay unchanged. `o` denotes scalar-index dispatch and `n` stock nonnull record-pointer dispatch.

The [admission extract](proto-bpf-loop-record-pointer-remainder-boundary-20261010.admission.csv) shows both interfaces admitting at bounds 33, 34 and 35. Processed work and state statistics remain unchanged within each interface across these remainder bounds; the pointer interface requires more completed work than the scalar interface, as retained in the [differences](proto-bpf-loop-record-pointer-remainder-boundary-20261010.proof-delta.csv). Combined with the separately measured 32 admission and 36 pointer rejection, this locates a measured transition at the additional full group, without proving monotonic behavior at other configurations.

The [execution extract](proto-bpf-loop-record-pointer-remainder-boundary-20261010.execution.csv) retains admitted BPF/native checks against a separate recurrence oracle over counts, command patterns and hot distributions. Final observables and unchanged inputs agree; there is no timing experiment. Original extracts in the [index](INDEX.md) preserve generated-code, BTF and source diagnostics.

Current assessment: bounded fixture evidence that adding these remainder visits does not increase recorded verifier work. It does not isolate why the work is unchanged, establish intermediate-effect/concurrency equivalence, select an automatic Linux transformation or supply WK gain. The [owner report](../../../experiments/proto/archive/loops/bpf-loop-record-pointer-remainder-boundary/README.md) and [lesson](../../lessons/px2-record-pointer-remainders-keep-verifier-work.md) keep those limits explicit.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
