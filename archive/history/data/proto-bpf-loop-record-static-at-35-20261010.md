# Static and global pointer dispatch at visit bound 35

Recorded from `results/proto-bpf-loop-record-static-at-35-20261010/`. Clang/LLVM 18.1.3 builds BPF v3 with optimized debug information, no jump tables and no strict-overflow assumption; a C++ libbpf harness executes the fixture in a one-vCPU KVM guest using canonical Linux 7.1.8 #10, built October 6. Stock verifier, JIT and budgets are unchanged.

Both interfaces pass a guarded record pointer, read the same volatile count/seed/selector and choose the same global recurrences. Four-visit countdown groups precede the remainder. The static noinline dispatcher retains caller context; the global noinline dispatcher has stock `arg:nonnull` and independent checking. Both retain a physical pointer argument; constant-argument specialization does not explain this comparison.

The [admission extract](proto-bpf-loop-record-static-at-35-20261010.admission.csv) shows both forms admitted. The [completed work differences](proto-bpf-loop-record-static-at-35-20261010.proof-delta.csv) show lower processed work for static dispatch alongside higher total/peak states and states per instruction. These are completed checks, without a detailed successful trace identifying a particular pruning mechanism. Saved code diagnostics find matching unlinked instruction bytes and dispatcher relocations; entry relocations differ by the dispatcher symbol/boundary. Equal sizes do not establish relocated or JIT byte equality.

The [execution extract](proto-bpf-loop-record-static-at-35-20261010.execution.csv) records native and admitted BPF comparisons against a single-step oracle over forward/backward/alternating/random patterns and recurrence distributions. Outputs and unchanged inputs agree through the selected visit bound. The producer [analysis and adjacent CSVs](../../../experiments/proto/archive/loops/bpf-loop-record-static-at-35/README.md) retain per-input, code, BTF and linkage evidence.

Current assessment: verification boundaries can trade processed work against retained states. This bounded fixture establishes no universal static/global resource ordering, per-iteration cost, above-bound behavior, intermediate-write equivalence, execution timing, automatic Linux lowering or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
