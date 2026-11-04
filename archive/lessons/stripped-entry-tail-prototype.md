# A stripped assembly entry needs both its exact extent and its source ABI

Recovering assembly bytes from the linked image does not identify a direct jump's callee or establish its calling convention. A linker-map label can supply an exact entry, but a source prototype must still justify the arguments passed through it. The [linked-entry analysis and CSV](../../experiments/p-asm-files/BATCH.md) retain both obligations separately.

## What happened

On 2026-10-10, [34d4e3a4](https://github.com/eunomia-bpf/ebpfos/commit/34d4e3a48f6015e9b9aed9c92b1be20bbc451e98) repaired recovery from the stripped original ELF. The map retained exact entries and sizes for targets including `memcpy_orig`, `memset_orig` and `__switch_to`, whose ELF symbols were missing. The C++ batch accepted only complete executable extents belonging to catalog or source-IR functions; unchanged entry jumps propagated observed C prototypes through a finite worklist. All prototypes were collected before declarations were created, avoiding a calling convention chosen by iteration order. [Implementation diff](https://github.com/eunomia-bpf/ebpfos/commit/34d4e3a48f6015e9b9aed9c92b1be20bbc451e98).

The same-input all-120 census changed from 11 definitions/47 aliases/62 unavailable to 19/47/54, with no loss. Eight scoped bodies compiled; three loads stopped at pointer prototypes and five at unlinked real callees, so none reached its own-body verdict. Fifteen host methods included interior, data, oversized and ambiguous-entry refusals. A separate stripped-tail family produced 1,024 matching native/BPF KVM pairs, rather than executing each recovered Linux body. `__switch_to_asm` still required incoming-register state. Raw: `results/p-linked-entries-20261010.tar.gz`; [CSV](../../experiments/p-asm-files/linked-entries-20261010.csv) retains these subjects and frozen LLVM 18.1.3/compiler/image inputs.

## Root cause

Stripping removed the symbol names used to resolve actual direct transfers. The linked map preserved entries, while unchanged source entry jumps preserved a route to the C prototype. Neither an interior address nor an ambiguous same-address alias supplies that combination. Inference: picking the first alias or prototype would make the result depend on traversal order rather than Linux's ABI. [Repair and controls](https://github.com/eunomia-bpf/ebpfos/commit/34d4e3a48f6015e9b9aed9c92b1be20bbc451e98).

## Options and trade-offs

Requiring relocatable objects is simple but leaves bodies unavailable after their build directory is retired. Exact linked executable extents recover unchanged Linux instructions without copying canonical assets, at the cost of map validation and transfer analysis. Guessing interior entries or a prototype from register use is cheaper than source analysis but can change arguments and invent context. Collecting source prototypes before propagation costs a small finite analysis and preserves ambiguity as an explicit requirement. It adds no runtime work or verifier authority; no runtime speedup was measured. [Design Compilation/P2/P4/P7](../../docs/design.md), [measured limits](../../experiments/p-asm-files/BATCH.md).

## Decision and rule location

[asm_file_batch.h](../../tools/componentizer/plan/asm_file_batch.h) owns eligible extents and prototype propagation; the [MC decoder](../../tools/componentizer/plan/asm_function_lifter.h) resolves exact entries. External conditional/indirect transfers and unknown execution state remain refused. [Design Compilation and Verification](../../docs/design.md) requires faithful code and unchanged stock admission; WK's containing full run supplies admission credit.

## Notice it early

Test stripped symbols, interior addresses, data ranges, oversized extents, ambiguous aliases and conflicting source prototypes before using linked recovery. Inspect each named load stage separately from census definitions and family execution. These controls exercised actual refusal boundaries in the [linked-entry CSV](../../experiments/p-asm-files/linked-entries-20261010.csv).

## Related lessons

[Retired assembly objects](retired-assembly-object-image-recovery.md), [map data versus code](linker-map-data-as-code.md), [native address escapes](native-caller-address-escapes.md), [narrow source ABI](narrow-asm-input-upper-register-bits.md).
