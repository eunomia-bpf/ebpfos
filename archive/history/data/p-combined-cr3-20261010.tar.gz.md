# p-combined-cr3-20261010.tar.gz

Raw: `results/p-combined-cr3-20261010.tar.gz`. Date 2026-10-10; workstream P. Storage, age and availability are in the [inventory](INDEX.md).

The completed archive extends the [earlier candidate snapshot](p-combined-cr3-20261010.md). [The assembly report](../../../experiments/p-asm-files/BATCH.md) and [experiment CSV](../../../experiments/p-asm-files/combined-cr3-20261010.csv) describe a generic combined `MOV64rc; MOV64cr` source-site rule for current CR3 using the same declared GP clobber. Frozen WK `073245` stages and LLVM 18.1.3 are used for a scoped original-body comparison. The baseline refuses unlowered assembly; the candidate compiles `bpf_ebpfos_x86_reload_cr3`, and its saved canonical KVM verdict independently validates the named global body. This is load-only evidence for that original, without executing it or claiming a whole-image delta.

The family comparison boots native Linux and BPF separately on retained L1 `070ca0e24`, observing unchanged CR3 and preserved live scalars with RAX/R10 temporary forms. Native Linux read/reload bodies supply the oracle through test transport. Saved pairs match. A canonical family test-run returns `-524` before any case; the matching retained image supplies the actual family execution. Earlier metadata-negative failure and mixed-header plugin crash remain recorded; later strict MC parsing/coherent plugin rebuilding are distinct successful controls. Initial failed logs are not overwritten or used as the completed verdict. TLB invalidation details, interrupts and task switches remain untested. These scoped original/family observations establish neither complete WK gain nor a general concurrency proof.

CSV extracts: [p-combined-cr3-20261010.tar.gz.001.csv](p-combined-cr3-20261010.tar.gz.001.csv). They retain key data and failed attempts within their saved scope. This review ran no compiler or guest and copied no images, IR or BTF.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
