# Static pointer dispatcher through the eleventh loop group

Recorded from `results/proto-bpf-loop-record-static-eleventh-group-20261010/`. Clang/LLVM 18.1.3 builds BPF v3 with optimization/debug information, no jump tables and no strict-overflow assumption. A C++ libbpf harness uses one one-vCPU KVM guest, canonical Linux 7.1.8 #10 built October 6, with unchanged verifier, JIT and budgets. Private static noinline record dispatchers retain physical pointer arguments; four-visit groups precede the remainder and shared global recurrences match the preceding fixture.

The [admission extract](proto-bpf-loop-record-static-eleventh-group-20261010.admission.csv) admits visit bounds 41–43 and rejects 44 on processed work during caller-context dispatch. Fixed emitted sizes, small frames and falling peak states do not predict admission. The [work differences](proto-bpf-loop-record-static-eleventh-group-20261010.proof-delta.csv) keep the final capped failed prefix distinct from completed verification costs. Earlier scalar-index controls have the same measured 43/44 endpoints; this pointer boundary advances neither endpoint.

The [execution extract](proto-bpf-loop-record-static-eleventh-group-20261010.execution.csv) preserves admitted BPF and native checks against a single-step oracle across the selected count, distribution and command-pattern domains. Bound-44 native executes, rejected bound-44 BPF does not. The producer [analysis and CSVs](../../../experiments/proto/archive/loops/bpf-loop-record-static-eleventh-group/README.md) retain guard-byte/linkage controls, source identities and the terminal failed trace; successful logs provide aggregate work only.

Current assessment: an observed adjacent admission boundary for this fixture/toolchain, without general loop limits, monotonicity, per-iteration cost, timing, intermediate-write equivalence, automatic Linux lowering or WK gain. The [resource lesson](../../lessons/px2-static-pointer-dispatch-work-and-states-diverge.md) preserves the completed/prefix distinction.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
