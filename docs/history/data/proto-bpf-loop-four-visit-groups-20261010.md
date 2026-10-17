# proto-bpf-loop-four-visit-groups-20261010

Raw: `results/proto-bpf-loop-four-visit-groups-20261010`. Date, storage and availability: [inventory](INDEX.md).

This real KVM fixture compares paired and four-visit explicit-pointer countdown groups at bounds 34, 35 and 36 under `-fno-strict-overflow`. It retains first-position remainder handling, captured 64-bit counts, branch dispatch and independent single-step oracle/native checks across the saved command patterns. The guest is Linux `7.1.8 #10`, built October 6.

The admission CSV shows the paired controls passing at 34/35 and failing at 36, while every four-visit variant reaches the unchanged stock processed-work limit. The third-byte bounds failure from the preceding three-visit attempt is absent from these four-visit tails; exhausting work still prevents admission. Rejected entries have native comparisons but no executed BPF or JIT measurements. The original extract preserves execution totals, compiler summaries, oracle scope and failure traces. Successful paired comparisons do not validate the rejected variants as BPF programs.

This is a bounded loop-representation measurement, with no verifier budget change, timing claim, generic Linux admission gain or whole-kernel result. Finite native correctness checks and bounded pointer arithmetic alone do not guarantee affordable verification. Current compiler behavior requires a separate containing run.

CSV extracts: [proto-bpf-loop-four-visit-groups-20261010.001.csv](proto-bpf-loop-four-visit-groups-20261010.001.csv), [proto-bpf-loop-four-visit-groups-20261010.admission.csv](proto-bpf-loop-four-visit-groups-20261010.admission.csv), [admission.csv](../../../experiments/proto/archive/loops/bpf-loop-four-visit-groups/admission.csv).

Reader inspection version: 9.
Table format revision: 2.
