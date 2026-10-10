# proto-bpf-loop-record-nonnull-work-20261010

Recorded from `results/proto-bpf-loop-record-nonnull-work-20261010`; storage, date and raw availability are in the [index](INDEX.md).

This continuation restores the forty-visit bound for the pointer-dispatch fixture: ordinary global, static noinline and global with stock `arg:nonnull` BTF metadata. It uses four-visit groups with remainder last, identical pointer-based records and Clang/LLVM 18 on canonical Linux 7.1.8 #10.

The [admission extract](proto-bpf-loop-record-nonnull-work-20261010.admission.csv) preserves completed static admission and both global work-limit failures. The annotated and unannotated global forms stop at the same caller instruction with identical saved work/state counters and failure tail. Thus the one-visit nonnull contract repair does not resolve this caller work limit; independent callee checking has not been reached here. Smaller global peak states do not establish cheaper completed verification or its pruning cause. No budget was changed.

The [execution extract](proto-bpf-loop-record-nonnull-work-20261010.execution.csv) records checks of the admitted static BPF program and separately built native variants against the bounded oracle over zero through forty visits and four command patterns. Both rejected global BPF programs remain unexecuted. No timing or whole-image run occurs. The result retains a bounded distinction between a nullable callee contract and caller verification work, without a Linux rule, WK gain or general proof. No compiler or guest was run during this review.

Earlier observation extracts: [proto-bpf-loop-record-nonnull-work-20261010.001.csv](proto-bpf-loop-record-nonnull-work-20261010.001.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
