# proto-bpf-record-pointer-nonnull-20261010

Recorded from `results/proto-bpf-record-pointer-nonnull-20261010/`. Storage, date and raw status are in the [index](INDEX.md).

A stock KVM fixture isolates a one-visit dispatcher receiving a `const volatile Input *`: ordinary global, static noinline and global with the stock BTF parameter declaration tag `arg:nonnull`. It uses Clang/LLVM 18.1.3, BPF v3 and Linux 7.1.8 #10 in a one-vCPU guest. Source-valid calls supply a real record address.

The [admission extract](proto-bpf-record-pointer-nonnull-20261010.admission.csv) shows the ordinary global rejected on independently checked nullable memory, while static and nonnull global admit. The [failure trace](proto-bpf-record-pointer-nonnull-20261010.failure-trace.csv) retains the first memory read and actual nullable state; removing caller loop work exposes this pointer obligation rather than the predecessor's work-budget failure. The [code comparison](proto-bpf-record-pointer-nonnull-20261010.code-comparisons.csv) preserves equal unlinked global dispatcher bytes/relocations and global entry bytes; their entry relocation names agree only after comparison-time symbol substitution. The tag changes metadata, not executable operations. Static optimization removes the physical pointer parameter and reads record zero through global data, while BTF keeps its original debug prototype, so static is a different physical interface.

The [execution extract](proto-bpf-record-pointer-nonnull-20261010.execution.csv) records successful admitted BPF and separate native checks against a single-step oracle at zero/one visits. Runtime selects only targets zero and seven; the other recurrence targets are verified but unexecuted. Saved outputs and unchanged input snapshots agree, with no timing, nullable-call negative, intermediate-write or concurrency claim. Saved errno on a zero return is incidental.

This remains a bounded stock-interface diagnostic, with no generic arbitrary-pointer repair, Linux closure or WK gain. The [owner analysis](../../../experiments/proto/archive/native-abi/bpf-record-pointer-nonnull/README.md) explains the actual caller contract and optimized signature. No compiler or guest was run in this review.

Earlier observation extracts: [proto-bpf-record-pointer-nonnull-20261010.001.csv](proto-bpf-record-pointer-nonnull-20261010.001.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

Published related evidence: [admission.csv](../../../experiments/proto/archive/native-abi/bpf-record-pointer-nonnull/admission.csv).

Published related evidence: [execution.csv](../../../experiments/proto/archive/native-abi/bpf-record-pointer-nonnull/execution.csv).

Published related evidence: [px2-global-record-pointer-needs-nonnull-contract.md](../../lessons/px2-global-record-pointer-needs-nonnull-contract.md).
