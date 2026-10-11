# Public parameter descriptions after empty-record omission

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Project public parameter descriptions from complete whole-value debug bindings before extraction; retain the logical source prototype | WK pending. Focused `vma_modify_flags_uffd` changes from unsupported stack arguments to **47 BPF instruction slots**; its callee still has an unresolved import in WK | **8,192** separate native/eBPF KVM pairs, zero differences; generic public body independently verified |

Clang omits the zero-sized `vm_userfaultfd_ctx` argument in this configuration.
The source/debug prototype has eight inputs; the physical function has seven,
including four pointers. The stale prototype prevented scalar packing. Early
projection describes the seven actual inputs, preserves their source types
and the original eight-input signature, and permits the existing scalar
packet ABI. No input value, pointer authority or verifier rule changes.

The same helper runs before packet lowering for directly compiled controls.
Projection refuses public functions with missing, fragmented or conflicting
bindings; private fallback behavior and native packet lowering stay unchanged.
All 52 host commands complete with their expected refusals, including old ABI
controls, debug-record handling and repeat stability. Extracted generic callers
and definitions both pack to five inputs; previously only the caller packed.
Late-only projection still fails the Linux pipeline after pointer-result BTF
lowering; that attempt is retained. The repair therefore runs in preparation.
`init_header` and `acpi_ds_init_buffer_field` remain unchanged five-pointer ABI
rejections. WK `222602` has zero own-body losses; no new Linux admission is
claimed, and no Linux body or whole-image batch ran here.

The generic driver configures its own four scalar cells through a compiled
export, calls the public eight-source-input function with both bool branches,
and observes a NULL-input call. Comparison covers all six request/output
words, including both returned observations. LLVM 18.1.3/BPF v3; four-vCPU
stock KVM image #108 SHA256 `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
separate canonical native image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`;
limits unchanged. Generic object: 103 slots, 115 verifier-processed instructions,
27 slots in the studied body. The first native attempt used an absent image
path; the next BPF attempt loaded but stopped before execution because its
runner expected the source name instead of the emitted BTF name. Only the
final retained pair supports the comparison.

Raw `results/v-abi-shapes-20261011/`, retained as
`results/v-abi-shapes-20261011.tar.gz`, contains selected units, paired compiler
snapshots, failed/final checks, emitted objects and complete guest logs.
Canonical IR, BTF and images remain referenced in place.
[Key data](EMPTY-RECORD-PARAMETERS-20261011.csv),
[paired returned observations](EMPTY-RECORD-PARAMETERS-20261011-pairs.csv).
