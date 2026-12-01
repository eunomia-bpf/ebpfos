# Excluding every parameter lost an inlined callee's enclosing-object view

After inlining, a callee parameter can be a local source view in its caller. Excluding all debug parameters from local analysis drops an enclosing-object conversion that survives only in that inlined parameter's expression.

## What happened

On 2026-10-06, e0b6ed10 inspected mnt_put_write_access: its own parameter had no inlined location, while an inlined parameter retained a mount view with constant minus 32. The opt-in C++ read consumer accepted only the foreign inlined scope and exact embedded-member relation. Four added reads changed three executable objects; two first container rejections became per-CPU pointer failures and another moved to a later offset. Fresh stock loads stayed 790/22, all 41 targets unadmitted; 21 unchanged providers ran cleanly, zero gain. Raw: results/v-inline-containers-6531-20261006.tar.gz. [Whole inlined-container report](https://github.com/eunomia-bpf/ebpfos/blob/2eb32452/experiments/v-verifier/BTF-INLINED-CONTAINERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/e0b6ed10).

## Root cause

The [October 24 ABI repair/CSV](../experiments/p-asm-files/inlined-object-entry-20261024/analysis.md)
finds the same lost source view in zstd_reset_dstream: its declaration is
opaque, while an inlined ZSTD_DCtx_reset parameter retains the full definition.
The compiler now accepts that field layout only with the original inline
scope/signature, a complete native layout match, and matching source GEP field
indices, offsets and widths. A current inferred type alone does not qualify.
The audit changes no object bytes or argument contracts; one cold entry gains,
with no new KVM admission or runtime link credit.

The report identifies blanket parameter exclusion despite LLVM's retained inlined owner/location. No TBAA was present on the inspected loads; that proposed recovery route supplied no rule. [Whole inlined-container report](https://github.com/eunomia-bpf/ebpfos/blob/2eb32452/experiments/v-verifier/BTF-INLINED-CONTAINERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/e0b6ed10).

## Options and trade-offs

Following the actual inlined scope preserves retained source meaning with analysis effort. Treating the current entry's own parameter as a local enclosing view could invent an allocation. Guessing from byte offsets or absent alias metadata loses the source relationship. The exact opt-in read description uses unchanged stock rules and supplies neither trusted references nor per-CPU/writable authority. Today's full compiled source needs those separate proofs; no measured runtime improvement followed. [Whole inlined-container report](https://github.com/eunomia-bpf/ebpfos/blob/2eb32452/experiments/v-verifier/BTF-INLINED-CONTAINERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/e0b6ed10).

## Decision and rule location

Only an explicitly inlined parameter from another source subprogram qualified; unsupported expressions and ambiguous layouts stayed unresolved. [Design memory and Compilation](../../docs/design.md), [debug type recovery](debug-type-recovery.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own descriptive facts separately from stock authority. The observed omission was repaired; complete enclosing-object safety remains **open**. [Whole inlined-container report](https://github.com/eunomia-bpf/ebpfos/blob/2eb32452/experiments/v-verifier/BTF-INLINED-CONTAINERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/e0b6ed10).

## Notice it early

Compare an entry parameter and an inlined callee parameter with the same argument number. Inspect debug expression and owner together; test missing inlined locations, wrong embedding and conflicting layouts. [Whole inlined-container report](https://github.com/eunomia-bpf/ebpfos/blob/2eb32452/experiments/v-verifier/BTF-INLINED-CONTAINERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/e0b6ed10).

The [opaque word-transport entry repair/CSV](../experiments/p-asm-files/word-transport-entry-20261024/analysis.md) separates copying an address from interpreting its object. A full-width ptrtoint spill embeds no more pointee offsets than a pointer-valued spill; the complete use walk must still reject narrowing, arithmetic, dereferences and unknown direct calls. Only after that audit may the actual native prototype complete the physical forward description, with original source ABI and all argument roles retained. Both real roots keep identical instructions; ordinary verification of the original pointer spills and callees remains required.

The [packet-prefix entry repair/CSV](../experiments/p-asm-files/packet-prefix-entry-20261024/analysis.md) applies that same nominal copy audit to retained registers beside private packet arguments. Recheck after inlining and stack cleanup: an initially spilled pointer can then expose a dereference, which must refuse the entire draft. The compiler pass must also complete the physical native description just as the CLI does; three real units produce identical objects through both paths, while original source signatures and argument tags remain retained.
