# A rodata section name did not establish immutable contents

A linked section named `.rodata` can carry `SHF_WRITE`. Treating its bytes as
immutable compiler constants from the name alone would invent a source fact
and could replace real later reads with stale values.

## What happened

On 2026-10-10, [b26af530](https://github.com/eunomia-bpf/ebpfos/commit/b26af53002146d64fa52e0dd14495e1f92d71c8d)
withheld a linked RIP-decoder candidate after the original image's `.rodata`
reported flags `0x33`, including WRITE. Seven BLAKE/SHA bodies therefore gained
no immutable table. The all-120 classification and overlay bytes stayed
unchanged. [Analysis](../../experiments/p-asm-files/BATCH.md) and
[CSV](../../experiments/p-asm-files/constant-sections-20261010.csv) cite
`results/p-linked-constants-20261010.tar.gz`, including the original section
inspection and failed/final controls. No original body execution or admission
gain was established.

## Root cause

The section name is a convention, whereas its flags describe this ELF's
representation. Inferring runtime immutability from the name would cross that
boundary. A miscompiled original function was not executed; the risk is inferred
from substituting immutable storage for an object not established immutable.

## Options and trade-offs

Name-based materialization is cheap but lacks Linux fidelity. Refusing an
unproved constant preserves semantics and stock checks, while leaving code
uncompiled. A typed data binding could preserve the original storage and writes,
at additional compiler/runtime effort and memory-contract obligations. Proving
the actual storage immutable may permit constant folding, but needs evidence
beyond naming. No runtime cost is measured. These options follow
[design's one-memory and faithful-compilation requirements](../../docs/design.md).

## Decision and rule location

The candidate remains withheld in the linked analysis. ELF classification and
typed data access belong to the C++ MC lifter in
[asm_function_lifter.h](../../tools/componentizer/plan/asm_function_lifter.h)
and [design](../../docs/design.md); no native fallback or verifier relaxation is added.

## Notice it early

Inspect actual section flags before materializing bytes as immutable LLVM
storage. Keep withheld decoder candidates distinct from the successfully
executed literal fixture and the full-image verdict table.

## Related lessons

[Section conventions](nontext-sections.md), [NOBITS contents](elf-nobits-is-not-file-backed-literal.md),
[writes to materialized literals](mc-literal-store-needs-writable-binding.md),
[complete literal reads](mc-literal-needs-complete-access-span.md).

October24 [native source-const imports/CSV](../../experiments/v-linking/native-const-data-20261024/analysis.md): the original and rebuilt kernels both place uuid_index in a .rodata section carrying SHF_WRITE. An initial readback incorrectly expected the nm class r; its d class follows those flags. The source LLVM object is const and the native version imports that original object, with exact initializer matching, rather than materializing ELF bytes as a new constant. Retain these source and representation facts separately; this trusted-native trial establishes neither runtime hardware immutability nor protected admission.
