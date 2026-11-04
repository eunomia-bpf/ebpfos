# proto-bpf-loop-four-tenth-group-20261010

Raw: `results/proto-bpf-loop-four-tenth-group-20261010`. Date, storage and raw availability: [inventory](INDEX.md).

This continuation compares remainder-last four-visit loops at bounds 39, 40, 41 and 42, retaining captured bounded count, volatile command bytes and ordered recurrence visits. Clang/LLVM 18.1.3 uses BPF v3 and the saved overflow flag. The real KVM guest reports canonical Linux 7.1.8 `#10`, built October 6; stock verifier work limits are unchanged.

The [admission CSV](proto-bpf-loop-four-tenth-group-20261010.admission.csv) preserves every load, work/state counter and failure tail. Bound 39 still admits; bounds 40, 41 and 42 exhaust processed work. Saved results report successful BPF checks for the admitted entry and separate native/oracle checks. Rejected entries have no BPF execution or JIT measurements. The tenth group is source arithmetic context for the observed boundary, not a proven cause of verifier state growth.

The generic CSV retains the execution summary, code comparisons and scoped verifier logs. This locates a failure boundary for this fixture under its actual compiler output; it supplies no generic Linux bound, WK gain, concurrency/fault proof or performance result. This saved-data review ran no compiler or guest.

CSV extracts: [proto-bpf-loop-four-tenth-group-20261010.001.csv](proto-bpf-loop-four-tenth-group-20261010.001.csv), [proto-bpf-loop-four-tenth-group-20261010.admission.csv](proto-bpf-loop-four-tenth-group-20261010.admission.csv).

Reader inspection version: 9.
Table format revision: 2.
