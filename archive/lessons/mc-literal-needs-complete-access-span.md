# A literal address in bounds did not cover the complete read

A RIP-relative address can lie inside a recovered ELF section while the
instruction's full read crosses its end. Address formation and memory access
need separate extent checks; a legal one-past address is not a readable byte.

## What happened

On 2026-10-10, [b26af530](https://github.com/eunomia-bpf/ebpfos/commit/b26af53002146d64fa52e0dd14495e1f92d71c8d)
reproduced an old false acceptance with an eight-byte load at offset four in
an eight-byte literal. The repaired host control refuses that read while
retaining `LEA table+8` and one shared constant for the section.
[Control patch](https://github.com/eunomia-bpf/ebpfos/commit/b26af53002146d64fa52e0dd14495e1f92d71c8d),
[analysis](../../experiments/p-asm-files/BATCH.md) and
[CSV](../../experiments/p-asm-files/constant-sections-20261010.csv) cite
`results/p-linked-constants-20261010.tar.gz`. Sixteen host methods pass; the
supported family matches 1,024 native/BPF KVM pairs and admits at 117 processed
instructions. The invalid read was not executed, and no image admission gains
or all-120 overlay changes follow.

## Root cause

The materializer received a location without the decoded access width. The
new helper checks offset against content size and width against remaining
bytes. Inference: accepting the old crossing fixture failed to preserve the
source access's real backing extent; no production out-of-bounds run is claimed.

## Options and trade-offs

Checking only the starting address is easy but incomplete. Rejecting all
one-past addresses would also reject valid address formation. Passing the MC
access width and using subtraction-based extent checks requires little code
and keeps zero-byte LEA distinct from reads. A real adjacent typed allocation
could support a larger read only with its actual source contract, at greater
binding effort. Stock checks and budgets stay unchanged; no runtime timing is
measured. This fits [design's typed bounds and faithful lifting](../../docs/design.md).

## Decision and rule location

`readOnlyAddress(location, accessBytes)` in
[the C++ MC lifter](../../tools/componentizer/plan/asm_function_lifter.h)
checks the entire span before materialization, preserving section sharing.
[Design](../../docs/design.md) owns real memory extents.

## Notice it early

Test reads ending exactly at the section end, reads crossing it, and a separate
one-past LEA. Include vector widths and displaced table addresses, retaining
the negative host result separately from successful guest controls.

## Related lessons

[NOBITS contents](elf-nobits-is-not-file-backed-literal.md),
[literal stores](mc-literal-store-needs-writable-binding.md),
[operand footprints](operand-footprint-not-call-effects.md).
