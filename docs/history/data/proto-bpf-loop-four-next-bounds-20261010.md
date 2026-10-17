# proto-bpf-loop-four-next-bounds-20261010

Raw: `results/proto-bpf-loop-four-next-bounds-20261010/`. Date, storage and raw availability: [inventory](INDEX.md).

The [committed fixture report](../../../experiments/proto/archive/loops/bpf-loop-four-next-bounds/README.md) analyzes remainder-first and remainder-last walks at bounds 37, 38 and 39. Clang/LLVM 18.1.3 emits BPF v3 with the saved overflow flag; one-vCPU KVM loads against the in-place October 6 canonical image using unchanged stock rules and budgets.

The [admission CSV](proto-bpf-loop-four-next-bounds-20261010.admission.csv) preserves each entry's load return, verifier work/state statistics and rejection tail. Remainder-first entries exhaust processed work at every tested bound; remainder-last entries admit and their saved BPF checks match separate native checks and the single-step oracle. Work counters stay equal within each form despite additional remainder cases. That observation establishes neither a pruning mechanism nor the next failure boundary. Rejected entries have no BPF execution or JIT result.

The fixture uses captured bounded count, volatile command bytes, ordered visits and shared recurrence bodies. Its final snapshots check values and unchanged inputs; they do not prove intermediate writes, faults, concurrency or Linux behavior. The experiment CSVs preserve code, stack, oracle and execution detail. No generic source transformation, WK gain or CPU speedup is inferred. This saved-data review ran no compiler or guest.

CSV extracts: [proto-bpf-loop-four-next-bounds-20261010.001.csv](proto-bpf-loop-four-next-bounds-20261010.001.csv), [proto-bpf-loop-four-next-bounds-20261010.admission.csv](proto-bpf-loop-four-next-bounds-20261010.admission.csv).

Reader inspection version: 9.
Table format revision: 2.
