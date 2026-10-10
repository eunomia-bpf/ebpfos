# Pointer-returning compare/exchange candidate, October 3

Raw: `results/m3-pointercmp-20261003.tar.gz`. [The historical report](../toolchain-before-end-state/m3-busybox-set/STATUS.md) describes a single generated operation-table change for pointer-returning atomic compare/exchange and its paired full selected-set test. Saved control and candidate inputs use compiler `c23c4ae8701ac7c834b83dae4f3f89f50a4de8e4`, the separately recorded checked-root revision, the same linked IR/image paths, operation-ID hash and Clang/LLVM 18.1.3. Both arms run real four-vCPU KVM load batches; archived guest logs identify Linux 7.1.8 #1, Clang/LLD 18.1.3.

The [per-function outcome CSV](m3-pointercmp-20261003.tar.gz.outcomes.csv) preserves complete paired compilation, load, verification and first failures. The [diagnostic CSV](m3-pointercmp-20261003.tar.gz.diagnostics.csv) shows input settings and outcome distributions. The compiled-name and admitted-name sets are identical. Advancing some closures beyond assembly preflight does not by itself produce an additional object or admission. The report says the zero-gain generator change was removed; this paired result supports that decision.

The report also describes a focused `wake_q_add` compilation that reaches a scalar-entry pointer rejection. That is separate from this archive's final full-set comparison and is not promoted to a successful executed callback or differential test. Synthetic-entry loading here does not execute the source body or establish its object authority.

The extraction hold was headerless `kop-ids.tsv`. The [historical writer](https://github.com/eunomia-bpf/ebpfos/blob/12f7f42c9/tools/componentizer/plan/koperation_image_ids.sh) emits operation and decimal image BTF function ID for its descriptor; the supplemental CSV preserves each named pair. They are image-specific compiler inputs, not process exits, offsets or portable operation identities. Earlier [first](m3-pointercmp-20261003.tar.gz.001.csv) and [second](m3-pointercmp-20261003.tar.gz.002.csv) extracts remain intact.

These are historical zero-gain observations for the saved input and transitional native/arena route, retired by [the current design](../../design.md). They establish no current compiler admission, component execution, semantic proof or eBPF-kernel boot. This data review streamed selected text without a compiler or guest rerun or copying images, IR, BTF or objects. Storage and retirement are in the [inventory](INDEX.md).

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
