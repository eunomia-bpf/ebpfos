# Static pointer dispatch at visit bound 36

Recorded from `results/proto-bpf-loop-record-static-at-36-20261010/`. Clang/LLVM 18.1.3 builds BPF v3 with optimized debug information, no jump tables and no strict-overflow assumption. A C++ libbpf harness uses a one-vCPU KVM guest, canonical Linux 7.1.8 #10 built October 6, with unchanged stock verifier, JIT and budgets. The guarded record pointer, volatile count/seed/selector and global recurrences match the preceding bound-35 fixture; four-visit groups precede the remainder.

The [admission extract](proto-bpf-loop-record-static-at-36-20261010.admission.csv) shows static caller-context dispatch admitted while the global stock-nonnull dispatcher exhausts caller processed work. Its final failure is during address formation; independent callee validation does not begin, and no invalid-memory diagnostic supplies the terminal reason. The [work differences](proto-bpf-loop-record-static-at-36-20261010.proof-delta.csv) compare one completed verification with a capped failed prefix, so they cannot rank two completed proofs. Static work rises against its admitted bound-35 predecessor; this is an adjacent bound observation, not a general per-iteration cost or monotonicity result.

The [execution extract](proto-bpf-loop-record-static-at-36-20261010.execution.csv) records admitted static BPF and both native forms matching the single-step oracle across command patterns, recurrence distributions and the selected visit domain. Rejected global BPF never executes. Both dispatchers retain a physical pointer argument and matching unlinked instruction bytes; entry relocations differ by static/global symbol. The producer [analysis and CSVs](../../../experiments/proto/archive/loops/bpf-loop-record-static-at-36/README.md) preserve full failure trace, linkage, BTF and adjacent-bound evidence.

Current assessment: verification boundary and contract affect admission despite matching generated instructions. This bounded fixture finds no static failure threshold, timing ranking, intermediate-write equivalence, automatic Linux lowering, field-authority rule or WK gain. The [existing resource lesson](../../lessons/px2-static-pointer-dispatch-work-and-states-diverge.md) records the completed/prefix distinction.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
