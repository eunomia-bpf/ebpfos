# A smaller caller reaches the nullable global callee

Recorded from `results/proto-bpf-loop-record-nullable-callee-20261010/`. Clang/LLVM 18.1.3 targets BPF v3 for a bound-35, four-visit/remainder-last record dispatcher. The actual canonical KVM guest is Linux 7.1.8 #10 SMP PREEMPT, built October 6. Stock verifier/JIT and budgets remain unchanged. Scalar-index, unannotated global record-pointer and stock `arg:nonnull` global record-pointer interfaces retain the same record values, recurrences and bounded command walks.

The [admission extract](proto-bpf-loop-record-nullable-callee-20261010.admission.csv) shows the scalar and nonnull interfaces admitting. The unannotated pointer caller gets beyond the earlier caller-work barrier, then independent `ordinary_record` validation starts with `mem_or_null` and rejects its first record dereference. Nonnull known at selected caller sites does not establish the unannotated global function's contract. The [work differences](proto-bpf-loop-record-nullable-callee-20261010.proof-delta.csv) keep that rejected prefix separate from the completed nonnull and scalar checks; they do not establish cheaper completed verification for the failed form.

The [execution extract](proto-bpf-loop-record-nullable-callee-20261010.execution.csv) preserves admitted BPF and all native interfaces checked against the recurrence oracle over command patterns, counts and hot distributions. Final results and unchanged inputs agree; the rejected form never executes as BPF. Timing is absent. Original observation extracts in the [index](INDEX.md) preserve generated-code and source facts.

Current assessment: a smaller caller exposes a separate callee contract barrier that the earlier work-limit rejection concealed. Adding the stock nonnull contract is an explicit fixture interface decision, not inferred authority for arbitrary Linux pointers. These bounded checks supply no automatic Linux lowering, intermediate-effect proof or WK gain. The existing [global-pointer lesson](../../lessons/px2-global-record-pointer-needs-nonnull-contract.md) records that independent contract distinction.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
