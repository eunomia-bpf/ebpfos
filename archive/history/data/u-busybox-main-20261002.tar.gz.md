# Matching-image BusyBox machine imports, October 2

Raw: `results/u-busybox-main-20261002.tar.gz`. The [experiment report](../../archive/experiments/u-imports/BUSYBOX-MACHINE.md) describes a native BusyBox trace joined to the same linked Linux IR, then paired host compilation and stock-verifier load tests in real four-vCPU KVM guests. The saved kernel source is `a9cc95f5b75dc1f2012a6a587825635d74a7d7d5`, with Clang/LLVM 18.1.3 and guest Linux 7.1.8. The report records the matching image hash. Final paired inputs use control `d071be515afa6cc963bbc02dc9cded65837eb41a` and candidate `018205a929a0d0d2413f8ee9538f095b81454e91`; the candidate enables machine imports while other recorded input settings and the operation-ID table hash agree.

The [per-function outcome CSV](u-busybox-main-20261002.tar.gz.outcomes.csv) preserves the complete final control/candidate coverage, with compilation, load, verifier status and first failure kept separate. The [diagnostic CSV](u-busybox-main-20261002.tar.gz.diagnostics.csv) shows input identities, outcome distributions and matching-image operation IDs. The admitted-name comparison has no losses: `fault_in_kernel_space` and `copy_from_kernel_nofault_allowed` become admitted; `__tlb_gather_mmu` compiles but fails external BTF resolution. The original report attributes those changes to the configured alternative register move. Ordered TSC lowering advances timekeeping compilation but does not clear the recorded unsupported wide multiply/shift backend failure. Saved guest completion markers indicate the load loop finished, not that these Linux bodies executed.

The extraction hold was the headerless `koperation-ids-matching.tsv`. The [historical writer](https://github.com/eunomia-bpf/ebpfos/blob/12f7f42c9/tools/componentizer/plan/koperation_image_ids.sh) emits operation name and decimal BTF function ID for the image's `bpf_ebpfos_kop_*` descriptor. These are image-local compiler inputs, not process status, portable IDs or execution counts. The supplemental CSV names every pair. Earlier [first](u-busybox-main-20261002.tar.gz.001.csv) and [second](u-busybox-main-20261002.tar.gz.002.csv) extracts retain other diagnostics and preliminary attempts; the final paired coverage supplies the comparison here. The frontier report's own baseline/preflight counters do not replace this final guest comparison.

The bounded historical gains remain observations for this input and guest. Transitional native imports and arena routes have been retired by [the current design](../../design.md); this does not establish today's admission, component execution, pointer ownership, closure completeness or an eBPF kernel boot. This review streamed selected archive text and checked the saved coverage without a compiler or guest run, or copying images, IR, BTF or objects. Storage and retirement are in the [inventory](INDEX.md).

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
