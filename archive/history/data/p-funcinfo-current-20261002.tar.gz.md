# p-funcinfo-current-20261002.tar.gz

Reviewed 2026-10-10. Raw: `results/p-funcinfo-current-20261002.tar.gz`. Storage, availability and freed allocation are in the [index](INDEX.md).

This four-vCPU KVM diagnostic rebuilt an experimental Linux image from archived kernel commit `4f7c21d9b5fbcbea19c016300ddbbf94f2c5012d`, with Clang/LLD 18.1.3 and the saved planner configuration. It retried the aligned `xfrm_policy_lookup_inexact_addr` closure whose earlier image had rejected function metadata. The [committed experiment analysis](../retired-archive/experiments/p-planner/koperations-round-22/summary.md) explains its build and two load attempts. The original selected object used older image-specific KOperation identifiers and a synthetic null-argument entry.

The original object stops before instruction analysis because its compiler-barrier identifier is unregistered in the new image. Rebuilding the saved pre-lowering IR with the new image's identifiers, the same historical P/U/arena passes, and the existing section-alignment diagnostic reaches the scalar-pointer refusal. The rebound load lists its subprogram boundaries without the earlier function-metadata error, then rejects a null-derived memory access. Neither attempt admits or executes the BPF program. The saved disassembly comparison reports equality after mapping the changed compiler-barrier call identifiers; its object hashes remain different. Progress to a later rejection does not isolate which intervening kernel change removed the metadata stop.

The [supplemental CSV](p-funcinfo-current-20261002.tar.gz.diagnostics.csv) names the image-local operation/FUNC-ID pairs and retains the input identities, comparison statement, processed-instruction observations and both load outcomes. The [historical ID writer](https://github.com/eunomia-bpf/ebpfos/blob/12f7f42c9/tools/componentizer/plan/koperation_image_ids.sh) emits headerless operation/decimal-ID pairs; archived `build-object.sh` consumes their operation names. This resolves the positional-table hold. Earlier extracts and header-audit observations remain intact below.

The image-local binding problem and invalid-pointer refusal remain real recorded results. The experimental proof-expansion and arena route are historical mechanisms; this diagnostic supplies no current stock admission, whole-image gain or kernel boot as eBPF. This review streamed only selected text members and copied no image, IR, BTF or executable. No compiler or guest was rerun.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.

CSV extracts: [p-funcinfo-current-20261002.tar.gz.001.csv](p-funcinfo-current-20261002.tar.gz.001.csv), [p-funcinfo-current-20261002.tar.gz.header-audit.csv](p-funcinfo-current-20261002.tar.gz.header-audit.csv), [p-funcinfo-current-20261002.tar.gz.diagnostics.csv](p-funcinfo-current-20261002.tar.gz.diagnostics.csv).
